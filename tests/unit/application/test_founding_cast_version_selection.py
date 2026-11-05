"""Founding-cast version selection: new sects use V2, sects that already have a cast keep theirs."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest

from wuxia.application.auth_service import AuthService
from wuxia.core.config import settings
from wuxia.core.exceptions import DomainError


class _Result:
    def __init__(self, rows: list) -> None:
        self._rows = rows

    def all(self) -> list:
        return self._rows


class _SessionStub:
    def __init__(
        self, existing_names: list[str] | None = None, existing_traits: list | None = None
    ):
        self.names: list[str] = list(existing_names or [])
        self.traits: list = list(existing_traits or [])
        self.added = []

    async def scalars(self, query):
        return _Result(self.traits if "agents.traits" in str(query) else self.names)

    def add_all(self, agents) -> None:
        self.added.extend(agents)
        self.names.extend(agent.name for agent in agents)
        self.traits.extend(agent.traits for agent in agents)

    async def flush(self) -> None:
        return None


def _version(roster) -> set[int]:
    return {traits["cast_generation_version"] for _, _, traits in roster}


def test_dispatch_by_explicit_version() -> None:
    sect_id = uuid.UUID(int=11)
    assert _version(AuthService._compose_founder_roster(sect_id, generation_version=1)) == {1}
    assert _version(AuthService._compose_founder_roster(sect_id, generation_version=2)) == {2}
    with pytest.raises(DomainError, match="Unsupported"):
        AuthService._compose_founder_roster(sect_id, generation_version=3)


def test_default_version_comes_from_settings(monkeypatch) -> None:
    sect_id = uuid.UUID(int=12)
    assert settings.founding_cast_version == 2
    assert _version(AuthService._compose_founder_roster(sect_id)) == {2}
    monkeypatch.setattr(settings, "founding_cast_version", 1)
    assert _version(AuthService._compose_founder_roster(sect_id)) == {1}


def test_v1_output_is_unchanged_by_the_v2_work() -> None:
    cast = AuthService._compose_founder_roster(uuid.UUID(int=1), generation_version=1)
    assert [traits["role"] for _, _, traits in cast] == [
        "sect_master",
        "founding_elder",
        "disciple",
        "disciple",
        "disciple",
    ]
    assert all("culture_pack" not in traits for _, _, traits in cast)
    assert AuthService._compose_founder_roster(uuid.UUID(int=1), generation_version=1) == cast


def test_v2_situation_key_tracks_only_the_compatible_opening_kernel() -> None:
    saw_eligible_kernel = False
    for seed in range(1, 257):
        roster = AuthService._compose_founder_roster(
            uuid.UUID(int=seed), generation_version=2
        )
        lead_traits = roster[2][2]
        if lead_traits["opening_kernel"] == "overlooked_detail":
            saw_eligible_kernel = True
            assert lead_traits["opening_situation_key"] == "founding.courtyard_record.v1"
        else:
            assert "opening_situation_key" not in lead_traits
    assert saw_eligible_kernel


@pytest.mark.asyncio
async def test_new_sect_is_provisioned_with_v2_and_persists_version_seed_and_pack() -> None:
    session = _SessionStub()
    sect_id = uuid.uuid4()
    service = AuthService(session)
    await service._provision_founder_roster(sect_id=sect_id, created_at=datetime.now(UTC))
    await service._provision_founder_roster(sect_id=sect_id, created_at=datetime.now(UTC))

    assert len(session.added) == 5
    assert len({agent.name for agent in session.added}) == 5
    for agent in session.added:
        meta = agent.traits[0]
        assert meta["cast_generation_version"] == 2
        assert meta["cast_seed"] == str(sect_id)
        assert meta["culture_pack"]["key"] == "wuxia" and meta["culture_pack"]["version"] == "1.2.0"
        assert len(meta["culture_pack"]["content_hash"]) == 64


@pytest.mark.asyncio
async def test_sect_with_a_v1_cast_keeps_v1(monkeypatch) -> None:
    sect_id = uuid.UUID(int=21)
    v1 = AuthService._compose_founder_roster(sect_id, generation_version=1)
    session = _SessionStub(
        existing_names=[name for name, _, _ in v1],
        existing_traits=[[traits] for _, _, traits in v1],
    )
    seen: list[int | None] = []
    real = AuthService._compose_founder_roster

    def spy(sect, generation_version=None):
        seen.append(generation_version)
        return real(sect, generation_version=generation_version)

    monkeypatch.setattr(AuthService, "_compose_founder_roster", staticmethod(spy))
    await AuthService(session)._provision_founder_roster(
        sect_id=sect_id, created_at=datetime.now(UTC)
    )
    assert seen == [1] and session.added == []


@pytest.mark.asyncio
async def test_legacy_agents_without_a_version_marker_are_treated_as_v1(monkeypatch) -> None:
    session = _SessionStub(existing_names=["Someone"], existing_traits=[[{"role": "disciple"}]])
    seen: list[int | None] = []
    real = AuthService._compose_founder_roster

    def spy(sect, generation_version=None):
        seen.append(generation_version)
        return real(sect, generation_version=generation_version)

    monkeypatch.setattr(AuthService, "_compose_founder_roster", staticmethod(spy))
    await AuthService(session)._provision_founder_roster(
        sect_id=uuid.UUID(int=22), created_at=datetime.now(UTC)
    )
    assert seen == [1]
