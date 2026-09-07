"""
Relationship triggers — how events change relationship scores and when
those changes are significant enough to generate a story.

Architecture
────────────
  process_event(event, participant_agents)
      → for every (source, target) pair among participants
      → look up delta from EVENT_DELTAS table
      → call source_agent.apply_relationship_delta(target_id, delta, event.id)
      → collect RelationshipTransition for every type change or large delta
      → return list[RelationshipTransition]

  The caller (application layer) passes RelationshipTransitions to the
  storyteller to generate narrative.

Rules
─────
  - Relationships are directional: each agent has their own perspective.
  - Some events affect both directions asymmetrically (e.g. BETRAYAL hurts
    the victim more than the perpetrator's self-perception).
  - A transition OR a large delta (>= STORY_WORTHY_DELTA) triggers a story.
  - No I/O. No randomness. Pure functions only.
"""
import uuid
from dataclasses import dataclass, field
from typing import NamedTuple

from wuxia.domain.agents.models import Agent, Relationship, RelationshipType
from wuxia.domain.agents.relationship_rules import (
    STORY_WORTHY_DELTA,
    describe_transition,
    derive_type,
    is_story_worthy_delta,
    score_for_type,
)
from wuxia.domain.events.models import Event, EventParticipantRole, EventType


# ---------------------------------------------------------------------------
# Delta specification per event + role combination
# ---------------------------------------------------------------------------

class _Delta(NamedTuple):
    """
    How a single event changes a relationship from one participant's view.
    source_delta : score change on source_agent's relationship with target
    target_delta : score change on target_agent's relationship with source
    """
    source_delta: int
    target_delta: int


# Lookup key: (EventType, role of source_agent in this event)
_EVENT_DELTAS: dict[tuple[EventType, EventParticipantRole], _Delta] = {
    # ── Alliance ─────────────────────────────────────────────────────────
    (EventType.ALLIANCE, EventParticipantRole.INITIATOR): _Delta(+15, +10),
    (EventType.ALLIANCE, EventParticipantRole.WITNESS):   _Delta(+5,  +5),

    # ── Conflict ─────────────────────────────────────────────────────────
    # Initiator: gains confidence, loses respect from target
    # Target: resents the attack more than the initiator resents the fight
    (EventType.CONFLICT, EventParticipantRole.INITIATOR): _Delta(-10, -15),
    (EventType.CONFLICT, EventParticipantRole.TARGET):    _Delta(-15, -10),
    (EventType.CONFLICT, EventParticipantRole.WITNESS):   _Delta(-3,  -3),

    # ── Betrayal ─────────────────────────────────────────────────────────
    # The worst single event for relationships
    (EventType.BETRAYAL, EventParticipantRole.INITIATOR): _Delta(-5,  -30),
    (EventType.BETRAYAL, EventParticipantRole.TARGET):    _Delta(-30, -5),
    (EventType.BETRAYAL, EventParticipantRole.WITNESS):   _Delta(-10, -10),

    # ── Breakthrough ─────────────────────────────────────────────────────
    # Witnessing someone advance earns them respect
    (EventType.BREAKTHROUGH, EventParticipantRole.INITIATOR): _Delta(+8,  +3),
    (EventType.BREAKTHROUGH, EventParticipantRole.WITNESS):   _Delta(+5,  +2),

    # ── Discovery ────────────────────────────────────────────────────────
    # Shared discovery creates shared wonder
    (EventType.DISCOVERY, EventParticipantRole.INITIATOR): _Delta(+8,  +8),
    (EventType.DISCOVERY, EventParticipantRole.WITNESS):   _Delta(+5,  +5),

    # ── Ritual ───────────────────────────────────────────────────────────
    # Shared ceremony deepens bonds moderately
    (EventType.RITUAL, EventParticipantRole.INITIATOR): _Delta(+6, +6),
    (EventType.RITUAL, EventParticipantRole.WITNESS):   _Delta(+4, +4),

    # ── Training ─────────────────────────────────────────────────────────
    # Disciple gains more from the bond than the mentor
    (EventType.TRAINING, EventParticipantRole.INITIATOR): _Delta(+5,  +8),
    (EventType.TRAINING, EventParticipantRole.TARGET):    _Delta(+8,  +5),
    (EventType.TRAINING, EventParticipantRole.WITNESS):   _Delta(+2,  +2),

    # ── Death ────────────────────────────────────────────────────────────
    # Shared grief or shared guilt — all present are marked
    (EventType.DEATH, EventParticipantRole.WITNESS):   _Delta(-4, -4),
    (EventType.DEATH, EventParticipantRole.INITIATOR): _Delta(-8, -12),
    (EventType.DEATH, EventParticipantRole.TARGET):    _Delta(0,  0),   # dead agent
}


# ---------------------------------------------------------------------------
# Output value object
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RelationshipTransition:
    """
    Describes a meaningful relationship change produced by an event.
    Passed to the storyteller to generate narrative.
    """
    event_id:        uuid.UUID
    source_agent_id: uuid.UUID
    target_agent_id: uuid.UUID
    old_type:        RelationshipType
    new_type:        RelationshipType
    score_before:    int
    score_after:     int
    delta:           int
    description:     str               # e.g. "began a friendship"
    requires_story:  bool              # True when type changed OR delta large


# ---------------------------------------------------------------------------
# Relationship factory
# ---------------------------------------------------------------------------

def initialise_relationship(
    source_agent: Agent,
    target_agent_id: uuid.UUID,
    relationship_type: RelationshipType = RelationshipType.NEUTRAL,
    now_utc: object = None,
) -> Relationship:
    """
    Create a new Relationship and register it on the source agent.
    For MENTOR/DISCIPLE the starting score is set to its canonical value.
    """
    from datetime import UTC, datetime
    now = now_utc or datetime.now(UTC)

    rel = Relationship(
        id=uuid.uuid4(),
        target_agent_id=target_agent_id,
        relationship_type=relationship_type,
        score=score_for_type(relationship_type),
        previous_type=None,
        last_event_id=None,
        updated_at=now,
    )
    source_agent.set_relationship(rel)
    return rel


# ---------------------------------------------------------------------------
# Core processing
# ---------------------------------------------------------------------------

def process_event(
    event: Event,
    participant_agents: list[Agent],
) -> list[RelationshipTransition]:
    """
    Apply relationship score changes for every participant pair in an event.

    For each participant pair (source, target):
      1. Look up the delta for (event_type, source's role).
      2. Apply source_delta to source's view of target.
      3. Apply target_delta to target's view of source.
      4. If the type transitioned OR the delta was story-worthy, record a
         RelationshipTransition.

    Returns a list of RelationshipTransitions that should trigger stories.
    Does NOT persist anything — that is the application layer's job.
    """
    agent_by_id: dict[uuid.UUID, Agent] = {a.id: a for a in participant_agents}
    transitions: list[RelationshipTransition] = []

    for participant in event.participants:
        source_agent = agent_by_id.get(participant.agent_id)
        if source_agent is None:
            continue

        delta_spec = _EVENT_DELTAS.get((event.event_type, participant.role))
        if delta_spec is None:
            continue

        # Apply to every other participant the source can have a relationship with
        for other_participant in event.participants:
            if other_participant.agent_id == participant.agent_id:
                continue

            target_id = other_participant.agent_id

            # Ensure the relationship exists
            rel = source_agent.relationship_with(target_id)
            if rel is None:
                rel = initialise_relationship(source_agent, target_id)

            score_before = rel.score
            old_type     = rel.relationship_type

            # Apply the source_delta (how the source's view of the target changes)
            transitioned = rel.apply_delta(delta_spec.source_delta, event.id)

            delta    = rel.score - score_before
            requires = transitioned or is_story_worthy_delta(delta)

            if requires:
                transitions.append(RelationshipTransition(
                    event_id        = event.id,
                    source_agent_id = source_agent.id,
                    target_agent_id = target_id,
                    old_type        = old_type,
                    new_type        = rel.relationship_type,
                    score_before    = score_before,
                    score_after     = rel.score,
                    delta           = delta,
                    description     = describe_transition(old_type, rel.relationship_type)
                                      if transitioned
                                      else f"score shifted {delta:+d} points",
                    requires_story  = True,
                ))

    return transitions


# ---------------------------------------------------------------------------
# Explicit role assignment
# ---------------------------------------------------------------------------

def assign_mentor(
    mentor_agent: Agent,
    disciple_agent: Agent,
    event_id: uuid.UUID | None = None,
) -> tuple[Relationship, Relationship]:
    """
    Establish a MENTOR ↔ DISCIPLE bond.
    Both agents must already have a non-negative relationship.
    Returns (mentor's rel, disciple's rel).
    """
    from datetime import UTC, datetime
    from wuxia.core.exceptions import DomainError

    mentor_rel = mentor_agent.relationship_with(disciple_agent.id)
    if mentor_rel is None:
        mentor_rel = initialise_relationship(mentor_agent, disciple_agent.id)
    if mentor_rel.score < 0:
        raise DomainError(
            f"Agent '{mentor_agent.name}' cannot mentor '{disciple_agent.name}': "
            f"relationship score {mentor_rel.score} is negative."
        )

    now = datetime.now(UTC)
    mentor_rel.relationship_type = RelationshipType.MENTOR
    mentor_rel.last_event_id     = event_id
    mentor_rel.updated_at        = now

    disciple_rel = disciple_agent.relationship_with(mentor_agent.id)
    if disciple_rel is None:
        disciple_rel = initialise_relationship(disciple_agent, mentor_agent.id)
    disciple_rel.relationship_type = RelationshipType.DISCIPLE
    disciple_rel.last_event_id     = event_id
    disciple_rel.updated_at        = now

    return mentor_rel, disciple_rel
