"""Tests for sect naming and renaming API."""

from __future__ import annotations

import uuid
from types import SimpleNamespace

import pytest
from httpx import AsyncClient

from wuxia.api import dependencies
from wuxia.application.auth_service import Principal
from wuxia.core.api_errors import ApiError
from wuxia.domain.sect.models import SectSpecialization, SectSpecializationTier, SectTier
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.main import app


class _FakeAuthService:
    async def ensure_sect_owner(self, *, player_id: uuid.UUID, sect_id: uuid.UUID) -> None:
        if sect_id == uuid.UUID("00000000-0000-0000-0000-000000000001"):
            return
        raise ApiError(code="AUTH_OWNERSHIP_VIOLATION", message="Not owner", status=403)


class _FakeSession:
    def __init__(self, sect: SectORM, existing_names: set[str] | None = None) -> None:
        self._sect = sect
        self._existing_names = existing_names or set()

    async def get(self, _model, sect_id):
        if sect_id == self._sect.id:
            return self._sect
        return None

    async def scalar(self, stmt):
        return None

    async def execute(self, stmt):
        return SimpleNamespace(scalars=lambda: SimpleNamespace(all=lambda: []))

    async def flush(self):
        pass


@pytest.mark.asyncio
async def test_update_sect_name_success(client: AsyncClient) -> None:
    sect_id = uuid.UUID("00000000-0000-0000-0000-000000000001")
    player_id = uuid.UUID("11111111-1111-1111-1111-111111111111")

    sect = SectORM(
        id=sect_id,
        player_id=player_id,
        name="Old Sect Name",
        tier=SectTier.MORTAL,
        qi_current=100.0,
        qi_lifetime_total=500.0,
        momentum_current=80.0,
        momentum_cap=100.0,
        specialization=SectSpecialization.BALANCED,
        specialization_tier=SectSpecializationTier.FOUNDER,
        evolution_mastery_states={},
        evolution_identity_summary={},
    )

    fake_session = _FakeSession(sect)
    fake_auth = _FakeAuthService()

    app.dependency_overrides[dependencies.get_session] = lambda: fake_session
    app.dependency_overrides[dependencies.get_auth_service] = lambda: fake_auth
    app.dependency_overrides[dependencies.get_current_principal] = lambda: Principal(
        user_id=uuid.uuid4(),
        player_id=player_id,
        session_id=uuid.uuid4(),
        jti=uuid.uuid4(),
    )

    try:
        response = await client.patch(
            f"/api/v1/sects/{sect_id}/name",
            json={"name": "Celestial Phoenix Sect"},
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["name"] == "Celestial Phoenix Sect"
        assert sect.name == "Celestial Phoenix Sect"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_update_sect_name_invalid_length(client: AsyncClient) -> None:
    sect_id = uuid.UUID("00000000-0000-0000-0000-000000000001")
    player_id = uuid.UUID("11111111-1111-1111-1111-111111111111")

    sect = SectORM(
        id=sect_id,
        player_id=player_id,
        name="Old Sect Name",
        tier=SectTier.MORTAL,
        qi_current=100.0,
        qi_lifetime_total=500.0,
        momentum_current=80.0,
        momentum_cap=100.0,
        specialization=SectSpecialization.BALANCED,
        specialization_tier=SectSpecializationTier.FOUNDER,
        evolution_mastery_states={},
        evolution_identity_summary={},
    )

    fake_session = _FakeSession(sect)
    fake_auth = _FakeAuthService()

    app.dependency_overrides[dependencies.get_session] = lambda: fake_session
    app.dependency_overrides[dependencies.get_auth_service] = lambda: fake_auth
    app.dependency_overrides[dependencies.get_current_principal] = lambda: Principal(
        user_id=uuid.uuid4(),
        player_id=player_id,
        session_id=uuid.uuid4(),
        jti=uuid.uuid4(),
    )

    try:
        response = await client.patch(
            f"/api/v1/sects/{sect_id}/name",
            json={"name": "A"},
        )
        assert response.status_code == 422
    finally:
        app.dependency_overrides.clear()
