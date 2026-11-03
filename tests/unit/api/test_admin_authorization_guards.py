from __future__ import annotations

import uuid
from datetime import date
from types import SimpleNamespace

import pytest
from httpx import ASGITransport, AsyncClient

from wuxia.api import dependencies
from wuxia.application.auth_service import Principal
from wuxia.core.config import settings
from wuxia.main import app


class _NoopAuthService:
    async def authenticate_access_token(self, *, bearer_token: str):
        raise AssertionError("authenticate_access_token should not be called in these tests")


class _MetricsStub:
    async def operational_dashboard(
        self,
        *,
        metric_date: date,
        outbox_lag_seconds: int | None,
        outbox_failed_messages: int | None,
        outbox_dead_letter_messages: int | None,
        max_chronicle_failure_rate: float,
        max_chronicle_latency_seconds: float,
        min_chronicle_open_rate: float,
        min_notification_interaction_rate: float,
        min_daily_return_rate: float,
        min_d1_return_rate: float = 0.15,
        min_d7_return_rate: float = 0.08,
    ):
        return SimpleNamespace(
            metric_date=metric_date,
            queue_pending=0,
            queue_processing=0,
            queue_failed=0,
            queue_dead_letter=0,
            queue_published=0,
            queue_oldest_pending_age_seconds=0,
            chronicle_attempts=1,
            chronicle_success_rate=1.0,
            simulation_failures=0,
            avg_chronicle_latency_seconds=0.0,
            p95_chronicle_latency_seconds=0.0,
            chronicle_open_rate=1.0,
            notification_interaction_rate=1.0,
            decision_completed_players=1,
            return_after_consequence_players=1,
            daily_return_rate=1.0,
            d1_return_rate=1.0,
            d7_return_rate=1.0,
            npc_events_generated=0,
            thresholds=SimpleNamespace(
                outbox_lag_seconds=60,
                outbox_failed_messages=5,
                outbox_dead_letter_messages=0,
                max_chronicle_failure_rate=0.1,
                max_chronicle_latency_seconds=900.0,
                min_chronicle_open_rate=0.2,
                min_notification_interaction_rate=0.2,
                min_daily_return_rate=0.2,
                min_d1_return_rate=0.15,
                min_d7_return_rate=0.08,
            ),
            alerts=[],
        )


@pytest.fixture(autouse=True)
def _clear_overrides() -> None:
    app.dependency_overrides.clear()
    yield
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_admin_operational_dashboard_rejects_missing_bearer_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "admin_api_key", "test-admin-key")
    app.dependency_overrides[dependencies.get_auth_service] = lambda: _NoopAuthService()
    app.dependency_overrides[dependencies.get_metrics_service] = lambda: _MetricsStub()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            "/api/v1/admin/events/metrics/operational-dashboard?metric_date=2026-09-08",
            headers={"x-admin-key": "test-admin-key"},
        )

    assert response.status_code == 401
    body = response.json()
    assert body["error"]["code"] == "AUTH_MISSING_TOKEN"


@pytest.mark.asyncio
async def test_admin_operational_dashboard_rejects_missing_admin_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "admin_api_key", "test-admin-key")

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=uuid.uuid4(),
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_metrics_service] = lambda: _MetricsStub()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            "/api/v1/admin/events/metrics/operational-dashboard?metric_date=2026-09-08"
        )

    assert response.status_code == 403
    body = response.json()
    assert body["error"]["code"] == "AUTH_FORBIDDEN"


@pytest.mark.asyncio
async def test_admin_operational_dashboard_rejects_incorrect_admin_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "admin_api_key", "test-admin-key")

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=uuid.uuid4(),
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_metrics_service] = lambda: _MetricsStub()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            "/api/v1/admin/events/metrics/operational-dashboard?metric_date=2026-09-08",
            headers={"x-admin-key": "wrong-key"},
        )

    assert response.status_code == 403
    body = response.json()
    assert body["error"]["code"] == "AUTH_FORBIDDEN"


@pytest.mark.asyncio
async def test_admin_operational_dashboard_allows_approved_principal(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "admin_api_key", "test-admin-key")

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=uuid.uuid4(),
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_metrics_service] = lambda: _MetricsStub()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(
            "/api/v1/admin/events/metrics/operational-dashboard?metric_date=2026-09-08",
            headers={"x-admin-key": "test-admin-key"},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["metric_date"] == "2026-09-08"
    assert body["chronicle_success_rate"] == 1.0


@pytest.mark.asyncio
async def test_admin_seed_sects_rejects_missing_bearer_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "admin_api_key", "test-admin-key")
    app.dependency_overrides[dependencies.get_auth_service] = lambda: _NoopAuthService()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/api/v1/admin/events/rehearsal/seed-sects",
            headers={"x-admin-key": "test-admin-key"},
            json={"player_ids": [str(uuid.uuid4())]},
        )

    assert response.status_code == 401
    body = response.json()
    assert body["error"]["code"] == "AUTH_MISSING_TOKEN"


@pytest.mark.asyncio
async def test_admin_seed_sects_rejects_missing_admin_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "admin_api_key", "test-admin-key")

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=uuid.uuid4(),
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/api/v1/admin/events/rehearsal/seed-sects",
            json={"player_ids": [str(uuid.uuid4())]},
        )

    assert response.status_code == 403
    body = response.json()
    assert body["error"]["code"] == "AUTH_FORBIDDEN"
