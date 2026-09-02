"""Integration tests for PostgresEventStore and EventOutbox.

Set POSTGRES_INTEGRATION_URL to run these tests.
Example:
postgresql+asyncpg://user:pass@localhost/db_name
"""

from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from wuxia.domain.event_sourcing.events import EventMetadata, ExplorationEvent, TrainingEvent
from wuxia.domain.event_sourcing.store import OptimisticConcurrencyError
from wuxia.infrastructure.database.base import Base
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM
from wuxia.infrastructure.event_sourcing.outbox import EventOutbox
from wuxia.infrastructure.event_sourcing.postgres_event_store import PostgresEventStore


POSTGRES_INTEGRATION_URL = os.getenv("POSTGRES_INTEGRATION_URL")

pytestmark = pytest.mark.skipif(
    not POSTGRES_INTEGRATION_URL,
    reason="POSTGRES_INTEGRATION_URL is not configured for integration tests.",
)


@pytest_asyncio.fixture(scope="module")
async def integration_engine():
    assert POSTGRES_INTEGRATION_URL is not None
    engine = create_async_engine(POSTGRES_INTEGRATION_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def session_factory(integration_engine):
    factory = async_sessionmaker(bind=integration_engine, class_=AsyncSession, expire_on_commit=False)
    return factory


def _meta(stream_id: uuid.UUID, actor_id: uuid.UUID, sect_id: uuid.UUID, *, event_id: uuid.UUID | None = None) -> EventMetadata:
    return EventMetadata(
        event_id=event_id or uuid.uuid4(),
        stream_id=stream_id,
        actor_id=actor_id,
        sect_id=sect_id,
        occurred_at=datetime.now(tz=timezone.utc),
    )


@pytest.mark.asyncio
async def test_postgres_event_store_versioning_and_idempotency(session_factory) -> None:
    outbox = EventOutbox(session_factory)
    store = PostgresEventStore(session_factory, outbox=outbox)

    stream = uuid.uuid4()
    actor = uuid.uuid4()
    sect = uuid.uuid4()

    event1 = TrainingEvent(meta=_meta(stream, actor, sect), payload={"xp": 10})
    await store.append(event1, expected_version=0)

    # Idempotent duplicate append should be ignored safely.
    await store.append(event1, expected_version=1)

    read_back = await store.read_stream(str(stream))
    assert len(read_back) == 1
    assert read_back[0].payload["xp"] == 10

    event2 = ExplorationEvent(meta=_meta(stream, actor, sect), payload={"zone": "west"})
    with pytest.raises(OptimisticConcurrencyError):
        await store.append(event2, expected_version=0)

    await store.append(event2, expected_version=1)
    read_back = await store.read_stream(str(stream))
    assert len(read_back) == 2


@pytest.mark.asyncio
async def test_outbox_dead_letter_and_requeue(session_factory) -> None:
    outbox = EventOutbox(session_factory)

    stream = uuid.uuid4()
    actor = uuid.uuid4()
    sect = uuid.uuid4()
    event = TrainingEvent(meta=_meta(stream, actor, sect), payload={"xp": 1})

    await outbox.enqueue(event)
    # Duplicate with same idempotency key should be ignored.
    await outbox.enqueue(event)

    pending = await outbox.fetch_pending(limit=10)
    assert len(pending) == 1
    row = pending[0]

    for _ in range(0, 10):
        await outbox.mark_failed(row.id, "transient failure")

    async with session_factory() as session:
        stored = await session.scalar(select(EventOutboxORM).where(EventOutboxORM.id == row.id))
        assert stored is not None
        assert stored.status == "dead_letter"

    requeued = await outbox.requeue_dead_letter(outbox_id=row.id)
    assert requeued

    async with session_factory() as session:
        stored = await session.scalar(select(EventOutboxORM).where(EventOutboxORM.id == row.id))
        assert stored is not None
        assert stored.status == "pending"
