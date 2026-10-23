from __future__ import annotations

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from httpx import ASGITransport, AsyncClient

import wuxia.api.v1.sects as sects_api
from wuxia.api import dependencies
from wuxia.application.auth_service import Principal
from wuxia.core.api_errors import ApiError
from wuxia.main import app


class _AuthService:
    async def ensure_sect_owner(self, *, player_id: uuid.UUID, sect_id: uuid.UUID) -> None:
        return None


class _Session:
    async def execute(self, _query):
        raise AssertionError("site query should use the repository adapter")


@pytest.fixture(autouse=True)
def _enable_history_layer(monkeypatch):
    monkeypatch.setattr(sects_api.settings, "alpha_history_layer_enabled", True)


def _site(
    *, visibility_scope: str, origin_sect_id: uuid.UUID | None, has_resolution_profile: bool = False
):
    return SimpleNamespace(
        id=uuid.uuid4(),
        source_event_id=uuid.uuid4(),
        site_kind="archive_ruin",
        origin_family="disaster",
        source_subject_id=uuid.uuid4(),
        region_id=uuid.uuid4(),
        origin_sect_id=origin_sect_id,
        visibility_scope=visibility_scope,
        lifecycle_state="ruined",
        version=1,
        last_transition_event_id=uuid.uuid4(),
        resolution_profile={"site_name": "private detail"} if has_resolution_profile else None,
        created_at=datetime.now(UTC),
    )


@pytest.mark.asyncio
async def test_historical_sites_endpoint_returns_repository_visibility_projection(monkeypatch):
    player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    private_site = _site(
        visibility_scope="private", origin_sect_id=sect_id, has_resolution_profile=True
    )
    regional_site = _site(visibility_scope="regional", origin_sect_id=uuid.uuid4())
    captured = {}

    async def _principal() -> Principal:
        return Principal(
            user_id=uuid.uuid4(), player_id=player_id, session_id=uuid.uuid4(), jti=uuid.uuid4()
        )

    async def _sites(_session, requested_sect_id):
        captured["sect_id"] = requested_sect_id
        return [private_site, regional_site]

    monkeypatch.setattr(sects_api, "list_sites_for_sect", _sites)
    app.dependency_overrides[dependencies.get_current_principal] = _principal
    app.dependency_overrides[dependencies.get_session] = _Session
    app.dependency_overrides[dependencies.get_auth_service] = _AuthService
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(f"/api/v1/sects/{sect_id}/historical-sites")
        assert response.status_code == 200
        assert captured["sect_id"] == sect_id
        body = response.json()
        assert len(body) == 2
        assert body[0]["visibility_scope"] == "private"
        assert body[0]["origin_sect_id"] == str(sect_id)
        assert body[1]["visibility_scope"] == "regional"
        assert body[1]["lifecycle_state"] == "ruined"
        assert body[0]["origin_family"] == "disaster"
        assert body[0]["last_transition_event_id"] is not None
        assert body[0]["has_resolution_profile"] is True
        assert body[1]["has_resolution_profile"] is False
        assert "resolution_profile" not in body[0]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_historical_sites_endpoint_denies_before_reading(monkeypatch):
    sect_id = uuid.uuid4()

    class _Denied:
        async def ensure_sect_owner(self, *, player_id: uuid.UUID, sect_id: uuid.UUID) -> None:
            raise ApiError(code="AUTH_FORBIDDEN", message="not owner", status=403)

    async def _principal() -> Principal:
        return Principal(
            user_id=uuid.uuid4(), player_id=uuid.uuid4(), session_id=uuid.uuid4(), jti=uuid.uuid4()
        )

    async def _unexpected_read(*_args):
        raise AssertionError("site records must not be queried before ownership succeeds")

    monkeypatch.setattr(sects_api, "list_sites_for_sect", _unexpected_read)
    app.dependency_overrides[dependencies.get_current_principal] = _principal
    app.dependency_overrides[dependencies.get_session] = _Session
    app.dependency_overrides[dependencies.get_auth_service] = _Denied
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(f"/api/v1/sects/{sect_id}/historical-sites")
        assert response.status_code == 403
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_historical_sites_are_hidden_when_feature_flag_is_off(monkeypatch):
    sect_id = uuid.uuid4()
    monkeypatch.setattr(sects_api.settings, "alpha_history_layer_enabled", False)

    async def _principal() -> Principal:
        return Principal(
            user_id=uuid.uuid4(), player_id=uuid.uuid4(), session_id=uuid.uuid4(), jti=uuid.uuid4()
        )

    app.dependency_overrides[dependencies.get_current_principal] = _principal
    app.dependency_overrides[dependencies.get_session] = _Session
    app.dependency_overrides[dependencies.get_auth_service] = _AuthService
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(f"/api/v1/sects/{sect_id}/historical-sites")
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "FEATURE_NOT_FOUND"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_expedition_history_endpoint_returns_resolution_state(monkeypatch):
    player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    site_id = uuid.uuid4()
    submission_id = uuid.uuid4()
    captured = {}
    row = SimpleNamespace(
        id=submission_id,
        site_id=site_id,
        sect_id=sect_id,
        leader_agent_id=uuid.uuid4(),
        member_agent_ids=[str(uuid.uuid4())],
        strategy="grouped",
        status="submitted",
        resolution_status="pending",
        submitted_at=datetime.now(UTC),
        outcome=None,
        resolution_event_id=None,
        discovery_event_ids=[],
        resolution_blockers=["site_not_expedition_ready"],
        resolved_at=None,
    )

    async def _principal() -> Principal:
        return Principal(
            user_id=uuid.uuid4(), player_id=player_id, session_id=uuid.uuid4(), jti=uuid.uuid4()
        )

    async def _submissions(_session, *, player_id: uuid.UUID, sect_id: uuid.UUID, limit: int):
        captured.update(player_id=player_id, sect_id=sect_id, limit=limit)
        return [row]

    monkeypatch.setattr(sects_api, "list_expedition_submissions", _submissions)
    app.dependency_overrides[dependencies.get_current_principal] = _principal
    app.dependency_overrides[dependencies.get_session] = _Session
    app.dependency_overrides[dependencies.get_auth_service] = _AuthService
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(f"/api/v1/sects/{sect_id}/expeditions")
        assert response.status_code == 200
        assert captured == {"player_id": player_id, "sect_id": sect_id, "limit": 50}
        payload = response.json()[0]
        assert payload["id"] == str(submission_id)
        assert payload["resolution_status"] == "pending"
        assert payload["resolution_blockers"] == ["site_not_expedition_ready"]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_expedition_result_view_requires_resolution_and_records_telemetry(monkeypatch):
    player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    submission_id = uuid.uuid4()
    row = SimpleNamespace(resolution_status="resolved")
    captured = {}

    class _ResultSession(_Session):
        async def scalar(self, _query):
            return row

    async def _principal() -> Principal:
        return Principal(
            user_id=uuid.uuid4(), player_id=player_id, session_id=uuid.uuid4(), jti=uuid.uuid4()
        )

    def _record(**kwargs):
        captured.update(kwargs)

    monkeypatch.setattr(sects_api, "_record_engagement_event", _record)
    app.dependency_overrides[dependencies.get_current_principal] = _principal
    app.dependency_overrides[dependencies.get_session] = _ResultSession
    app.dependency_overrides[dependencies.get_auth_service] = _AuthService
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                f"/api/v1/sects/{sect_id}/expeditions/{submission_id}/viewed"
            )
        assert response.status_code == 204
        assert captured["event_type"] == "historical_expedition_result_viewed"
        assert captured["metadata"] == {"submission_id": str(submission_id)}
    finally:
        app.dependency_overrides.clear()
