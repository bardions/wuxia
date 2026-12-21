"""
Narrative bounded context — Events.

Aggregate root : Event
Value objects  : EventParticipant

Ownership rule : Only Event adds/removes its own participants.
                 Story is a separate immutable record attached by reference.
                 Cross-context: Event references Agent and Sect by UUID only.
"""

import uuid
from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum
from typing import Any

from wuxia.core.exceptions import DomainError

# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------


class EventType(StrEnum):
    CONFLICT = "conflict"
    ALLIANCE = "alliance"
    BREAKTHROUGH = "breakthrough"
    BETRAYAL = "betrayal"
    DISCOVERY = "discovery"
    EXPLORATION = "exploration"
    SITE_CREATION = "site_creation"
    SITE_EVOLUTION = "site_evolution"
    RECORD_REVIEW_REQUESTED = "record_review_requested"
    RECORD_REVIEW_COMPLETED = "record_review_completed"
    RECORD_REVIEW_BLOCKED = "record_review_blocked"
    RECORD_REVIEW_ABANDONED = "record_review_abandoned"
    RITUAL = "ritual"
    TRAINING = "training"
    DEATH = "death"
    DIPLOMACY = "diplomacy"
    TRADE = "trade"
    ESPIONAGE = "espionage"
    COMPETITION = "competition"
    EXPEDITION = "expedition"


RECORD_REVIEW_EVENT_TYPES = frozenset(
    {
        EventType.RECORD_REVIEW_REQUESTED,
        EventType.RECORD_REVIEW_COMPLETED,
        EventType.RECORD_REVIEW_BLOCKED,
        EventType.RECORD_REVIEW_ABANDONED,
    }
)


class EventParticipantRole(StrEnum):
    INITIATOR = "initiator"
    TARGET = "target"
    WITNESS = "witness"
    TRAVERSER = "traverser"


# ---------------------------------------------------------------------------
# Value object
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class EventParticipant:
    """Who was involved and in what capacity. Immutable once recorded."""

    event_id: uuid.UUID
    agent_id: uuid.UUID
    role: EventParticipantRole


# ---------------------------------------------------------------------------
# Aggregate root
# ---------------------------------------------------------------------------


@dataclass
class Event:
    """
    Aggregate root for the Narrative bounded context.

    An Event is the source of truth for what happened.
    It owns its participant list and carries the reference to its Story
    once narrative generation completes.
    """

    id: uuid.UUID
    sect_id: uuid.UUID
    event_type: EventType
    severity: float  # 0.0 trivial → 1.0 world-altering
    context: dict[str, Any]  # structured facts passed to storyteller
    occurred_at: datetime
    participants: list[EventParticipant] = field(default_factory=list)
    story_id: uuid.UUID | None = None
    simulation_date: date | None = None
    stream_version: int | None = None

    # --- Participants ----------------------------------------------------

    def add_participant(self, agent_id: uuid.UUID, role: EventParticipantRole) -> EventParticipant:
        """Add an agent to this event. Idempotent by agent_id."""
        existing = next((p for p in self.participants if p.agent_id == agent_id), None)
        if existing is not None:
            return existing
        participant = EventParticipant(event_id=self.id, agent_id=agent_id, role=role)
        self.participants.append(participant)
        return participant

    def initiator_id(self) -> uuid.UUID | None:
        """Return the agent_id of the initiator, if any."""
        p = next(
            (p for p in self.participants if p.role == EventParticipantRole.INITIATOR),
            None,
        )
        return p.agent_id if p else None

    # --- Story attachment ------------------------------------------------

    def attach_story(self, story_id: uuid.UUID) -> None:
        """Record that a story has been generated for this event."""
        if self.story_id is not None:
            raise DomainError(f"Event {self.id} already has story {self.story_id}.")
        self.story_id = story_id

    @property
    def needs_story(self) -> bool:
        return self.story_id is None
