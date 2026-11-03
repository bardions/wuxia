"""Event sourcing package for Chronicles of the Unknown."""

from wuxia.domain.event_sourcing.engine import EventSourcingEngine
from wuxia.domain.event_sourcing.events import (
    BreakthroughEvent,
    ConflictEvent,
    EventKind,
    EventMetadata,
    ExplorationEvent,
    InvestigationEvent,
    PromotionEvent,
    TrainingEvent,
    WorldEvent,
)
from wuxia.domain.event_sourcing.handlers import (
    HandlerResult,
    IEventHandler,
    ProjectionState,
)
from wuxia.domain.event_sourcing.publisher import IEventPublisher, InProcessEventBus
from wuxia.domain.event_sourcing.store import IEventStore, InMemoryEventStore

__all__ = [
    "EventSourcingEngine",
    "EventKind",
    "EventMetadata",
    "WorldEvent",
    "TrainingEvent",
    "ExplorationEvent",
    "ConflictEvent",
    "PromotionEvent",
    "BreakthroughEvent",
    "InvestigationEvent",
    "IEventHandler",
    "HandlerResult",
    "ProjectionState",
    "IEventPublisher",
    "InProcessEventBus",
    "IEventStore",
    "InMemoryEventStore",
]
