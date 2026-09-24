from datetime import UTC, datetime
import uuid

import pytest

from wuxia.application.auth_service import AuthService
from wuxia.domain.agents.models import CultivationStage


class _ScalarResult:
    def __init__(self, values: list[str]) -> None:
        self._values = values

    def all(self) -> list[str]:
        return self._values


class _SessionStub:
    def __init__(self) -> None:
        self.names: list[str] = []
        self.added = []

    async def scalars(self, _query):
        return _ScalarResult(self.names)

    def add_all(self, agents) -> None:
        self.added.extend(agents)
        self.names.extend(agent.name for agent in agents)


@pytest.mark.asyncio
async def test_founder_roster_provisions_five_roles_and_is_idempotent() -> None:
    session = _SessionStub()
    service = AuthService(session)
    sect_id = uuid.uuid4()
    created_at = datetime.now(UTC)

    await service._provision_founder_roster(sect_id=sect_id, created_at=created_at)
    await service._provision_founder_roster(sect_id=sect_id, created_at=created_at)

    assert len(session.added) == 5
    assert [agent.name for agent in session.added] == [
        "Sect Master",
        "Founding Elder",
        "Martial Seed Disciple",
        "Elemental Seed Disciple",
        "Discipline Seed Disciple",
    ]
    assert [agent.cultivation_stage for agent in session.added] == [
        CultivationStage.FOUNDATION,
        CultivationStage.FOUNDATION,
        CultivationStage.QI_CONDENSATION,
        CultivationStage.QI_CONDENSATION,
        CultivationStage.QI_CONDENSATION,
    ]
    assert session.added[0].traits[0]["temperament"] == "balanced"
    assert session.added[0].traits[0]["dilemma"] != ""
    assert session.added[0].traits[0]["opening_line"] != ""
    assert session.added[1].traits[0]["cultivation_rank"] == "high"
    assert session.added[1].traits[0]["latent_discipline"] == "alchemy"
    assert session.added[1].traits[0]["title"] == "Elder Ren"
    assert session.added[2].traits[0]["latent_affinity"] == {
        "category": "weapon",
        "value": "spear",
    }
    assert session.added[2].traits[0]["title"] == "Mei"
    assert "disgraced merchant clan" in session.added[2].traits[0]["dilemma"]
    assert session.added[3].traits[0]["latent_affinity"]["category"] == "element"
    assert session.added[3].traits[0]["title"] == "Li Shen"
    assert session.added[4].traits[0]["latent_affinity"]["category"] == "discipline"
    assert session.added[4].traits[0]["title"] == "Han Zhen"