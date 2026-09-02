from fastapi import FastAPI
from contextlib import asynccontextmanager
import uuid
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text

from wuxia.api import public
from wuxia.api.v1.router import router as v1_router
from wuxia.core.api_errors import ApiError, ApiErrorPayload
from wuxia.core.config import settings
from wuxia.core.exceptions import (
    DomainError,
    EventNotFoundError,
    PlayerNotFoundError,
    SectNotFoundError,
)
from wuxia.core.logging import configure_logging
from wuxia.infrastructure.database.session import AsyncSessionLocal


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="Wuxia Steps",
        version="0.1.0",
        description="Cultivation sect simulator API",
        lifespan=lifespan,
    )

    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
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
        try:
            async with AsyncSessionLocal() as session:
                await session.execute(text("SELECT 1"))
            return JSONResponse(status_code=200, content={"status": "ready"})
        except Exception:
            return JSONResponse(status_code=503, content={"status": "not_ready"})

    app.include_router(public.router)
    app.include_router(v1_router, prefix="/api/v1")

    def _error_payload(request: Request, *, code: str, message: str, status: int, details: dict | None = None) -> dict:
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
