"""Relationship hooks and stored beats read as people, not as mechanics."""

from __future__ import annotations

import uuid

import pytest

from wuxia.application.simulation_service import DailySimulationWorker
from wuxia.domain.agents.models import RelationshipType
from wuxia.domain.agents.relationship_interactions import (
    RelationshipInteractionKind,
    build_story_hook,
    get_interaction_rule,
)

WORKER = DailySimulationWorker.__new__(DailySimulationWorker)


def _quiet_hook(kind: RelationshipInteractionKind) -> str:
    return build_story_hook(
        kind=kind,
        old_type=RelationshipType.NEUTRAL,
        new_type=RelationshipType.NEUTRAL,
        score_before=0,
        score_after=5,
    )


@pytest.mark.parametrize("kind", list(RelationshipInteractionKind))
def test_the_default_hook_is_the_interactions_own_story_frame(
    kind: RelationshipInteractionKind,
) -> None:
    hook = _quiet_hook(kind)
    frame = get_interaction_rule(kind).narrative_frame
    assert hook == f"{frame[:1].upper()}{frame[1:]}."
    assert "_" not in hook and "leverage" not in hook


def test_stronger_hooks_are_unchanged() -> None:
    assert (
        build_story_hook(
            kind=RelationshipInteractionKind.LIFE_DEBT,
            old_type=RelationshipType.FRIEND,
            new_type=RelationshipType.FRIEND,
            score_before=60,
            score_after=85,
        )
        == "oath-worthy trust now invites joint destiny arcs"
    )


def test_a_beat_names_the_two_people_and_the_frame() -> None:
    text = WORKER._render_relationship_beat_narrative(
        interaction_kind="public_praise",
        hooks=[
            "Status shift through public recognition.",
            "Status shift through public recognition.",
        ],
        pair_names={uuid.UUID(int=1): "Mei", uuid.UUID(int=2): "Elder Ren"},
    )
    assert text == "Mei and Elder Ren: status shift through public recognition."


def test_a_beat_keeps_distinct_hooks_once_in_order() -> None:
    text = WORKER._render_relationship_beat_narrative(
        interaction_kind="broken_promise",
        hooks=[
            "bond shifted from friend to rival",
            "fracture arc opened after goodwill collapse",
            "bond shifted from friend to rival",
        ],
        pair_names={uuid.UUID(int=1): "Mei", uuid.UUID(int=2): "Han"},
    )
    assert text == (
        "Mei and Han: trust fracture after failed oath. "
        "bond shifted from friend to rival fracture arc opened after goodwill collapse"
    )


def test_a_beat_without_names_or_with_an_unknown_kind_still_reads_plainly() -> None:
    assert (
        WORKER._render_relationship_beat_narrative(interaction_kind="shared_training", hooks=[])
        == "Mutual growth under pressure."
    )
    unknown = WORKER._render_relationship_beat_narrative(interaction_kind="odd_new_kind", hooks=[])
    assert unknown == "Odd new kind."
    assert "Relationship beat" not in unknown
