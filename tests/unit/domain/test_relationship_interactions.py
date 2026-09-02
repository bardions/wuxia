from __future__ import annotations

from wuxia.domain.agents.models import RelationshipType
from wuxia.domain.agents.relationship_interactions import (
    RelationshipInteractionKind,
    build_story_hook,
    get_interaction_rule,
)


def test_shared_training_rule_is_positive_for_both_sides() -> None:
    rule = get_interaction_rule(RelationshipInteractionKind.SHARED_TRAINING)

    assert rule.source_delta > 0
    assert rule.target_delta > 0


def test_secret_betrayal_rule_is_strongly_negative() -> None:
    rule = get_interaction_rule(RelationshipInteractionKind.SECRET_BETRAYAL)

    assert rule.source_delta < 0
    assert rule.target_delta < 0
    assert abs(rule.target_delta) > abs(rule.source_delta)


def test_story_hook_mentions_transition_when_type_changes() -> None:
    hook = build_story_hook(
        kind=RelationshipInteractionKind.BROKEN_PROMISE,
        old_type=RelationshipType.FRIEND,
        new_type=RelationshipType.RIVAL,
        score_before=40,
        score_after=-30,
    )

    assert "shifted" in hook
    assert "friend" in hook
    assert "rival" in hook
