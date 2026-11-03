"""Runnable examples for event sourcing in Chronicles of the Unknown."""

import uuid
from datetime import UTC, datetime

from wuxia.domain.event_sourcing.engine import EventSourcingEngine, register_handlers
from wuxia.domain.event_sourcing.events import (
    BreakthroughEvent,
    ConflictEvent,
    EventKind,
    EventMetadata,
    ExplorationEvent,
    InvestigationEvent,
    PromotionEvent,
    TrainingEvent,
)
from wuxia.domain.event_sourcing.handlers import CountingProjectionHandler, ProjectionState
from wuxia.domain.event_sourcing.publisher import InProcessEventBus
from wuxia.domain.event_sourcing.store import InMemoryEventStore


def _meta(stream_id: uuid.UUID, actor_id: uuid.UUID, sect_id: uuid.UUID) -> EventMetadata:
    return EventMetadata(
        event_id=uuid.uuid4(),
        stream_id=stream_id,
        actor_id=actor_id,
        sect_id=sect_id,
        occurred_at=datetime.now(UTC),
    )


async def run_example() -> ProjectionState:
    """
    Example pipeline:
      - append six world actions as events
      - publish to projection handlers
      - return projection state
    """
    sect_id = uuid.uuid4()
    stream_id = sect_id
    actor_id = uuid.uuid4()

    store = InMemoryEventStore()
    bus = InProcessEventBus()
    engine = EventSourcingEngine(store, bus)

    state = ProjectionState()
    handlers = [
        CountingProjectionHandler(EventKind.TRAINING, state),
        CountingProjectionHandler(EventKind.EXPLORATION, state),
        CountingProjectionHandler(EventKind.CONFLICT, state),
        CountingProjectionHandler(EventKind.PROMOTION, state),
        CountingProjectionHandler(EventKind.BREAKTHROUGH, state),
        CountingProjectionHandler(EventKind.INVESTIGATION, state),
    ]
    register_handlers(bus, handlers)

    events = [
        TrainingEvent(
            meta=_meta(stream_id, actor_id, sect_id), payload={"skill": "sword", "xp": 25}
        ),
        ExplorationEvent(
            meta=_meta(stream_id, actor_id, sect_id),
            payload={"zone": "jade-forest", "findings": ["herbs"]},
        ),
        ConflictEvent(
            meta=_meta(stream_id, actor_id, sect_id),
            payload={"target_agent_id": str(uuid.uuid4()), "outcome": "stalemate"},
        ),
        PromotionEvent(
            meta=_meta(stream_id, actor_id, sect_id),
            payload={"from": "outer-disciple", "to": "inner-disciple"},
        ),
        BreakthroughEvent(
            meta=_meta(stream_id, actor_id, sect_id),
            payload={"from": "foundation", "to": "core_formation"},
        ),
        InvestigationEvent(
            meta=_meta(stream_id, actor_id, sect_id),
            payload={"case": "missing-qi-scroll", "evidence": 3},
        ),
    ]

    await engine.append_many_and_publish(events)
    return state
