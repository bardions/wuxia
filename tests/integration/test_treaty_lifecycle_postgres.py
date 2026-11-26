"""PostgreSQL replay and atomicity tests for clean treaty fulfillment."""

from __future__ import annotations

import os
import uuid
from datetime import UTC, date, datetime, timedelta

import pytest
import pytest_asyncio
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import wuxia.infrastructure.database.orm  # noqa: F401
from wuxia.application.treaty_lifecycle import fulfill_due_treaties
from wuxia.domain.diplomacy.treaties import TreatyKind, TreatyStatus
from wuxia.domain.sect.models import SectTier
from wuxia.infrastructure.database.base import Base
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.realm_history import TreatyORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM, WorldEventORM

POSTGRES_INTEGRATION_URL = os.getenv("POSTGRES_INTEGRATION_URL")
pytestmark = pytest.mark.skipif(
    not POSTGRES_INTEGRATION_URL,
    reason="POSTGRES_INTEGRATION_URL is not configured for integration tests.",
)


@pytest_asyncio.fixture
async def session():
    assert POSTGRES_INTEGRATION_URL is not None
    engine = create_async_engine(POSTGRES_INTEGRATION_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    maker = async_sessionmaker(engine, expire_on_commit=False)
    async with maker() as db:
        yield db
        await db.rollback()
    await engine.dispose()


async def _sect(session: AsyncSession, label: str) -> SectORM:
    now = datetime.now(UTC)
    suffix = uuid.uuid4().hex[:10]
    player = PlayerORM(
        id=uuid.uuid4(),
        username=f"{label}-{suffix}",
        email=f"{label}-{suffix}@example.com",
        created_at=now,
        last_active_at=now,
    )
    session.add(player)
    await session.flush()
    sect = SectORM(
        id=uuid.uuid4(),
        player_id=player.id,
        name=f"{label} sect {suffix}",
        tier=SectTier.MORTAL,
        qi_last_updated=now,
        created_at=now,
    )
    session.add(sect)
    await session.flush()
    return sect


async def _committed_run(session: AsyncSession, sect_id: uuid.UUID, simulation_date: date) -> None:
    committed_at = datetime.combine(simulation_date, datetime.min.time(), tzinfo=UTC)
    run_id = uuid.uuid4()
    session.add(
        DailySimulationRunORM(
            id=run_id,
            sect_id=sect_id,
            simulation_date=simulation_date,
            run_key=f"{sect_id}:{simulation_date.isoformat()}:{run_id}",
            status="completed",
            deterministic_seed=1,
            committed_at=committed_at,
            created_at=committed_at,
            updated_at=committed_at,
        )
    )
    await session.flush()


@pytest.mark.asyncio
async def test_treaty_fulfillment_events_and_outbox_are_atomic_and_replay_safe(
    session: AsyncSession,
):
    initiator = await _sect(session, "initiator")
    target = await _sect(session, "target")
    now = datetime.now(UTC)
    treaty = TreatyORM(
        id=uuid.uuid4(),
        kind=TreatyKind.RESEARCH_UNION.value,
        idempotency_key=uuid.uuid4().hex,
        initiator_sect_id=initiator.id,
        target_sect_id=target.id,
        status=TreatyStatus.ACTIVE.value,
        proposed_at=now - timedelta(days=31),
        signed_at=now - timedelta(days=31),
        expires_at=now - timedelta(days=1),
        duration_days=30,
        shared_mastery=None,
        trade_yield_bonus=0.0,
        breach_penalty_score=50,
        breached_by_sect_id=None,
        breached_at=None,
        fulfilled_at=None,
        notes="",
        created_at=now - timedelta(days=31),
    )
    session.add(treaty)
    simulation_date = now.date()
    await _committed_run(session, initiator.id, simulation_date)
    await _committed_run(session, target.id, simulation_date)
    await session.commit()
    treaty_id = treaty.id

    completed = await fulfill_due_treaties(session, now=now)
    assert completed == 1
    await session.flush()
    assert treaty.status == TreatyStatus.FULFILLED.value
    events = (
        (
            await session.execute(
                select(EventORM).where(
                    EventORM.context["system"].as_string() == "diplomacy",
                    EventORM.context["transition"].as_string() == "treaty_fulfilled",
                    EventORM.context["treaty_id"].as_string() == str(treaty_id),
                )
            )
        )
        .scalars()
        .all()
    )
    assert len(events) == 2
    assert {event.sect_id for event in events} == {initiator.id, target.id}
    assert all(event.context["counterpart_sect_id"] for event in events)
    outbox = (
        (
            await session.execute(
                select(EventOutboxORM).where(
                    EventOutboxORM.idempotency_key.like(f"treaty-fulfilled:{treaty_id}:%")
                )
            )
        )
        .scalars()
        .all()
    )
    assert len(outbox) == 2

    await session.rollback()
    async with async_sessionmaker(session.bind, expire_on_commit=False)() as replay_session:
        reloaded_treaty = await replay_session.get(TreatyORM, treaty_id)
        assert reloaded_treaty.status == TreatyStatus.ACTIVE.value
        replay_count = await fulfill_due_treaties(replay_session, now=now)
        assert replay_count == 1
        await replay_session.commit()
        assert await fulfill_due_treaties(replay_session, now=now) == 0
        assert (
            await replay_session.scalar(
                select(func.count())
                .select_from(EventORM)
                .where(
                    EventORM.context["transition"].as_string() == "treaty_fulfilled",
                    EventORM.context["treaty_id"].as_string() == str(treaty_id),
                )
            )
            == 2
        )
        event_ids = select(EventORM.id).where(
            EventORM.context["treaty_id"].as_string() == str(treaty_id)
        )
        await replay_session.execute(
            delete(EventOutboxORM).where(EventOutboxORM.event_id.in_(event_ids))
        )
        await replay_session.execute(
            delete(WorldEventORM).where(WorldEventORM.event_id.in_(event_ids))
        )
        await replay_session.execute(delete(EventORM).where(EventORM.id.in_(event_ids)))
        await replay_session.execute(delete(TreatyORM).where(TreatyORM.id == treaty_id))
        await replay_session.commit()
