from __future__ import annotations

import uuid

import pytest
from httpx import ASGITransport, AsyncClient

from wuxia.api import dependencies
from wuxia.application.auth_service import Principal
from wuxia.main import app


class _SessionStub:
    def __init__(self, existing_sect_player_ids: set[uuid.UUID] | None = None) -> None:
        self._players: dict[uuid.UUID, object] = {}
        self._sects: dict[uuid.UUID, object] = {}
        self._existing_sect_player_ids = existing_sect_player_ids or set()

    async def get(self, model, key):
        model_name = getattr(model, "__name__", "")
        if model_name == "PlayerORM":
            return self._players.get(key)
        return None

    async def scalar(self, query):
        query_text = str(query)
        if "FROM sects" not in query_text:
            return None
        params = query.compile().params
        player_id = next(
            (value for key, value in params.items() if key.startswith("player_id")), None
        )
        if player_id is None:
            return None
        for sect in self._sects.values():
            if sect.player_id == player_id and sect.player_id in self._existing_sect_player_ids:
                return sect
        return None

    async def flush(self):
        return None

    def add(self, obj):
        model_name = obj.__class__.__name__
        if model_name == "SectORM":
            if getattr(obj, "id", None) is None:
                obj.id = uuid.uuid4()
            self._sects[obj.id] = obj


@pytest.fixture(autouse=True)
def _clear_overrides() -> None:
    app.dependency_overrides.clear()
    yield
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_admin_seed_rehearsal_sects_creates_owned_sects_for_players() -> None:
    player_id = uuid.uuid4()
    session_stub = _SessionStub()
    session_stub._players[player_id] = type("Player", (), {"id": player_id})()

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=uuid.uuid4(),
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    async def _session_override():
        yield session_stub

    def _admin_guard_override() -> None:
        return None

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_session] = _session_override
    app.dependency_overrides[dependencies.require_admin] = _admin_guard_override

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/api/v1/admin/events/rehearsal/seed-sects",
            json={"player_ids": [str(player_id)]},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["created_count"] == 1
    assert body["existing_count"] == 0
    assert body["missing_players"] == []
    assert body["seeded"][0]["player_id"] == str(player_id)
    assert body["seeded"][0]["created"] is True


@pytest.mark.asyncio
async def test_admin_seed_rehearsal_sects_reuses_existing_owned_sect() -> None:
    player_id = uuid.uuid4()
    existing_sect_id = uuid.uuid4()
    session_stub = _SessionStub(existing_sect_player_ids={player_id})
    session_stub._players[player_id] = type("Player", (), {"id": player_id})()
    session_stub._sects[existing_sect_id] = type(
        "Sect",
        (),
        {"id": existing_sect_id, "player_id": player_id},
    )()

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=uuid.uuid4(),
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    async def _session_override():
        yield session_stub

    def _admin_guard_override() -> None:
        return None

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_session] = _session_override
    app.dependency_overrides[dependencies.require_admin] = _admin_guard_override

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/api/v1/admin/events/rehearsal/seed-sects",
            json={"player_ids": [str(player_id)]},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["created_count"] == 0
    assert body["existing_count"] == 1
    assert body["missing_players"] == []
    assert body["seeded"][0]["sect_id"] == str(existing_sect_id)
    assert body["seeded"][0]["created"] is False


@pytest.mark.asyncio
async def test_admin_seed_rehearsal_sects_reports_missing_players() -> None:
    missing_player_id = uuid.uuid4()
    session_stub = _SessionStub()

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=uuid.uuid4(),
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    async def _session_override():
        yield session_stub

    def _admin_guard_override() -> None:
        return None

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_session] = _session_override
    app.dependency_overrides[dependencies.require_admin] = _admin_guard_override

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/api/v1/admin/events/rehearsal/seed-sects",
            json={"player_ids": [str(missing_player_id)]},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["created_count"] == 0
    assert body["existing_count"] == 0
    assert body["missing_players"] == [str(missing_player_id)]
    assert body["seeded"] == []
