"""
Unit tests for the relationship system.

Covers:
  - Score clamping and type derivation (rules)
  - Event triggers and delta application
  - Type transitions and story-worthy detection
  - Explicit MENTOR/DISCIPLE assignment and dissolution
  - process_event() integration
"""

import uuid
from datetime import UTC, datetime

import pytest

from wuxia.domain.agents.models import (
    Agent,
    CultivationStage,
    Relationship,
    RelationshipType,
)
from wuxia.domain.agents.relationship_rules import (
    ENEMY_THRESHOLD,
    FRIEND_THRESHOLD,
    STORY_WORTHY_DELTA,
    TRUSTED_COMPANION_THRESHOLD,
    derive_type,
    describe_transition,
    is_story_worthy_delta,
    score_for_type,
)
from wuxia.domain.agents.relationship_triggers import (
    assign_mentor,
    initialise_relationship,
    process_event,
)
from wuxia.domain.events.models import Event, EventParticipantRole, EventType

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _agent(name: str = "Wei Xiu") -> Agent:
    return Agent(
        id=uuid.uuid4(),
        sect_id=uuid.uuid4(),
        name=name,
        cultivation_stage=CultivationStage.QI_CONDENSATION,
    )


def _relationship(
    target_id: uuid.UUID,
    score: int = 0,
    rel_type: RelationshipType = RelationshipType.NEUTRAL,
) -> Relationship:
    return Relationship(
        id=uuid.uuid4(),
        target_agent_id=target_id,
        relationship_type=rel_type,
        score=score,
        previous_type=None,
        last_event_id=None,
        updated_at=datetime.now(UTC),
    )


def _event(
    sect_id: uuid.UUID,
    event_type: EventType,
    agent_a: Agent,
    role_a: EventParticipantRole,
    agent_b: Agent,
    role_b: EventParticipantRole,
) -> Event:
    evt = Event(
        id=uuid.uuid4(),
        sect_id=sect_id,
        event_type=event_type,
        severity=0.5,
        context={},
        occurred_at=datetime.now(UTC),
    )
    evt.add_participant(agent_a.id, role_a)
    evt.add_participant(agent_b.id, role_b)
    return evt


# ---------------------------------------------------------------------------
# Rules — derive_type
# ---------------------------------------------------------------------------


class TestDeriveType:
    def test_score_below_enemy_threshold_gives_enemy(self):
        assert derive_type(-100, RelationshipType.NEUTRAL) == RelationshipType.ENEMY
        assert derive_type(ENEMY_THRESHOLD, RelationshipType.NEUTRAL) == RelationshipType.ENEMY

    def test_score_in_rival_range(self):
        assert derive_type(-40, RelationshipType.NEUTRAL) == RelationshipType.RIVAL

    def test_score_in_neutral_range(self):
        assert derive_type(0, RelationshipType.NEUTRAL) == RelationshipType.NEUTRAL
        assert derive_type(-1, RelationshipType.NEUTRAL) == RelationshipType.NEUTRAL

    def test_score_in_friend_range(self):
        assert derive_type(FRIEND_THRESHOLD, RelationshipType.NEUTRAL) == RelationshipType.FRIEND
        assert derive_type(40, RelationshipType.NEUTRAL) == RelationshipType.FRIEND

    def test_score_in_trusted_companion_range(self):
        assert (
            derive_type(TRUSTED_COMPANION_THRESHOLD, RelationshipType.NEUTRAL)
            == RelationshipType.TRUSTED_COMPANION
        )
        assert derive_type(100, RelationshipType.NEUTRAL) == RelationshipType.TRUSTED_COMPANION

    def test_mentor_preserved_above_dissolve_threshold(self):
        assert derive_type(-30, RelationshipType.MENTOR) == RelationshipType.MENTOR

    def test_mentor_dissolved_below_threshold(self):
        result = derive_type(-50, RelationshipType.MENTOR)
        assert result == RelationshipType.RIVAL

    def test_mentor_dissolved_to_enemy_at_extreme(self):
        result = derive_type(-100, RelationshipType.MENTOR)
        assert result == RelationshipType.ENEMY

    def test_disciple_preserved_above_dissolve_threshold(self):
        assert derive_type(0, RelationshipType.DISCIPLE) == RelationshipType.DISCIPLE

    @pytest.mark.parametrize(
        "score,expected",
        [
            (-100, RelationshipType.ENEMY),
            (-70, RelationshipType.ENEMY),
            (-60, RelationshipType.ENEMY),
            (-40, RelationshipType.RIVAL),
            (-20, RelationshipType.RIVAL),
            (-19, RelationshipType.NEUTRAL),
            (0, RelationshipType.NEUTRAL),
            (19, RelationshipType.NEUTRAL),
            (20, RelationshipType.FRIEND),
            (59, RelationshipType.FRIEND),
            (60, RelationshipType.TRUSTED_COMPANION),
            (100, RelationshipType.TRUSTED_COMPANION),
        ],
    )
    def test_full_score_range(self, score: int, expected: RelationshipType):
        assert derive_type(score, RelationshipType.NEUTRAL) == expected


# ---------------------------------------------------------------------------
# Rules — helpers
# ---------------------------------------------------------------------------


class TestRuleHelpers:
    def test_score_for_type_returns_sensible_value(self):
        assert score_for_type(RelationshipType.ENEMY) == -100
        assert score_for_type(RelationshipType.NEUTRAL) == 0
        assert score_for_type(RelationshipType.TRUSTED_COMPANION) == TRUSTED_COMPANION_THRESHOLD

    def test_is_story_worthy_delta_threshold(self):
        assert is_story_worthy_delta(STORY_WORTHY_DELTA) is True
        assert is_story_worthy_delta(STORY_WORTHY_DELTA - 1) is False
        assert is_story_worthy_delta(-STORY_WORTHY_DELTA) is True

    def test_describe_transition_known_pair(self):
        desc = describe_transition(RelationshipType.NEUTRAL, RelationshipType.FRIEND)
        assert "friendship" in desc

    def test_describe_transition_unknown_pair_fallback(self):
        desc = describe_transition(RelationshipType.ENEMY, RelationshipType.DISCIPLE)
        assert "shifted" in desc or "bond" in desc


# ---------------------------------------------------------------------------
# Relationship.apply_delta
# ---------------------------------------------------------------------------


class TestApplyDelta:
    def test_positive_delta_increases_score(self):
        target = uuid.uuid4()
        rel = _relationship(target, score=0)
        rel.apply_delta(+10)
        assert rel.score == 10

    def test_clamps_at_maximum(self):
        target = uuid.uuid4()
        rel = _relationship(target, score=90)
        rel.apply_delta(+50)
        assert rel.score == 100

    def test_clamps_at_minimum(self):
        target = uuid.uuid4()
        rel = _relationship(target, score=-90)
        rel.apply_delta(-50)
        assert rel.score == -100

    def test_returns_true_on_type_transition(self):
        target = uuid.uuid4()
        rel = _relationship(target, score=18)  # just below FRIEND threshold
        transitioned = rel.apply_delta(+5)  # pushes to +23 → FRIEND
        assert transitioned is True
        assert rel.relationship_type == RelationshipType.FRIEND
        assert rel.previous_type == RelationshipType.NEUTRAL

    def test_returns_false_when_no_type_change(self):
        target = uuid.uuid4()
        rel = _relationship(target, score=5)
        transitioned = rel.apply_delta(+3)
        assert transitioned is False
        assert rel.previous_type is None

    def test_event_id_recorded(self):
        target = uuid.uuid4()
        event_id = uuid.uuid4()
        rel = _relationship(target, score=0)
        rel.apply_delta(+5, event_id=event_id)
        assert rel.last_event_id == event_id


# ---------------------------------------------------------------------------
# process_event integration
# ---------------------------------------------------------------------------


class TestProcessEvent:
    def test_betrayal_creates_large_negative_delta(self):
        sect_id = uuid.uuid4()
        traitor = _agent("Traitor")
        victim = _agent("Victim")

        # Pre-seed neutral relationship so we can observe the change
        initialise_relationship(traitor, victim.id)
        initialise_relationship(victim, traitor.id)

        evt = _event(
            sect_id,
            EventType.BETRAYAL,
            traitor,
            EventParticipantRole.INITIATOR,
            victim,
            EventParticipantRole.TARGET,
        )

        transitions = process_event(evt, [traitor, victim])

        # Both sides should have transitions (large delta)
        assert len(transitions) >= 1
        # Victim's view of traitor should be very negative
        victim_rel = victim.relationship_with(traitor.id)
        assert victim_rel is not None
        assert victim_rel.score <= -25

    def test_alliance_event_raises_score(self):
        sect_id = uuid.uuid4()
        a1 = _agent("Elder A")
        a2 = _agent("Elder B")
        initialise_relationship(a1, a2.id)
        initialise_relationship(a2, a1.id)

        evt = _event(
            sect_id,
            EventType.ALLIANCE,
            a1,
            EventParticipantRole.INITIATOR,
            a2,
            EventParticipantRole.WITNESS,
        )
        process_event(evt, [a1, a2])

        assert a1.relationship_with(a2.id).score > 0
        assert a2.relationship_with(a1.id).score > 0

    def test_transitions_returned_for_type_changes(self):
        sect_id = uuid.uuid4()
        a = _agent("Sibling A")
        b = _agent("Sibling B")
        # Start near FRIEND threshold
        initialise_relationship(a, b.id)
        initialise_relationship(b, a.id)
        a.relationship_with(b.id).score = 18  # one good event away from FRIEND

        evt = _event(
            sect_id,
            EventType.ALLIANCE,
            a,
            EventParticipantRole.INITIATOR,
            b,
            EventParticipantRole.WITNESS,
        )
        transitions = process_event(evt, [a, b])

        # At least A's view of B should transition to FRIEND
        type_transitions = [t for t in transitions if t.old_type != t.new_type]
        assert any(t.new_type == RelationshipType.FRIEND for t in type_transitions)

    def test_process_event_handles_missing_agent_gracefully(self):
        sect_id = uuid.uuid4()
        a = _agent("Known Agent")
        evt = _event(
            sect_id,
            EventType.TRAINING,
            a,
            EventParticipantRole.INITIATOR,
            _agent("Ghost"),
            EventParticipantRole.TARGET,
        )
        # Only pass one agent — the other is missing
        # Should not raise; just skip the missing participant
        transitions = process_event(evt, [a])
        assert isinstance(transitions, list)


# ---------------------------------------------------------------------------
# MENTOR / DISCIPLE assignment
# ---------------------------------------------------------------------------


class TestMentorAssignment:
    def test_assign_mentor_sets_both_roles(self):
        mentor = _agent("Master Xu")
        disciple = _agent("Young Fang")
        initialise_relationship(mentor, disciple.id)
        initialise_relationship(disciple, mentor.id)

        m_rel, d_rel = assign_mentor(mentor, disciple)

        assert m_rel.relationship_type == RelationshipType.MENTOR
        assert d_rel.relationship_type == RelationshipType.DISCIPLE

    def test_assign_mentor_fails_on_negative_relationship(self):
        from wuxia.core.exceptions import DomainError

        mentor = _agent("Bitter Elder")
        disciple = _agent("Reckless Youth")
        rel = initialise_relationship(mentor, disciple.id)
        rel.score = -10  # hostile ground

        with pytest.raises(DomainError, match="negative"):
            assign_mentor(mentor, disciple)

    def test_mentor_bond_dissolves_on_extreme_betrayal(self):
        mentor = _agent("Fallen Master")
        disciple = _agent("Loyal Disciple")
        initialise_relationship(mentor, disciple.id)
        mentor_rel = mentor.relationship_with(disciple.id)
        mentor_rel.relationship_type = RelationshipType.MENTOR
        mentor_rel.score = 60

        # Simulate catastrophic betrayal wiping out 110 points
        mentor_rel.apply_delta(-110)

        assert mentor_rel.relationship_type in (RelationshipType.ENEMY, RelationshipType.RIVAL)
        assert mentor_rel.previous_type == RelationshipType.MENTOR
