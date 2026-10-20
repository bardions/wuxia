"""
World event hierarchy.

All world actions are expressed as immutable events and appended to the store.
Gameplay decisions remain deterministic and rule-based; events only record facts.
"""
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum


class EventKind(StrEnum):
    DAILY_AGENT_ACTION = "daily.agent.action"
    TRAINING = "training"
    EXPLORATION = "exploration"
    CONFLICT = "conflict"
    PROMOTION = "promotion"
    BREAKTHROUGH = "breakthrough"
    INVESTIGATION = "investigation"
    WORLD_DISASTER_OCCURRED = "world.disaster.occurred"
    ARCHIVE_DESTROYED = "world.disaster.archive_destroyed"


@dataclass(frozen=True)
class EventMetadata:
    """Envelope metadata for every world event."""
    event_id: uuid.UUID
    stream_id: uuid.UUID      # aggregate/stream identity (usually sect_id)
    actor_id: uuid.UUID
    sect_id: uuid.UUID
    occurred_at: datetime
    correlation_id: uuid.UUID | None = None
    causation_id: uuid.UUID | None = None
    version: int = 1


@dataclass(frozen=True, kw_only=True)
class WorldEvent:
    """Base event type for all world actions."""
    kind: EventKind
    meta: EventMetadata
    payload: dict = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class TrainingEvent(WorldEvent):
    kind: EventKind = EventKind.TRAINING


@dataclass(frozen=True, kw_only=True)
class DailyAgentActionEvent(WorldEvent):
    kind: EventKind = EventKind.DAILY_AGENT_ACTION


@dataclass(frozen=True, kw_only=True)
class ExplorationEvent(WorldEvent):
    kind: EventKind = EventKind.EXPLORATION


@dataclass(frozen=True, kw_only=True)
class ConflictEvent(WorldEvent):
    kind: EventKind = EventKind.CONFLICT


@dataclass(frozen=True, kw_only=True)
class PromotionEvent(WorldEvent):
    kind: EventKind = EventKind.PROMOTION


@dataclass(frozen=True, kw_only=True)
class BreakthroughEvent(WorldEvent):
    kind: EventKind = EventKind.BREAKTHROUGH


@dataclass(frozen=True, kw_only=True)
class InvestigationEvent(WorldEvent):
    kind: EventKind = EventKind.INVESTIGATION


@dataclass(frozen=True, kw_only=True)
class WorldDisasterOccurredEvent(WorldEvent):
    kind: EventKind = EventKind.WORLD_DISASTER_OCCURRED


@dataclass(frozen=True, kw_only=True)
class ArchiveDestroyedEvent(WorldEvent):
    kind: EventKind = EventKind.ARCHIVE_DESTROYED
