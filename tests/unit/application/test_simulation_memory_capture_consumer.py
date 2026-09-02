from __future__ import annotations

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

import wuxia.application.simulation_service as simulation_module
from wuxia.application.simulation_service import DailySimulationWorker


class _Result:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self):
        return self

    def all(self):
        return self._rows


class _SessionStub:
    def __init__(self, *, outbox_rows, event):
        self._outbox_rows = outbox_rows
        self._event = event
        self._stored_by_id: dict[uuid.UUID, object] = {}
        self.added: list[object] = []

    async def execute(self, _query):
        return _Result(self._outbox_rows)

    async def get(self, _model, obj_id):
        if obj_id == self._event.id:
            return self._event
        return self._stored_by_id.get(obj_id)

    async def scalar(self, _query):
        return None

    def add(self, obj):
        self.added.append(obj)
        row_id = getattr(obj, "id", None)
        if isinstance(row_id, uuid.UUID):
            self._stored_by_id[row_id] = obj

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


@pytest.mark.asyncio
async def test_relationship_consumer_captures_promotion_memories(monkeypatch) -> None:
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
            "interaction_kind": "public_praise",
            "opportunities": [
                {
                    "source_agent_id": str(uuid.uuid4()),
                    "target_agent_id": str(uuid.uuid4()),
                    "delta": 9,
                    "story_hook": "status shift through public recognition",
                },
                {
                    "source_agent_id": str(uuid.uuid4()),
                    "target_agent_id": str(uuid.uuid4()),
                    "delta": -10,
                    "story_hook": "face lost before peers",
                },
            ],
        },
    )
    event = SimpleNamespace(
        id=event_id,
        sect_id=sect_id,
        occurred_at=now,
        story_id=None,
    )

    session = _SessionStub(outbox_rows=[outbox_row], event=event)
    worker = DailySimulationWorker(session)  # type: ignore[arg-type]

    monkeypatch.setattr(simulation_module, "StoryORM", _FakeStory)
    monkeypatch.setattr(simulation_module, "MemoryORM", _FakeMemory)
    monkeypatch.setattr(simulation_module, "StoryEventChainORM", _FakeChain)

    processed = await worker.process_pending_relationship_story_opportunities(limit=10)

    assert processed == 1
    memory_rows = [item for item in session.added if isinstance(item, _FakeMemory)]
    assert len(memory_rows) == 2
    assert any("Promotion memory" in row.summary for row in memory_rows)
    assert all(row.source_event_id == event_id for row in memory_rows)
    assert all(row.timestamp == now for row in memory_rows)


@pytest.mark.asyncio
async def test_relationship_consumer_maps_secret_betrayal_to_betrayal_memory(monkeypatch) -> None:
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
            "interaction_kind": "secret_betrayal",
            "opportunities": [
                {
                    "source_agent_id": str(uuid.uuid4()),
                    "target_agent_id": str(uuid.uuid4()),
                    "delta": -28,
                    "story_hook": "hidden knife and delayed fallout",
                }
            ],
        },
    )
    event = SimpleNamespace(
        id=event_id,
        sect_id=sect_id,
        occurred_at=now,
        story_id=None,
    )

    session = _SessionStub(outbox_rows=[outbox_row], event=event)
    worker = DailySimulationWorker(session)  # type: ignore[arg-type]

    monkeypatch.setattr(simulation_module, "StoryORM", _FakeStory)
    monkeypatch.setattr(simulation_module, "MemoryORM", _FakeMemory)
    monkeypatch.setattr(simulation_module, "StoryEventChainORM", _FakeChain)

    processed = await worker.process_pending_relationship_story_opportunities(limit=10)

    assert processed == 1
    memory_rows = [item for item in session.added if isinstance(item, _FakeMemory)]
    assert len(memory_rows) == 1
    assert memory_rows[0].summary.startswith("Betrayal memory")
    assert memory_rows[0].emotional_weight < 0


@pytest.mark.asyncio
async def test_relationship_consumer_maps_humiliation_to_defeat_memory(monkeypatch) -> None:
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
                    "delta": -10,
                    "story_hook": "face lost before peers",
                }
            ],
        },
    )
    event = SimpleNamespace(
        id=event_id,
        sect_id=sect_id,
        occurred_at=now,
        story_id=None,
    )

    session = _SessionStub(outbox_rows=[outbox_row], event=event)
    worker = DailySimulationWorker(session)  # type: ignore[arg-type]

    monkeypatch.setattr(simulation_module, "StoryORM", _FakeStory)
    monkeypatch.setattr(simulation_module, "MemoryORM", _FakeMemory)
    monkeypatch.setattr(simulation_module, "StoryEventChainORM", _FakeChain)

    processed = await worker.process_pending_relationship_story_opportunities(limit=10)

    assert processed == 1
    memory_rows = [item for item in session.added if isinstance(item, _FakeMemory)]
    assert len(memory_rows) == 1
    assert memory_rows[0].summary.startswith("Defeat memory")
    assert memory_rows[0].emotional_weight < 0
