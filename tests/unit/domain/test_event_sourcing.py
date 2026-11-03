"""Unit tests for the event sourcing engine."""

import uuid
from datetime import UTC, datetime

import pytest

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
from wuxia.domain.event_sourcing.examples import run_example
from wuxia.domain.event_sourcing.handlers import CountingProjectionHandler, ProjectionState
from wuxia.domain.event_sourcing.publisher import InProcessEventBus
from wuxia.domain.event_sourcing.store import (
    IdempotencyConflictError,
    InMemoryEventStore,
    OptimisticConcurrencyError,
)


def _meta(stream_id: uuid.UUID, actor_id: uuid.UUID, sect_id: uuid.UUID) -> EventMetadata:
    return EventMetadata(
        event_id=uuid.uuid4(),
        stream_id=stream_id,
        actor_id=actor_id,
        sect_id=sect_id,
        occurred_at=datetime.now(UTC),
    )


def _events(stream_id: uuid.UUID, actor_id: uuid.UUID, sect_id: uuid.UUID):
    return [
        TrainingEvent(meta=_meta(stream_id, actor_id, sect_id), payload={"xp": 10}),
        ExplorationEvent(meta=_meta(stream_id, actor_id, sect_id), payload={"zone": "north"}),
        ConflictEvent(meta=_meta(stream_id, actor_id, sect_id), payload={"result": "win"}),
        PromotionEvent(meta=_meta(stream_id, actor_id, sect_id), payload={"to": "elder"}),
        BreakthroughEvent(meta=_meta(stream_id, actor_id, sect_id), payload={"to": "foundation"}),
        InvestigationEvent(meta=_meta(stream_id, actor_id, sect_id), payload={"case": "theft"}),
    ]


class TestEventHierarchy:
    def test_kinds_are_correct(self):
        stream = uuid.uuid4()
        actor = uuid.uuid4()
        sect = uuid.uuid4()
        events = _events(stream, actor, sect)

        assert events[0].kind == EventKind.TRAINING
        assert events[1].kind == EventKind.EXPLORATION
        assert events[2].kind == EventKind.CONFLICT
        assert events[3].kind == EventKind.PROMOTION
        assert events[4].kind == EventKind.BREAKTHROUGH
        assert events[5].kind == EventKind.INVESTIGATION

    def test_metadata_is_present(self):
        stream = uuid.uuid4()
        actor = uuid.uuid4()
        sect = uuid.uuid4()
        event = TrainingEvent(meta=_meta(stream, actor, sect), payload={"xp": 5})
        assert event.meta.stream_id == stream
        assert event.meta.actor_id == actor
        assert event.meta.sect_id == sect
        assert isinstance(event.meta.event_id, uuid.UUID)


class TestEventStorage:
    @pytest.mark.asyncio
    async def test_append_and_read_stream(self):
        store = InMemoryEventStore()
        stream = uuid.uuid4()
        actor = uuid.uuid4()
        sect = uuid.uuid4()

        events = _events(stream, actor, sect)
        await store.append_many(events)

        read_back = await store.read_stream(str(stream))
        assert len(read_back) == 6
        assert read_back[0].kind == EventKind.TRAINING
        assert read_back[-1].kind == EventKind.INVESTIGATION

    @pytest.mark.asyncio
    async def test_read_since_global_position(self):
        store = InMemoryEventStore()
        stream = uuid.uuid4()
        actor = uuid.uuid4()
        sect = uuid.uuid4()

        events = _events(stream, actor, sect)
        await store.append_many(events)

        tail = await store.read_since_global_position(3)
        assert len(tail) == 3
        assert tail[0].kind == EventKind.PROMOTION

    @pytest.mark.asyncio
    async def test_optimistic_concurrency_enforced(self):
        store = InMemoryEventStore()
        stream = uuid.uuid4()
        actor = uuid.uuid4()
        sect = uuid.uuid4()

        first = TrainingEvent(meta=_meta(stream, actor, sect), payload={"xp": 10})
        await store.append(first, expected_version=0)

        with pytest.raises(OptimisticConcurrencyError):
            second = ExplorationEvent(meta=_meta(stream, actor, sect), payload={"zone": "east"})
            await store.append(second, expected_version=0)

    @pytest.mark.asyncio
    async def test_idempotent_duplicate_append(self):
        store = InMemoryEventStore()
        stream = uuid.uuid4()
        actor = uuid.uuid4()
        sect = uuid.uuid4()

        event = TrainingEvent(meta=_meta(stream, actor, sect), payload={"xp": 10})
        await store.append(event, expected_version=0)
        await store.append(event, expected_version=1)

        read_back = await store.read_stream(str(stream))
        assert len(read_back) == 1

    @pytest.mark.asyncio
    async def test_idempotency_conflict_raises(self):
        store = InMemoryEventStore()
        stream = uuid.uuid4()
        actor = uuid.uuid4()
        sect = uuid.uuid4()

        meta = _meta(stream, actor, sect)
        event_a = TrainingEvent(meta=meta, payload={"xp": 10})
        event_b = TrainingEvent(meta=meta, payload={"xp": 20})

        await store.append(event_a)
        with pytest.raises(IdempotencyConflictError):
            await store.append(event_b)


class TestPublishingAndHandlers:
    @pytest.mark.asyncio
    async def test_publish_updates_projection(self):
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

        stream = uuid.uuid4()
        actor = uuid.uuid4()
        sect = uuid.uuid4()
        events = _events(stream, actor, sect)

        results = await engine.append_many_and_publish(events)

        assert len(results) == 6
        assert state.training_count == 1
        assert state.exploration_count == 1
        assert state.conflict_count == 1
        assert state.promotion_count == 1
        assert state.breakthrough_count == 1
        assert state.investigation_count == 1
        assert state.by_actor[str(actor)] == 6

    @pytest.mark.asyncio
    async def test_replay_stream_replays_all_events(self):
        store = InMemoryEventStore()
        bus = InProcessEventBus()
        engine = EventSourcingEngine(store, bus)

        stream = uuid.uuid4()
        actor = uuid.uuid4()
        sect = uuid.uuid4()
        events = _events(stream, actor, sect)
        await store.append_many(events)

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

        replayed = await engine.replay_stream(str(stream))
        assert replayed == 6
        assert state.training_count == 1
        assert state.investigation_count == 1

    @pytest.mark.asyncio
    async def test_replay_from_global_position_replays_only_tail_events(self):
        store = InMemoryEventStore()
        bus = InProcessEventBus()
        engine = EventSourcingEngine(store, bus)

        stream = uuid.uuid4()
        actor = uuid.uuid4()
        sect = uuid.uuid4()
        events = _events(stream, actor, sect)
        await store.append_many(events)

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

        replayed = await engine.replay_from_global_position(after_position=3)

        assert replayed == 3
        assert state.training_count == 0
        assert state.exploration_count == 0
        assert state.conflict_count == 0
        assert state.promotion_count == 1
        assert state.breakthrough_count == 1
        assert state.investigation_count == 1

    @pytest.mark.asyncio
    async def test_event_metadata_keeps_causation_chain_and_replay_is_idempotent(self):
        store = InMemoryEventStore()
        stream = uuid.uuid4()
        actor = uuid.uuid4()
        sect = uuid.uuid4()
        root_event_id = uuid.uuid4()
        causation_id = uuid.uuid4()

        event = ConflictEvent(
            meta=EventMetadata(
                event_id=uuid.uuid4(),
                stream_id=stream,
                actor_id=actor,
                sect_id=sect,
                occurred_at=datetime.now(UTC),
                correlation_id=root_event_id,
                causation_id=causation_id,
                version=1,
            ),
            payload={"result": "challenge", "chain_step": "resentment"},
        )

        await store.append(event)
        await store.append(event)

        replayed = await store.read_stream(str(stream))
        assert len(replayed) == 1
        assert replayed[0].meta.correlation_id == root_event_id
        assert replayed[0].meta.causation_id == causation_id
        assert replayed[0].payload["chain_step"] == "resentment"


class TestExamples:
    @pytest.mark.asyncio
    async def test_run_example_pipeline(self):
        state = await run_example()
        assert state.training_count == 1
        assert state.exploration_count == 1
        assert state.conflict_count == 1
        assert state.promotion_count == 1
        assert state.breakthrough_count == 1
        assert state.investigation_count == 1
