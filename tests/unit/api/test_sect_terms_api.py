"""GET /sects/{id}/terms: read-only display terminology, resolved from the sect's pinned pack."""

from __future__ import annotations

import uuid

import pytest
from httpx import ASGITransport, AsyncClient

from wuxia.api import dependencies
from wuxia.application.auth_service import Principal
from wuxia.core.api_errors import ApiError
from wuxia.domain.culture.builtin import builtin_registry
from wuxia.main import app


class _Result:
    def __init__(self, rows: list) -> None:
        self._rows = rows

    def all(self) -> list:
        return self._rows


class _SessionStub:
    def __init__(self, first_agent_traits: list | None) -> None:
        self._rows = [] if first_agent_traits is None else [first_agent_traits]
        self.writes = 0

    async def scalars(self, _query):
        return _Result(self._rows)

    def add(self, *_args) -> None:
        self.writes += 1


class _Auth:
    def __init__(self, owns: bool = True) -> None:
        self._owns = owns

    async def ensure_sect_owner(self, *, player_id: uuid.UUID, sect_id: uuid.UUID) -> None:
        if not self._owns:
            raise ApiError(code="AUTH_OWNERSHIP_VIOLATION", message="nope", status=403)


async def _get(traits: list | None, *, owns: bool = True) -> tuple[int, dict, _SessionStub]:
    session = _SessionStub(traits)
    sect_id = uuid.uuid4()

    async def _session_override():
        yield session

    async def _principal() -> Principal:
        return Principal(
            user_id=uuid.uuid4(), player_id=uuid.uuid4(), session_id=uuid.uuid4(), jti=uuid.uuid4()
        )

    app.dependency_overrides[dependencies.get_session] = _session_override
    app.dependency_overrides[dependencies.get_current_principal] = _principal
    app.dependency_overrides[dependencies.get_auth_service] = lambda: _Auth(owns)
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(f"/api/v1/sects/{sect_id}/terms")
    finally:
        app.dependency_overrides.clear()
    return response.status_code, response.json(), session


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "pack_key, kind, member_plural",
    [
        ("wuxia", "sect", "disciples"),
        ("nordic", "clan", "clan members"),
        ("scholar", "order", "fellows"),
        ("great_river", "lineage", "kin"),
    ],
)
async def test_terms_follow_the_pinned_pack(pack_key: str, kind: str, member_plural: str) -> None:
    pin = builtin_registry().pin(pack_key).to_dict()
    status, body, session = await _get([{"role": "sect_master", "culture_pack": pin}])
    assert status == 200
    assert body["pack_key"] == pack_key and body["pack_version"] == pin["version"]
    assert body["terms"]["community_kind"]["singular"] == kind
    assert body["terms"]["community_member"]["plural"] == member_plural
    assert session.writes == 0  # presentation only; nothing is persisted


@pytest.mark.asyncio
async def test_legacy_sect_without_a_pin_keeps_wuxia_wording() -> None:
    status, body, _ = await _get([{"role": "disciple"}])
    assert status == 200 and body["pack_key"] == "wuxia"
    assert body["terms"]["founder"]["singular"] == "sect master"
    status, body, _ = await _get(None)
    assert status == 200 and body["pack_key"] == "wuxia"


@pytest.mark.asyncio
async def test_unknown_or_altered_pin_falls_back_instead_of_failing() -> None:
    pin = builtin_registry().pin("nordic").to_dict()
    for bad in ({**pin, "content_hash": "0" * 64}, {**pin, "key": "missing_pack"}, {"key": "x"}):
        status, body, _ = await _get([{"culture_pack": bad}])
        assert status == 200 and body["pack_key"] == "wuxia"


@pytest.mark.asyncio
async def test_other_players_cannot_read_a_sects_terms() -> None:
    status, body, _ = await _get([{"role": "disciple"}], owns=False)
    assert status == 403
