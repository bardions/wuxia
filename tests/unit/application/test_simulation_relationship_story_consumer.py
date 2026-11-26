from __future__ import annotations

import uuid
from datetime import UTC, date, datetime, timedelta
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
        self.added: list[object] = []

    async def execute(self, _query):
        return _Result(self._outbox_rows)

    async def get(self, _model, _id, *args, **kwargs):
        if _id == self._event.id:
            return self._event
        return None

    async def scalar(self, _query):
        return self._event.simulation_date

    def add(self, obj):
        self.added.append(obj)

    async def flush(self):
        return None


class _FakeStory:
    def __init__(self, **kwargs):
        self.id = uuid.uuid4()
        self.__dict__.update(kwargs)


class _FakeChain:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


@pytest.mark.asyncio
async def test_relationship_outbox_consumer_materializes_story_beat(monkeypatch) -> None:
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
            "interaction_kind": "shared_training",
            "opportunities": [
                {"story_hook": "bond shifted from neutral to friend"},
                {"story_hook": "oath-worthy trust now invites joint destiny arcs"},
            ],
        },
    )
    event = SimpleNamespace(
        id=event_id,
        sect_id=sect_id,
        occurred_at=now,
        simulation_date=date(2026, 11, 5),
        severity=0.5,
        story_id=None,
    )

    session = _SessionStub(outbox_rows=[outbox_row], event=event)
    worker = DailySimulationWorker(session)  # type: ignore[arg-type]

    monkeypatch.setattr(simulation_module, "StoryORM", _FakeStory)
    monkeypatch.setattr(simulation_module, "StoryEventChainORM", _FakeChain)

    processed = await worker.process_pending_relationship_story_opportunities(
        limit=10,
        sect_id=sect_id,
        start_dt=now - timedelta(hours=1),
        end_dt=now + timedelta(hours=1),
    )

    assert processed == 1, outbox_row.last_error
    assert outbox_row.status == "published"
    assert event.story_id is not None
    assert any(isinstance(item, _FakeStory) for item in session.added)
