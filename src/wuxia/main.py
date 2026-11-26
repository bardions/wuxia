import logging
import uuid
from collections.abc import AsyncIterator, Iterable
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta

from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy import func, select, text
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response

from wuxia.api import public
from wuxia.api.v1.router import router as v1_router
from wuxia.core.api_errors import ApiError, ApiErrorPayload
from wuxia.core.config import settings
from wuxia.core.exceptions import (
    DomainError,
    EventNotFoundError,
    PlayerNotFoundError,
    RequestIdempotencyConflictError,
    SectNotFoundError,
)
from wuxia.core.logging import configure_logging
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM
from wuxia.infrastructure.database.session import AsyncSessionLocal

LOGGER = logging.getLogger(__name__)


def _alembic_config() -> Config:
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", settings.database_url)
    return config


async def _check_database_ready() -> tuple[bool, str]:
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        return True, "database_available"
    except Exception as exc:  # pragma: no cover - defensive runtime guard
        return False, f"database_unavailable: {exc}"


async def _check_migrations_current() -> tuple[bool, str]:
    try:
        config = _alembic_config()
        script = ScriptDirectory.from_config(config)
        head_revision = script.get_current_head()
        if head_revision is None:
            return True, "no_migrations_defined"

        async with AsyncSessionLocal() as session:
            current_revision = await session.scalar(
                text("SELECT version_num FROM alembic_version ORDER BY version_num DESC LIMIT 1")
            )

        if current_revision is None:
            return False, "alembic_version_missing"
        if current_revision != head_revision:
            return False, f"migration_out_of_date: head={head_revision} current={current_revision}"
        return True, "migrations_current"
    except Exception as exc:  # pragma: no cover - defensive runtime guard
        return False, f"migration_check_failed: {exc}"


async def _check_simulation_queue_healthy() -> tuple[bool, str]:
    try:
        now = datetime.now(tz=UTC)
        stale_deadline = now - timedelta(minutes=10)

        async with AsyncSessionLocal() as session:
            stale_running = await session.scalar(
                select(func.count())
                .select_from(DailySimulationRunORM)
                .where(
                    DailySimulationRunORM.status == "running",
                    DailySimulationRunORM.lease_expires_at.is_not(None),
                    DailySimulationRunORM.lease_expires_at < stale_deadline,
                )
            )
            queued_or_retrying = await session.scalar(
                select(func.count())
                .select_from(DailySimulationRunORM)
                .where(DailySimulationRunORM.status.in_(["queued", "failed"]))
            )

        if stale_running and stale_running > 0:
            return False, f"stale_running_jobs={stale_running}"
        return True, f"queue_ok: queued_or_retrying={queued_or_retrying or 0}"
    except Exception as exc:  # pragma: no cover - defensive runtime guard
        return False, f"queue_check_failed: {exc}"


async def _check_outbox_healthy() -> tuple[bool, str]:
    try:
        now = datetime.now(tz=UTC)
        async with AsyncSessionLocal() as session:
            failed_count = await session.scalar(
                select(func.count())
                .select_from(EventOutboxORM)
                .where(EventOutboxORM.status == "failed")
            )
            dead_letter_count = await session.scalar(
                select(func.count())
                .select_from(EventOutboxORM)
                .where(EventOutboxORM.status == "dead_letter")
            )
            oldest_pending_created_at = await session.scalar(
                select(func.min(EventOutboxORM.created_at)).where(
                    EventOutboxORM.status == "pending"
                )
            )
            oldest_unpublished_created_at = await session.scalar(
                select(func.min(EventOutboxORM.created_at)).where(
                    EventOutboxORM.status.in_(["pending", "processing", "failed"])
                )
            )

        pending_backlog_age_seconds = 0
        if oldest_pending_created_at is not None:
            pending_backlog_age_seconds = max(
                0, int((now - oldest_pending_created_at).total_seconds())
            )

        outbox_lag_seconds = 0
        if oldest_unpublished_created_at is not None:
            outbox_lag_seconds = max(0, int((now - oldest_unpublished_created_at).total_seconds()))

        failed_messages = int(failed_count or 0)
        dead_letter_messages = int(dead_letter_count or 0)

        if pending_backlog_age_seconds > settings.readiness_outbox_pending_backlog_age_seconds:
            return (
                False,
                "pending_backlog_age_exceeded: "
                f"observed={pending_backlog_age_seconds}s "
                f"threshold={settings.readiness_outbox_pending_backlog_age_seconds}s",
            )
        if dead_letter_messages > settings.readiness_outbox_dead_letter_messages:
            return (
                False,
                "dead_letter_count_exceeded: "
                f"observed={dead_letter_messages} "
                f"threshold={settings.readiness_outbox_dead_letter_messages}",
            )
        if outbox_lag_seconds > settings.readiness_outbox_lag_seconds:
            return (
                False,
                "outbox_lag_exceeded: "
                f"observed={outbox_lag_seconds}s "
                f"threshold={settings.readiness_outbox_lag_seconds}s",
            )
        if failed_messages > settings.readiness_outbox_failed_messages:
            return (
                False,
                "failed_message_count_exceeded: "
                f"observed={failed_messages} "
                f"threshold={settings.readiness_outbox_failed_messages}",
            )

        return (
            True,
            "outbox_ok: "
            f"pending_backlog_age_seconds={pending_backlog_age_seconds} "
            f"outbox_lag_seconds={outbox_lag_seconds} "
            f"failed_messages={failed_messages} "
            f"dead_letter_messages={dead_letter_messages}",
        )
    except Exception as exc:  # pragma: no cover - defensive runtime guard
        return False, f"outbox_check_failed: {exc}"


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="Chronicles of the Unknown",
        version="0.1.0",
        description="Chronicles of the Unknown cultivation sect simulator API",
        lifespan=lifespan,
    )

    @app.middleware("http")
    async def request_id_middleware(
        request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["x-request-id"] = request_id
        return response

    @app.get("/healthz")
    async def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/readyz")
    async def readyz() -> JSONResponse:
        checks = {
            "database": {"ok": False, "detail": "not_checked"},
            "migrations": {"ok": False, "detail": "not_checked"},
            "simulation_queue": {"ok": False, "detail": "not_checked"},
            "outbox": {"ok": False, "detail": "not_checked"},
        }

        database_ok, database_detail = await _check_database_ready()
        checks["database"] = {"ok": database_ok, "detail": database_detail}

        migrations_ok, migrations_detail = await _check_migrations_current()
        checks["migrations"] = {"ok": migrations_ok, "detail": migrations_detail}

        queue_ok, queue_detail = await _check_simulation_queue_healthy()
        checks["simulation_queue"] = {"ok": queue_ok, "detail": queue_detail}

        outbox_ok, outbox_detail = await _check_outbox_healthy()
        checks["outbox"] = {"ok": outbox_ok, "detail": outbox_detail}

        ready = all(check["ok"] for check in checks.values())
        if not ready:
            LOGGER.warning("readiness_not_ready checks=%s", checks)
        return JSONResponse(
            status_code=200 if ready else 503,
            content={
                "status": "ready" if ready else "not_ready",
                "checks": checks,
            },
        )

    def _legacy_redirects() -> Iterable[tuple[str, str]]:
        return (
            ("/player", "/api/v1/player"),
            ("/notifications", "/api/v1/notifications"),
            ("/agents", "/api/v1/agents"),
            ("/events", "/api/v1/events"),
            ("/chronicle", "/api/v1/chronicle"),
            ("/steps", "/api/v1/steps"),
            ("/allocate-qi", "/api/v1/allocate-qi"),
            ("/relationships", "/api/v1/relationships"),
            ("/relationships/history", "/api/v1/relationships/history"),
            ("/relationships/interactions", "/api/v1/relationships/interactions"),
        )

    for legacy_path, canonical_path in _legacy_redirects():

        @app.get(legacy_path, include_in_schema=False, response_class=RedirectResponse)
        async def _redirect_legacy_route(
            *, canonical_path: str = canonical_path
        ) -> RedirectResponse:
            return RedirectResponse(url=canonical_path, status_code=307)

    app.include_router(public.router, prefix="/api/v1")
    app.include_router(v1_router, prefix="/api/v1")

    def _error_payload(
        request: Request,
        *,
        code: str,
        message: str,
        status: int,
        details: dict[str, object] | None = None,
    ) -> dict[str, object]:
        request_id = getattr(request.state, "request_id", "unknown")
        return ApiErrorPayload(
            code=code,
            message=message,
            status=status,
            request_id=request_id,
            details=details or {},
        ).to_dict()

    @app.exception_handler(ApiError)
    async def api_error_handler(request: Request, exc: ApiError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status,
            content=_error_payload(
                request,
                code=exc.code,
                message=exc.message,
                status=exc.status,
                details=exc.details,
            ),
        )

    @app.exception_handler(HTTPException)
    async def http_error_handler(request: Request, exc: HTTPException) -> JSONResponse:
        message = exc.detail if isinstance(exc.detail, str) else "Request failed."
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(
                request,
                code="HTTP_ERROR",
                message=message,
                status=exc.status_code,
            ),
        )

    @app.exception_handler(PlayerNotFoundError)
    @app.exception_handler(SectNotFoundError)
    @app.exception_handler(EventNotFoundError)
    async def not_found_handler(request: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=404,
            content=_error_payload(
                request,
                code="RESOURCE_NOT_FOUND",
                message=str(exc),
                status=404,
            ),
        )

    @app.exception_handler(RequestIdempotencyConflictError)
    async def request_idempotency_conflict_handler(
        request: Request,
        exc: RequestIdempotencyConflictError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=409,
            content=_error_payload(
                request,
                code="IDEMPOTENCY_KEY_CONFLICT",
                message=str(exc),
                status=409,
            ),
        )

    @app.exception_handler(DomainError)
    async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(
            status_code=400,
            content=_error_payload(
                request,
                code="DOMAIN_ERROR",
                message=str(exc),
                status=400,
            ),
        )

    return app


app = create_app()
