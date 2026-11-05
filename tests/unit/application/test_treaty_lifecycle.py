from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace

import pytest

from wuxia.application.treaty_lifecycle import fulfill_due_treaties
from wuxia.domain.diplomacy.treaties import TreatyKind, TreatyStatus
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM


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

    async def scalar(self, query):
        return date(2026, 10, 15)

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


@pytest.mark.asyncio
async def test_due_treaty_fulfillment_emits_one_stable_event_per_signatory():
    now = datetime(2026, 10, 15, tzinfo=UTC)
    treaty = _treaty(expires_at=now - timedelta(seconds=1))
    session = _Session([treaty])

    assert await fulfill_due_treaties(session, now=now) == 1
    assert treaty.status == TreatyStatus.FULFILLED.value
    events = [row for row in session.added if isinstance(row, EventORM)]
    outbox_rows = [row for row in session.added if isinstance(row, EventOutboxORM)]
    assert len(events) == len(outbox_rows) == 2
    assert {row.sect_id for row in events} == {treaty.initiator_sect_id, treaty.target_sect_id}
    assert all(row.context["transition"] == "treaty_fulfilled" for row in events)
    assert {row.simulation_date for row in events} == {date(2026, 10, 15)}
    assert all(row.context["treaty_id"] == str(treaty.id) for row in events)
    assert all(row.context["counterpart_sect_id"] != str(row.sect_id) for row in events)
    assert {row.idempotency_key for row in outbox_rows} == {
        f"treaty-fulfilled:{treaty.id}:{treaty.initiator_sect_id}",
        f"treaty-fulfilled:{treaty.id}:{treaty.target_sect_id}",
    }
    assert len({row.id for row in events}) == 2

    assert await fulfill_due_treaties(session, now=now) == 0
    assert len(session.added) == 4


@pytest.mark.asyncio
async def test_unexpired_treaty_emits_no_completion_event():
    now = datetime(2026, 10, 15, tzinfo=UTC)
    treaty = _treaty(expires_at=now + timedelta(days=1))
    session = _Session([treaty])

    assert await fulfill_due_treaties(session, now=now) == 0
    assert treaty.status == TreatyStatus.ACTIVE.value
    assert session.added == []
