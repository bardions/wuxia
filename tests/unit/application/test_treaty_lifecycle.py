from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace

import pytest

from wuxia.application.treaty_lifecycle import _to_treaty_spec, fulfill_due_treaties
from wuxia.domain.diplomacy.treaties import TreatyKind, TreatyStatus
from wuxia.domain.event_sourcing.events import TreatyFulfilledEvent
from wuxia.domain.sect.models import SectMasteryKind
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM, WorldEventORM
from wuxia.infrastructure.event_sourcing.postgres_event_store import PostgresEventStore


class _Result:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self):
        return self

    def all(self):
        return self._rows


class _Session:
    def __init__(self, treaties):
        self.treaties = treaties
        self.added = []
        self.flush_count = 0

    async def execute(self, _query):
        return _Result([row for row in self.treaties if row.status == TreatyStatus.ACTIVE.value])

    async def get(self, model, event_id):
        for row in self.added:
            if isinstance(row, model) and getattr(row, "id", None) == event_id:
                return row
        return None

    async def scalar(self, query):
        entity = query.column_descriptions[0]["entity"]
        if entity is DailySimulationRunORM:
            return date(2026, 10, 15)
        if entity is SectORM:
            sect_id = query._where_criteria[0].right.value
            return uuid.uuid5(sect_id, "owner")
        if entity in {WorldEventORM, EventOutboxORM}:
            return None
        return None

    def add(self, row):
        self.added.append(row)

    async def flush(self):
        self.flush_count += 1

    @asynccontextmanager
    async def begin_nested(self):
        yield


def _treaty(*, expires_at: datetime):
    return SimpleNamespace(
        id=uuid.UUID(int=1),
        kind=TreatyKind.RESEARCH_UNION.value,
        initiator_sect_id=uuid.UUID(int=2),
        target_sect_id=uuid.UUID(int=3),
        status=TreatyStatus.ACTIVE.value,
        proposed_at=expires_at - timedelta(days=30),
        signed_at=expires_at - timedelta(days=30),
        expires_at=expires_at,
        duration_days=30,
        shared_mastery=None,
        trade_yield_bonus=0.0,
        breach_penalty_score=50,
        breached_by_sect_id=None,
        breached_at=None,
        fulfilled_at=None,
        notes="active treaty",
    )


def test_treaty_shared_mastery_is_validated() -> None:
    treaty = _treaty(expires_at=datetime(2026, 10, 15, tzinfo=UTC))
    treaty.shared_mastery = SectMasteryKind.SWORD.value
    assert _to_treaty_spec(treaty).shared_mastery is SectMasteryKind.SWORD
    treaty.shared_mastery = "unknown"
    with pytest.raises(ValueError):
        _to_treaty_spec(treaty)


@pytest.mark.asyncio
async def test_due_treaty_fulfillment_emits_one_stable_event_per_signatory():
    now = datetime(2026, 10, 15, tzinfo=UTC)
    treaty = _treaty(expires_at=now - timedelta(seconds=1))
    session = _Session([treaty])

    assert await fulfill_due_treaties(session, now=now) == 1
    assert treaty.status == TreatyStatus.FULFILLED.value
    events = [row for row in session.added if isinstance(row, EventORM)]
    world_events = [row for row in session.added if isinstance(row, WorldEventORM)]
    outbox_rows = [row for row in session.added if isinstance(row, EventOutboxORM)]
    assert len(events) == len(world_events) == len(outbox_rows) == 2
    assert {row.sect_id for row in events} == {treaty.initiator_sect_id, treaty.target_sect_id}
    assert all(row.context["transition"] == "treaty_fulfilled" for row in events)
    assert {row.simulation_date for row in events} == {date(2026, 10, 15)}
    assert all(row.context["treaty_id"] == str(treaty.id) for row in events)
    assert all(row.context["counterpart_sect_id"] != str(row.sect_id) for row in events)
    assert {row.idempotency_key for row in outbox_rows} == {
        f"treaty-fulfilled:{treaty.id}:{row.sect_id}" for row in events
    }
    assert {row.payload["sect_id"] for row in outbox_rows} == {
        str(treaty.initiator_sect_id),
        str(treaty.target_sect_id),
    }
    assert all(row.payload["event_id"] == str(row.event_id) for row in outbox_rows)
    assert len({row.id for row in events}) == 2
    assert {row.stream_id for row in world_events} == {
        treaty.initiator_sect_id,
        treaty.target_sect_id,
    }
    assert {row.stream_version for row in world_events} == {1}
    assert all(row.kind == "diplomacy.treaty_fulfilled" for row in world_events)
    assert {
        (row.sect_id, row.actor_id) for row in world_events
    } == {
        (treaty.initiator_sect_id, uuid.uuid5(treaty.initiator_sect_id, "owner")),
        (treaty.target_sect_id, uuid.uuid5(treaty.target_sect_id, "owner")),
    }
    assert {row.stream_id for row in events} == {row.stream_id for row in world_events}
    assert {row.stream_version for row in events} == {row.stream_version for row in world_events}
    assert all(row.metadata_json["stream_version"] == 1 for row in outbox_rows)
    assert {row.metadata_json["stream_id"] for row in outbox_rows} == {
        str(treaty.initiator_sect_id),
        str(treaty.target_sect_id),
    }
    event_store = PostgresEventStore(lambda: session)
    assert all(isinstance(event_store._to_event(row), TreatyFulfilledEvent) for row in world_events)

    assert await fulfill_due_treaties(session, now=now) == 0
    assert len(session.added) == 6


@pytest.mark.asyncio
async def test_unexpired_treaty_emits_no_completion_event():
    now = datetime(2026, 10, 15, tzinfo=UTC)
    treaty = _treaty(expires_at=now + timedelta(days=1))
    session = _Session([treaty])

    assert await fulfill_due_treaties(session, now=now) == 0
    assert treaty.status == TreatyStatus.ACTIVE.value
    assert session.added == []
