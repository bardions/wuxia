from __future__ import annotations

import uuid
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from httpx import ASGITransport, AsyncClient

from wuxia.api import dependencies
from wuxia.api import public
from wuxia.application.auth_service import Principal
from wuxia.domain.agents.models import CultivationStage
from wuxia.domain.sect.models import SectTier
from wuxia.main import app


class _AgentQueryStub:
    def __init__(self, expected_player_id: uuid.UUID) -> None:
        self.expected_player_id = expected_player_id

    async def list_agents(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID | None,
        limit: int,
        offset: int,
    ) -> list[SimpleNamespace]:
        assert sect_id is None
        assert player_id == self.expected_player_id
        return [
            SimpleNamespace(
                id=uuid.uuid4(),
                sect_id=uuid.uuid4(),
                name="Lin Mei",
                cultivation_stage=CultivationStage.FOUNDATION,
                qi_affinity=1.1,
                loyalty=0.8,
                traits=[],
                goals=[],
                created_at=datetime.now(tz=timezone.utc),
            )
        ]


class _PlayerQueryStub:
    def __init__(self, expected_player_id: uuid.UUID) -> None:
        self.expected_player_id = expected_player_id

    async def get_player(
        self,
        *,
        player_id: uuid.UUID | None,
        username: str | None,
    ) -> SimpleNamespace:
        assert username is None
        assert player_id == self.expected_player_id
        return SimpleNamespace(
            id=self.expected_player_id,
            username="owner",
            email="owner@example.com",
            created_at=datetime.now(tz=timezone.utc),
            last_active_at=datetime.now(tz=timezone.utc),
            sects=[
                SimpleNamespace(
                    id=uuid.uuid4(),
                    name="Owner Sect",
                    tier=SectTier.MORTAL,
                    qi_current=100.0,
                    qi_lifetime_total=150.0,
                )
            ],
        )


class _AuthServiceNoop:
    async def ensure_sect_owner(self, *, player_id: uuid.UUID, sect_id: uuid.UUID) -> None:  # pragma: no cover
        return


@pytest.mark.asyncio
async def test_agents_omitted_sect_id_are_scoped_to_authenticated_player() -> None:
    owner_player_id = uuid.uuid4()

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    def _agent_query_override() -> _AgentQueryStub:
        return _AgentQueryStub(expected_player_id=owner_player_id)

    def _auth_service_override() -> _AuthServiceNoop:
        return _AuthServiceNoop()

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_agent_query_service] = _agent_query_override
    app.dependency_overrides[dependencies.get_auth_service] = _auth_service_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/agents")
        assert response.status_code == 200
        body = response.json()
        assert len(body) == 1
        assert body[0]["name"] == "Lin Mei"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_public_routes_are_single_mounted_under_v1() -> None:
    owner_player_id = uuid.uuid4()

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    def _agent_query_override() -> _AgentQueryStub:
        return _AgentQueryStub(expected_player_id=owner_player_id)

    def _auth_service_override() -> _AuthServiceNoop:
        return _AuthServiceNoop()

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_agent_query_service] = _agent_query_override
    app.dependency_overrides[dependencies.get_auth_service] = _auth_service_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/agents")
            assert response.status_code == 200
            assert response.json()[0]["name"] == "Lin Mei"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_legacy_public_paths_redirect_to_v1() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        for legacy_path, canonical_path in {
            "/player": "/api/v1/player",
            "/agents": "/api/v1/agents",
            "/events": "/api/v1/events",
            "/chronicle": "/api/v1/chronicle",
            "/steps": "/api/v1/steps",
            "/allocate-qi": "/api/v1/allocate-qi",
            "/relationships/interactions": "/api/v1/relationships/interactions",
        }.items():
            response = await client.get(legacy_path, follow_redirects=False)
            assert response.status_code == 307
            assert response.headers["location"] == canonical_path


@pytest.mark.asyncio
async def test_player_endpoint_ignores_foreign_player_selector() -> None:
    owner_player_id = uuid.uuid4()
    foreign_player_id = uuid.uuid4()

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    def _player_query_override() -> _PlayerQueryStub:
        return _PlayerQueryStub(expected_player_id=owner_player_id)

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_player_query_service] = _player_query_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(f"/api/v1/player?player_id={foreign_player_id}")
        assert response.status_code == 200
        body = response.json()
        assert body["id"] == str(owner_player_id)
        assert body["username"] == "owner"
    finally:
        app.dependency_overrides.clear()
