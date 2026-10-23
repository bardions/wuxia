"""Real Postgres integration check for admin daily metrics endpoint."""

from __future__ import annotations

import os
import uuid
from datetime import UTC, date, datetime, timedelta

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import wuxia.main as main_module
import wuxia.infrastructure.database.orm  # noqa: F401
from wuxia.api import dependencies
from wuxia.application.auth_service import Principal
from wuxia.application.engagement_telemetry import record_engagement_event
from wuxia.application.metrics_service import MetricsService
from wuxia.application.worker_plane import WorkerPlane, WorkerPlaneConfig, WorkerTickResult
from wuxia.core.config import settings
from wuxia.domain.events.models import EventType
from wuxia.domain.sect.models import SectTier
from wuxia.infrastructure.database.orm.chronicles import DailyChronicleORM
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.player_engagement_events import PlayerEngagementEventORM
from wuxia.infrastructure.database.orm.player_notifications import PlayerNotificationORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.worker_metrics import WorkerFailureTickORM

POSTGRES_INTEGRATION_URL = os.getenv("POSTGRES_INTEGRATION_URL")

pytestmark = pytest.mark.skipif(
    not POSTGRES_INTEGRATION_URL,
    reason="POSTGRES_INTEGRATION_URL is not configured for integration tests.",
)


@pytest_asyncio.fixture(scope="function")
async def integration_engine():
    assert POSTGRES_INTEGRATION_URL is not None
    engine = create_async_engine(POSTGRES_INTEGRATION_URL, echo=False)
    try:
        yield engine
    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def session_factory(integration_engine):
    return async_sessionmaker(bind=integration_engine, class_=AsyncSession, expire_on_commit=False)


@pytest_asyncio.fixture
async def clean_metrics_tables(session_factory):
    async with session_factory() as session:
        await session.execute(
            text(
                """
                TRUNCATE TABLE
                    worker_failure_ticks,
                    player_engagement_events,
                    player_notifications,
                    daily_chronicles,
                    daily_simulation_runs,
                    events,
                    sects,
                    players
                RESTART IDENTITY CASCADE
                """
            )
        )
        await session.commit()
    yield
    async with session_factory() as session:
        await session.execute(
            text(
                """
                TRUNCATE TABLE
                    worker_failure_ticks,
                    player_engagement_events,
                    player_notifications,
                    daily_chronicles,
                    daily_simulation_runs,
                    events,
                    sects,
                    players
                RESTART IDENTITY CASCADE
                """
            )
        )
        await session.commit()


@pytest.mark.asyncio
async def test_worker_failure_ticks_are_persisted_and_counted(
    session_factory,
    clean_metrics_tables,
) -> None:
    worker_id = f"integration-{uuid.uuid4()}"
    occurred_at = datetime(2026, 10, 23, 12, 0, tzinfo=UTC)
    plane = WorkerPlane(
        session_factory,
        WorkerPlaneConfig(worker_id=worker_id),
    )

    await plane._persist_failure_tick(WorkerTickResult(timestamp=occurred_at))
    async with session_factory() as session:
        assert await session.scalar(select(func.count()).select_from(WorkerFailureTickORM)) == 0

    await plane._persist_failure_tick(
        WorkerTickResult(timestamp=occurred_at, failures=2)
    )
    async with session_factory() as session:
        assert await session.scalar(select(func.count()).select_from(WorkerFailureTickORM)) == 1
        metrics = await MetricsService(session).daily_metrics(metric_date=occurred_at.date())

    assert metrics.worker_failure_ticks == 1
    assert metrics.worker_failures == 2


@pytest.mark.asyncio
async def test_alpha_funnel_counts_real_engagement_events(
    session_factory,
    clean_metrics_tables,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    occurred_at = datetime.now(UTC)
    metric_date = occurred_at.date()
    player_id, sect_id = uuid.uuid4(), uuid.uuid4()
    monkeypatch.setattr(settings, "enable_server_telemetry", True)

    async with session_factory() as session:
        session.add(
            PlayerORM(
                id=player_id,
                username=f"funnel-{uuid.uuid4().hex[:8]}",
                email=f"funnel-{uuid.uuid4().hex[:8]}@example.test",
                created_at=occurred_at,
                last_active_at=occurred_at,
            )
        )
        session.add(
            SectORM(
                id=sect_id,
                player_id=player_id,
                name=f"Funnel Sect {uuid.uuid4().hex[:8]}",
                tier=SectTier.MORTAL,
                qi_current=0.0,
                qi_lifetime_total=0.0,
                qi_last_updated=occurred_at,
                created_at=occurred_at,
                momentum_current=50.0,
                momentum_cap=100.0,
                specialization="balanced",
                specialization_tier="founder",
                evolution_mastery_states={},
                evolution_identity_summary={},
            )
        )
        await session.flush()
        for event_type in (
            "registration_completed",
            "onboarding_completed",
            "daily_run_enqueued",
            "action_submitted",
            "chronicle_open",
            "historical_sites_viewed",
            "historical_expedition_submitted",
            "historical_expedition_result_viewed",
        ):
            record_engagement_event(
                session=session,
                player_id=player_id,
                sect_id=sect_id,
                event_type=event_type,
                metadata={"probe": "integration"},
            )
        await session.commit()
        metrics = await MetricsService(session).daily_metrics(metric_date=metric_date)

    assert metrics.registration_players == 1
    assert metrics.onboarding_completed_players == 1
    assert metrics.daily_runs_enqueued_players == 1
    assert metrics.action_submitted_players == 1
    assert metrics.chronicle_open_players == 1
    assert metrics.historical_sites_viewed_players == 1
    assert metrics.expeditions_submitted_players == 1
    assert metrics.expedition_results_viewed_players == 1
    assert metrics.registration_to_onboarding_rate == 1.0
    assert metrics.onboarding_to_daily_run_rate == 1.0
    assert metrics.action_to_chronicle_open_rate == 1.0
    assert metrics.site_to_expedition_rate == 1.0
    assert metrics.expedition_to_result_rate == 1.0
    assert metrics.avg_time_to_first_chronicle_seconds == 0.0


@pytest.mark.asyncio
async def test_admin_daily_metrics_endpoint_uses_real_postgres_data(
    session_factory,
    clean_metrics_tables,
) -> None:
    owner_player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    run_id = uuid.uuid4()
    event_id = uuid.uuid4()

    metric_date = date(2026, 9, 7)
    day_start = datetime(2026, 9, 7, 0, 5, tzinfo=UTC)
    day_mid = datetime(2026, 9, 7, 12, 0, tzinfo=UTC)
    day_end = datetime(2026, 9, 7, 18, 0, tzinfo=UTC)
    day_mid_naive = day_mid.replace(tzinfo=None)

    async with session_factory() as session:
        session.add(
            PlayerORM(
                id=owner_player_id,
                username=f"metrics-{uuid.uuid4().hex[:8]}",
                email=f"metrics-{uuid.uuid4().hex[:8]}@example.com",
                created_at=day_start - timedelta(days=2),
                last_active_at=day_mid,
            )
        )
        session.add(
            SectORM(
                id=sect_id,
                player_id=owner_player_id,
                name=f"Telemetry Sect {uuid.uuid4().hex[:6]}",
                tier=SectTier.MORTAL,
                qi_current=120.0,
                qi_lifetime_total=220.0,
                qi_last_updated=day_mid,
                created_at=day_start - timedelta(days=2),
                momentum_current=70.0,
                momentum_cap=100.0,
                momentum_last_updated=day_mid,
            )
        )
        await session.flush()
        session.add(
            EventORM(
                id=event_id,
                sect_id=sect_id,
                event_type=EventType.DISCOVERY,
                severity=0.9,
                context={
                    "system": "sect_evolution",
                    "summary": "A composite identity is now recognized.",
                    "is_drift": False,
                    "discovery_type": "composite",
                    "composite_identity": "Imperial Advisors",
                },
                occurred_at=day_mid_naive,
            )
        )
        session.add(
            DailySimulationRunORM(
                id=run_id,
                sect_id=sect_id,
                simulation_date=metric_date,
                run_key=f"{sect_id}:{metric_date.isoformat()}",
                status="completed",
                deterministic_seed=123,
                lease_owner=None,
                lease_expires_at=None,
                attempts=1,
                max_attempts=8,
                next_retry_at=None,
                error_code=None,
                error_message=None,
                started_at=day_mid,
                committed_at=day_mid + timedelta(minutes=5),
                completed_at=day_mid + timedelta(minutes=10),
                created_at=day_start,
                updated_at=day_end,
            )
        )
        await session.flush()
        session.add(
            DailyChronicleORM(
                id=uuid.uuid4(),
                run_id=run_id,
                sect_id=sect_id,
                simulation_date=metric_date,
                narrative="Chronicle generated from canonical events.",
                style="classical",
                locale="en-US",
                used_fallback=False,
                word_count=42,
                prompt_tokens=100,
                completion_tokens=60,
                model_deployment="gpt-story",
                generated_at=day_end,
            )
        )
        session.add(
            PlayerNotificationORM(
                player_id=owner_player_id,
                event_id=event_id,
                created_at=day_mid,
                acknowledged_at=None,
                dismissed_at=None,
            )
        )
        session.add(
            PlayerEngagementEventORM(
                player_id=owner_player_id,
                sect_id=sect_id,
                event_type="chronicle_open",
                payload={"returned_count": 1},
                created_at=day_end,
            )
        )
        session.add(
            PlayerEngagementEventORM(
                player_id=owner_player_id,
                sect_id=sect_id,
                event_type="notification_acknowledge",
                payload=None,
                created_at=day_end,
            )
        )
        await session.commit()

    async def _session_override() -> AsyncSession:
        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    def _admin_guard_override() -> None:
        return None

    app = main_module.app
    app.dependency_overrides[dependencies.get_session] = _session_override
    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.require_admin] = _admin_guard_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(
                f"/api/v1/admin/events/metrics/daily?metric_date={metric_date.isoformat()}"
            )

        assert response.status_code == 200, response.text
        body = response.json()
        assert body["metric_date"] == metric_date.isoformat()
        assert body["chronicle_success_rate"] == 1.0
        assert body["chronicle_open_rate"] == 1.0
        assert body["notification_interaction_rate"] == 1.0
        assert body["sect_evolution_discoveries"] == 1
        assert body["sect_evolution_drifts"] == 0
        assert body["sect_evolution_composite_reveals"] == 1
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_admin_operational_dashboard_rejects_missing_admin_key_with_real_postgres(
    session_factory,
    clean_metrics_tables,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    owner_player_id = uuid.uuid4()
    monkeypatch.setattr(settings, "admin_api_key", "integration-admin-key")

    async def _session_override() -> AsyncSession:
        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    app = main_module.app
    app.dependency_overrides[dependencies.get_session] = _session_override
    app.dependency_overrides[dependencies.get_current_principal] = _principal_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(
                "/api/v1/admin/events/metrics/operational-dashboard?metric_date=2026-09-07"
            )

        assert response.status_code == 403, response.text
        body = response.json()
        assert body["error"]["code"] == "AUTH_FORBIDDEN"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_admin_operational_dashboard_allows_approved_principal_with_real_postgres(
    session_factory,
    clean_metrics_tables,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    owner_player_id = uuid.uuid4()
    monkeypatch.setattr(settings, "admin_api_key", "integration-admin-key")

    async def _session_override() -> AsyncSession:
        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    app = main_module.app
    app.dependency_overrides[dependencies.get_session] = _session_override
    app.dependency_overrides[dependencies.get_current_principal] = _principal_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(
                "/api/v1/admin/events/metrics/operational-dashboard?metric_date=2026-09-07",
                headers={"x-admin-key": "integration-admin-key"},
            )

        assert response.status_code == 200, response.text
        body = response.json()
        assert body["metric_date"] == "2026-09-07"
        assert "alerts" in body
    finally:
        app.dependency_overrides.clear()
