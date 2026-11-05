from __future__ import annotations

import uuid
from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace

import pytest

import wuxia.application.simulation_service as simulation_module
from wuxia.application.simulation_service import DailySimulationWorker
from wuxia.domain.events.models import EventType


class _Result:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self):
        return self

    def all(self):
        return self._rows


class _SessionStub:
    def __init__(self, *, outbox_rows=None, event=None, chain_rows=None, simulation_date=None):
        self._outbox_rows = outbox_rows or []
        self._event = event
        if self._event is not None and not hasattr(self._event, "simulation_date"):
            self._event.simulation_date = date(2026, 11, 5)
        self._chain_rows = chain_rows or []
        self._simulation_date = simulation_date
        self.added: list[object] = []
        self._by_id: dict[uuid.UUID, object] = {}

    async def execute(self, query):
        if self._chain_rows:
            return _Result(self._chain_rows)
        return _Result(self._outbox_rows)

    async def get(self, _model, obj_id, **kwargs):
        del kwargs
        if self._event is not None and obj_id == self._event.id:
            return self._event
        return self._by_id.get(obj_id)

    async def scalar(self, _query):
        return self._simulation_date

    async def scalars(self, _query):
        return _Result([])

    def add(self, obj):
        self.added.append(obj)
        obj_id = getattr(obj, "id", None)
        if isinstance(obj_id, uuid.UUID):
            self._by_id[obj_id] = obj

    async def flush(self):
        return None


class _FakeStory:
    def __init__(self, **kwargs):
        self.id = uuid.uuid4()
        self.__dict__.update(kwargs)


class _FakeMemory:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


class _FakeChain:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


class _FakeEvent:
    def __init__(self, **kwargs):
        self.id = uuid.uuid4()
        self.__dict__.update(kwargs)


class _FakeParticipant:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


@pytest.mark.asyncio
async def test_relationship_consumer_generates_story_chain_steps(monkeypatch) -> None:
    now = datetime.now(tz=UTC)
    event_id = uuid.uuid4()
    sect_id = uuid.uuid4()

    outbox_row = SimpleNamespace(
        id=uuid.uuid4(),
        kind="story.opportunity.relationship",
        status="pending",
        retry_count=0,
        max_retries=10,
        next_retry_at=None,
        last_error=None,
        dead_lettered_at=None,
        published_at=None,
        created_at=now,
        payload={
            "event_id": str(event_id),
            "sect_id": str(sect_id),
            "interaction_kind": "humiliation",
            "opportunities": [
                {
                    "source_agent_id": str(uuid.uuid4()),
                    "target_agent_id": str(uuid.uuid4()),
                    "delta": -12,
                    "story_hook": "face lost before peers",
                }
            ],
        },
    )
    event = SimpleNamespace(
        id=event_id,
        sect_id=sect_id,
        occurred_at=now,
        severity=0.5,
        story_id=None,
    )

    session = _SessionStub(outbox_rows=[outbox_row], event=event)
    worker = DailySimulationWorker(session)  # type: ignore[arg-type]

    monkeypatch.setattr(simulation_module, "StoryORM", _FakeStory)
    monkeypatch.setattr(simulation_module, "MemoryORM", _FakeMemory)
    monkeypatch.setattr(simulation_module, "StoryEventChainORM", _FakeChain)
    projection_calls = []

    class _ProjectionSpy:
        def __init__(self, _session):
            pass

        async def open_relationship_tensions(self, **kwargs):
            projection_calls.append(kwargs)

    monkeypatch.setattr(simulation_module, "StoryIssueProjectionService", _ProjectionSpy)

    processed = await worker.process_pending_relationship_story_opportunities(limit=10)

    assert processed == 1, outbox_row.last_error
    chain_rows = [x for x in session.added if isinstance(x, _FakeChain)]
    assert len(chain_rows) == 3
    assert {row.step_kind for row in chain_rows} == {"resentment", "challenge", "sabotage"}
    assert len(projection_calls) == 1
    assert projection_calls[0]["root_event_id"] == event_id
    assert projection_calls[0]["event_severity"] == 0.5


@pytest.mark.asyncio
async def test_due_story_chain_steps_materialize_events(monkeypatch) -> None:
    now = datetime.now(tz=UTC)
    sect_id = uuid.uuid4()
    initiator = uuid.uuid4()
    target = uuid.uuid4()
    root_event_id = uuid.uuid4()

    chain_rows = [
        SimpleNamespace(
            id=uuid.uuid4(),
            chain_id=uuid.uuid4(),
            root_event_id=root_event_id,
            sect_id=sect_id,
            initiator_agent_id=initiator,
            target_agent_id=target,
            step_kind="resentment",
            event_type=EventType.DISCOVERY,
            scheduled_for=now,
            status="pending",
            produced_event_id=None,
            payload={
                "summary": "Resentment builds",
                "severity": 0.35,
                "interaction_kind": "humiliation",
                "days_after": 1,
            },
            retry_count=0,
            max_retries=5,
            created_at=now,
            processed_at=None,
            last_error=None,
        )
    ]

    session = _SessionStub(
        chain_rows=chain_rows,
        simulation_date=date(2026, 11, 5),
    )
    worker = DailySimulationWorker(session)  # type: ignore[arg-type]

    monkeypatch.setattr(simulation_module, "EventORM", _FakeEvent)
    monkeypatch.setattr(simulation_module, "EventParticipantORM", _FakeParticipant)

    class _ProjectionStub:
        def __init__(self, _session):
            pass

        async def apply_chain_event(self, **_kwargs):
            return None

    monkeypatch.setattr(simulation_module, "StoryIssueProjectionService", _ProjectionStub)

    processed = await worker.process_due_story_chain_events(
        limit=10,
        sect_id=sect_id,
        start_dt=now - timedelta(minutes=1),
        end_dt=now + timedelta(minutes=1),
    )

    assert processed == 1
    assert chain_rows[0].status == "published"
    assert chain_rows[0].produced_event_id is not None
    events = [x for x in session.added if isinstance(x, _FakeEvent)]
    participants = [x for x in session.added if isinstance(x, _FakeParticipant)]
    assert len(events) == 1
    assert events[0].simulation_date == date(2026, 11, 5)
    assert len(participants) == 2


@pytest.mark.asyncio
async def test_due_story_chain_steps_mark_dead_letter_after_retry_budget(monkeypatch) -> None:
    now = datetime.now(tz=UTC)
    sect_id = uuid.uuid4()
    initiator = uuid.uuid4()
    target = uuid.uuid4()
    root_event_id = uuid.uuid4()

    chain_rows = [
        SimpleNamespace(
            id=uuid.uuid4(),
            chain_id=uuid.uuid4(),
            root_event_id=root_event_id,
            sect_id=sect_id,
            initiator_agent_id=initiator,
            target_agent_id=target,
            step_kind="challenge",
            event_type=EventType.CONFLICT,
            scheduled_for=now,
            status="pending",
            produced_event_id=None,
            payload={
                "summary": "Challenge erupts",
                "severity": 0.75,
                "interaction_kind": "humiliation",
                "days_after": 5,
            },
            retry_count=4,
            max_retries=5,
            created_at=now,
            processed_at=None,
            last_error=None,
        )
    ]

    session = _SessionStub(chain_rows=chain_rows, simulation_date=date(2026, 11, 5))
    worker = DailySimulationWorker(session)  # type: ignore[arg-type]

    class _BrokenEvent:
        def __init__(self, **kwargs):
            raise RuntimeError("event materialization failed")

    monkeypatch.setattr(simulation_module, "EventORM", _BrokenEvent)
    monkeypatch.setattr(simulation_module, "EventParticipantORM", _FakeParticipant)

    processed = await worker.process_due_story_chain_events(
        limit=10,
        sect_id=sect_id,
        start_dt=now - timedelta(minutes=1),
        end_dt=now + timedelta(minutes=1),
    )

    assert processed == 0
    assert chain_rows[0].status == "dead_letter"
    assert chain_rows[0].retry_count == 5
    assert chain_rows[0].last_error is not None


@pytest.mark.asyncio
async def test_due_story_chain_steps_accept_aware_bounds_for_naive_db_values(monkeypatch) -> None:
    now = datetime.now(tz=UTC)
    sect_id = uuid.uuid4()
    initiator = uuid.uuid4()
    target = uuid.uuid4()
    root_event_id = uuid.uuid4()

    chain_rows = [
        SimpleNamespace(
            id=uuid.uuid4(),
            chain_id=uuid.uuid4(),
            root_event_id=root_event_id,
            sect_id=sect_id,
            initiator_agent_id=initiator,
            target_agent_id=target,
            step_kind="resentment",
            event_type=EventType.DISCOVERY,
            scheduled_for=_naive_utc(now),
            status="pending",
            produced_event_id=None,
            payload={
                "summary": "Resentment builds",
                "severity": 0.35,
                "interaction_kind": "humiliation",
                "days_after": 1,
            },
            retry_count=0,
            max_retries=5,
            created_at=_naive_utc(now),
            processed_at=None,
            last_error=None,
        )
    ]

    session = _SessionStub(chain_rows=chain_rows, simulation_date=date(2026, 11, 5))
    worker = DailySimulationWorker(session)  # type: ignore[arg-type]

    monkeypatch.setattr(simulation_module, "EventORM", _FakeEvent)
    monkeypatch.setattr(simulation_module, "EventParticipantORM", _FakeParticipant)

    class _ProjectionStub:
        def __init__(self, _session):
            pass

        async def apply_chain_event(self, **_kwargs):
            return None

    monkeypatch.setattr(simulation_module, "StoryIssueProjectionService", _ProjectionStub)

    processed = await worker.process_due_story_chain_events(
        limit=10,
        sect_id=sect_id,
        start_dt=now - timedelta(minutes=1),
        end_dt=now + timedelta(minutes=1),
    )

    assert processed == 1
    assert chain_rows[0].status == "published"
    assert chain_rows[0].produced_event_id is not None


def _naive_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value
    return value.astimezone(UTC).replace(tzinfo=None)
