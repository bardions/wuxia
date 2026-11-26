import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from wuxia.application.auth_service import AuthService
from wuxia.core.config import settings
from wuxia.domain.agents.models import CultivationStage


class _ScalarResult:
    def __init__(self, values: list[str]) -> None:
        self._values = values

    def all(self) -> list[str]:
        return self._values


class _SessionStub:
    def __init__(self) -> None:
        self.traits: list[list] = []
        self.added = []

    async def scalars(self, _query):
        return _ScalarResult(self.traits)

    def add_all(self, agents) -> None:
        self.added.extend(agents)
        self.traits.extend(agent.traits for agent in agents)

    async def flush(self) -> None:
        return None


@pytest.mark.asyncio
async def test_founder_roster_is_seeded_varied_and_idempotent() -> None:
    session = _SessionStub()
    service = AuthService(session)
    sect_id = uuid.uuid4()
    created_at = datetime.now(UTC)

    first_composition = service._compose_founder_roster(sect_id, generation_version=1)
    same_seed_composition = service._compose_founder_roster(sect_id, generation_version=1)
    different_seed_composition = service._compose_founder_roster(uuid.uuid4(), generation_version=1)
    assert first_composition == same_seed_composition
    assert [entry[0] for entry in first_composition] != [
        entry[0] for entry in different_seed_composition
    ]

    await service._provision_founder_roster(
        sect_id=sect_id, created_at=created_at, generation_version=1
    )
    await service._provision_founder_roster(
        sect_id=sect_id, created_at=created_at, generation_version=1
    )

    assert len(session.added) == 5
    assert [agent.name for agent in session.added] == [entry[0] for entry in first_composition]
    assert len({agent.name for agent in session.added}) == 5
    assert [agent.cultivation_stage for agent in session.added] == [
        CultivationStage.FOUNDATION,
        CultivationStage.FOUNDATION,
        CultivationStage.QI_CONDENSATION,
        CultivationStage.QI_CONDENSATION,
        CultivationStage.QI_CONDENSATION,
    ]
    assert session.added[0].traits[0]["role"] == "sect_master"
    assert session.added[0].traits[0]["founding_order"] == 0
    assert session.added[0].traits[0]["dilemma"] != ""
    assert session.added[0].traits[0]["opening_line"] != ""
    assert session.added[0].traits[0]["cast_generation_version"] == 1
    assert session.added[0].traits[0]["cast_seed"] == str(sect_id)
    assert session.added[1].traits[0]["role"] == "founding_elder"
    assert session.added[1].traits[0]["founding_order"] == 1
    assert session.added[1].traits[0]["dilemma"]
    assert session.added[2].traits[0]["role"] == "disciple"
    assert session.added[2].traits[0]["opening_scene"]
    assert session.added[2].traits[0]["opening_tension"]
    assert session.added[2].traits[0]["opening_question"]
    assert len({agent.traits[0]["temperament"] for agent in session.added[2:]}) == 3
    assert all(
        agent.traits[0]["ambition"] and agent.traits[0]["behavior_cue"] for agent in session.added
    )


def test_founder_cast_sampling_preserves_quality_and_varies_across_seeds() -> None:
    name_sets: set[tuple[str, ...]] = set()
    opening_scenes: set[str] = set()
    expected_roles = ("sect_master", "founding_elder", "disciple", "disciple", "disciple")

    for seed in range(1, 257):
        cast = AuthService._compose_founder_roster(uuid.UUID(int=seed), generation_version=1)
        names = tuple(member[0] for member in cast)
        traits = tuple(member[2] for member in cast)

        assert len(cast) == 5
        assert len(set(names)) == 5
        assert tuple(profile["role"] for profile in traits) == expected_roles
        assert tuple(profile["founding_order"] for profile in traits) == tuple(range(5))
        assert all(profile.get("cast_generation_version") == 1 for profile in traits)
        assert all(profile.get("cast_seed") == str(uuid.UUID(int=seed)) for profile in traits)
        assert all(profile.get("dilemma") and profile.get("fear") for profile in traits)
        assert all(profile.get("ambition") and profile.get("behavior_cue") for profile in traits)
        assert all(
            profile.get("relationship_stake") and profile.get("opening_line") for profile in traits
        )
        assert len({traits[index]["temperament"] for index in range(2, 5)}) == 3

        scene = str(traits[2]["opening_scene"]).format(
            elder=names[1],
            lead=names[2],
            witness=names[3],
        )
        assert names[1] in scene
        assert names[2] in scene
        assert names[3] in scene
        name_sets.add(names)
        opening_scenes.add(scene)

    assert len(name_sets) > 250
    assert len(opening_scenes) >= 5


@pytest.mark.asyncio
@pytest.mark.parametrize("enabled", [False, True])
async def test_foundation_scene_situation_obeys_story_issue_flag(
    monkeypatch,
    enabled: bool,
) -> None:
    monkeypatch.setattr(settings, "story_issues_enabled", enabled)
    sect_id = uuid.UUID(int=1)
    roster = AuthService._compose_founder_roster(sect_id, generation_version=2)
    agents = [
        SimpleNamespace(
            id=uuid.uuid5(sect_id, f"founder:{traits['founding_order']}"),
            name=name,
            traits=[traits],
        )
        for name, _stage, traits in roster
    ]

    class _SceneSession:
        def __init__(self) -> None:
            self.added = []

        async def scalars(self, _query):
            return _ScalarResult(agents)

        def add(self, item) -> None:
            self.added.append(item)

        async def flush(self) -> None:
            return None

    session = _SceneSession()
    await AuthService(session)._record_foundation_scene(
        sect_id=sect_id,
        occurred_at=datetime.now(UTC),
        simulation_date=datetime.now(UTC).date(),
    )
    opening = next(item for item in session.added if hasattr(item, "context"))
    context = opening.context

    assert ("founding_situation" in context) is enabled
    if enabled:
        assert [option["kind"] for option in context["response_options"]] == [
            "record_both_accounts",
            "defer_for_review",
        ]
        assert [
            option["kind"] for option in context["founding_situation_legacy_response_options"]
        ] == [
            "stay_with_them",
            "ask_what_they_saw",
            "invite_them_to_speak",
        ]
    else:
        assert [option["kind"] for option in context["response_options"]] == [
            "stay_with_them",
            "ask_what_they_saw",
            "invite_them_to_speak",
        ]
