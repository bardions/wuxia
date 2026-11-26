"""Integration tests for PostgresEventStore and EventOutbox.

Set POSTGRES_INTEGRATION_URL to run these tests.
Example:
postgresql+asyncpg://user:pass@localhost/db_name
"""

from __future__ import annotations

import os
import uuid
from datetime import UTC, date, datetime, timedelta

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import wuxia.main as main_module
from wuxia.domain.event_sourcing.events import EventMetadata, ExplorationEvent, TrainingEvent
from wuxia.domain.event_sourcing.store import OptimisticConcurrencyError
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM
from wuxia.infrastructure.event_sourcing.outbox import EventOutbox
from wuxia.infrastructure.event_sourcing.postgres_event_store import PostgresEventStore

POSTGRES_INTEGRATION_URL = os.getenv("POSTGRES_INTEGRATION_URL")

pytestmark = pytest.mark.skipif(
    not POSTGRES_INTEGRATION_URL,
    reason="POSTGRES_INTEGRATION_URL is not configured for integration tests.",
)


@pytest_asyncio.fixture(scope="function")
async def integration_engine():
    assert POSTGRES_INTEGRATION_URL is not None
    engine = create_async_engine(POSTGRES_INTEGRATION_URL, echo=False)
    try:
        yield engine
    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def session_factory(integration_engine):
    factory = async_sessionmaker(
        bind=integration_engine, class_=AsyncSession, expire_on_commit=False
    )
    return factory


def _meta(
    stream_id: uuid.UUID,
    actor_id: uuid.UUID,
    sect_id: uuid.UUID,
    *,
    event_id: uuid.UUID | None = None,
) -> EventMetadata:
    return EventMetadata(
        event_id=event_id or uuid.uuid4(),
        stream_id=stream_id,
        actor_id=actor_id,
        sect_id=sect_id,
        occurred_at=datetime.now(tz=UTC),
        simulation_date=date.today(),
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

    pending = await outbox.fetch_pending(limit=100)
    row = next(
        (candidate for candidate in pending if candidate.event_id == event.meta.event_id), None
    )
    assert row is not None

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


@pytest.mark.asyncio
async def test_outbox_lease_claim_and_stale_reclaim(session_factory) -> None:
    outbox = EventOutbox(session_factory)

    stream = uuid.uuid4()
    actor = uuid.uuid4()
    sect = uuid.uuid4()
    event = TrainingEvent(meta=_meta(stream, actor, sect), payload={"xp": 3})

    await outbox.enqueue(event)

    claimed = await outbox.fetch_claimable(
        lease_owner="worker-a",
        lease_seconds=120,
        limit=10,
    )
    row = next(
        (candidate for candidate in claimed if candidate.event_id == event.meta.event_id), None
    )
    assert row is not None
    assert row.status == "processing"
    assert row.leased_by == "worker-a"
    assert row.lease_expires_at is not None
    assert row.processing_started_at is not None

    duplicate_claim = await outbox.fetch_claimable(
        lease_owner="worker-b",
        lease_seconds=120,
        limit=10,
    )
    assert all(candidate.event_id != event.meta.event_id for candidate in duplicate_claim)

    async with session_factory() as session:
        persisted = await session.scalar(select(EventOutboxORM).where(EventOutboxORM.id == row.id))
        assert persisted is not None
        persisted.lease_expires_at = datetime.now(tz=UTC) - timedelta(seconds=5)
        await session.commit()

    reclaimed = await outbox.requeue_stale_processing(older_than_seconds=300)
    assert reclaimed >= 1

    async with session_factory() as session:
        reclaimed_row = await session.scalar(
            select(EventOutboxORM).where(EventOutboxORM.id == row.id)
        )
        assert reclaimed_row is not None
        assert reclaimed_row.status == "failed"
        assert reclaimed_row.leased_by is None
        assert reclaimed_row.lease_expires_at is None
        assert reclaimed_row.processing_started_at is None
        assert reclaimed_row.next_retry_at is not None

    reclaimed_claim = await outbox.fetch_claimable(
        lease_owner="worker-c",
        lease_seconds=120,
        limit=200,
    )
    reclaimed_event = next(
        (candidate for candidate in reclaimed_claim if candidate.event_id == event.meta.event_id),
        None,
    )
    assert reclaimed_event is not None
    assert reclaimed_event.leased_by == "worker-c"


@pytest.mark.asyncio
async def test_readyz_reports_outbox_dead_letter_reason_with_postgres(
    session_factory, monkeypatch
) -> None:
    now = datetime.now(tz=UTC)
    stale_created_at = now - timedelta(minutes=8)

    seeded_row = EventOutboxORM(
        event_id=uuid.uuid4(),
        kind="integration.readiness.dead_letter",
        idempotency_key=f"integration-readyz-{uuid.uuid4()}",
        payload={"integration": True},
        metadata_json={"source": "integration-test"},
        status="dead_letter",
        retry_count=10,
        max_retries=10,
        next_retry_at=None,
        created_at=stale_created_at,
        dead_lettered_at=now,
        last_error="synthetic poison event",
    )

    async with session_factory() as session:
        session.add(seeded_row)
        await session.commit()

    monkeypatch.setattr(main_module, "AsyncSessionLocal", session_factory)

    async with AsyncClient(
        transport=ASGITransport(app=main_module.app), base_url="http://test"
    ) as client:
        response = await client.get("/readyz")

    assert response.status_code == 503
    payload = response.json()
    assert payload["status"] == "not_ready"
    assert payload["checks"]["outbox"]["ok"] is False
    assert (
        payload["checks"]["outbox"]["detail"]
        == "dead_letter_count_exceeded: observed=1 threshold=0"
    )

    async with session_factory() as session:
        persisted = await session.scalar(
            select(EventOutboxORM).where(EventOutboxORM.id == seeded_row.id)
        )
        if persisted is not None:
            await session.delete(persisted)
            await session.commit()
