"""Offline sect-day production through the real worker and PostgreSQL."""

from __future__ import annotations

import os
import uuid
from datetime import UTC, date, datetime, timedelta

import pytest
import pytest_asyncio
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from wuxia.application.auth_service import AuthService
from wuxia.application.chronicle_service import ChronicleService
from wuxia.application.daily_simulation_producer import DailySimulationProducer
from wuxia.application.memory_service import MemoryMaterializationService
from wuxia.application.simulation_service import DailySimulationScheduler, DailySimulationWorker
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.chronicles import DailyChronicleORM
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.memories import MemoryORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.relationship_changes import RelationshipChangeORM
from wuxia.infrastructure.database.orm.relationships import RelationshipORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM, WorldEventORM

DATABASE_URL = os.getenv("POSTGRES_INTEGRATION_URL")
pytestmark = pytest.mark.skipif(not DATABASE_URL, reason="POSTGRES_INTEGRATION_URL not configured")


@pytest_asyncio.fixture
async def proof_session():
    engine = create_async_engine(DATABASE_URL)
    async with engine.connect() as connection:
        transaction = await connection.begin()
        factory = async_sessionmaker(
            bind=connection,
            class_=AsyncSession,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )
        async with factory() as session:
            yield session
        await transaction.rollback()
    await engine.dispose()


async def seed_fresh_sect(session):
    created_at = datetime(2026, 10, 19, tzinfo=UTC)
    player_id, sect_id = uuid.uuid4(), uuid.uuid4()
    session.add(
        PlayerORM(
            id=player_id,
            username=f"daily-{player_id}",
            email=f"{player_id}@example.test",
            created_at=created_at,
            last_active_at=created_at,
        )
    )
    await session.flush()
    session.add(
        SectORM(
            id=sect_id,
            player_id=player_id,
            name=f"Daily Proof {sect_id}",
            tier="mortal",
            qi_current=0,
            qi_lifetime_total=0,
            qi_last_updated=created_at,
            momentum_current=0,
            momentum_cap=100,
            created_at=created_at,
            specialization="balanced",
            specialization_tier="founder",
            evolution_mastery_states={},
            evolution_identity_summary={},
        )
    )
    await session.flush()
    await AuthService(session)._provision_founder_roster(sect_id=sect_id, created_at=created_at)
    await session.commit()
    return sect_id


@pytest.mark.asyncio
async def test_fresh_sect_days_one_to_three_have_canonical_daily_life(proof_session, monkeypatch):
    session = proof_session
    sect_id = await seed_fresh_sect(session)
    inputs = []
    original = ChronicleService.generate_with_context

    async def record_facts(service, **kwargs):
        inputs.append(kwargs)
        kwargs["allow_llm"] = False
        return await original(service, **kwargs)

    monkeypatch.setattr(ChronicleService, "generate_with_context", record_facts)
    for day_index in range(3):
        simulation_date = date(2026, 10, 19) + timedelta(days=day_index)
        queued = await DailySimulationScheduler(session).enqueue(
            sect_id=sect_id,
            simulation_date=simulation_date,
        )
        run = await DailySimulationWorker(session).get_run(run_id=queued.run_id)
        run.status = "running"
        chronicle = await DailySimulationWorker(session).commit_and_finalize(run=run)
        assert run.status == "completed"
        assert chronicle.narrative.strip()
        events = list(
            (
                await session.scalars(
                    select(EventORM).where(
                        EventORM.sect_id == sect_id,
                        EventORM.occurred_at
                        >= datetime.combine(simulation_date, datetime.min.time()),
                        EventORM.occurred_at
                        < datetime.combine(
                            simulation_date + timedelta(days=1), datetime.min.time()
                        ),
                    )
                )
            ).all()
        )
        actions = [event for event in events if event.context.get("agent_action_id")]
        assert len(actions) == 5
        if day_index:
            assert any(event.context["memory_event_ids"] for event in actions)
        event_ids = {event.id for event in events}
        world_events = list(
            (
                await session.scalars(
                    select(WorldEventORM).where(
                        WorldEventORM.event_id.in_(event_ids),
                    )
                )
            ).all()
        )
        assert {event.event_id for event in world_events} == {event.id for event in actions}
        changes = list(
            (
                await session.scalars(
                    select(RelationshipChangeORM).where(
                        RelationshipChangeORM.relationship_event_id.in_(event_ids),
                    )
                )
            ).all()
        )
        assert len(changes) >= 2
        memories = list(
            (
                await session.scalars(
                    select(MemoryORM).where(
                        MemoryORM.source_event_id.in_(event_ids),
                    )
                )
            ).all()
        )
        assert len(memories) >= 2
        assert {memory.source_event_id for memory in memories} <= event_ids
        assert {event.id for event in inputs[-1]["events"]} == event_ids
        assert {memory.event_id for memory in inputs[-1]["memories"]} & event_ids
        assert inputs[-1]["relationships"]
        agents = list(
            (await session.scalars(select(AgentORM).where(AgentORM.sect_id == sect_id))).all()
        )
        assert all(agent.goals for agent in agents)
        before = await snapshot(session, sect_id)
        replay = await DailySimulationProducer(session).produce(
            sect_id=sect_id,
            simulation_date=simulation_date,
        )
        assert replay.events == 0
        again = await DailySimulationWorker(session).complete_run_outputs(run_id=run.id)
        assert again.id == chronicle.id
        assert await snapshot(session, sect_id) == before


@pytest.mark.asyncio
async def test_same_state_and_seed_produce_identical_facts(proof_session):
    session = proof_session
    sect_id = await seed_fresh_sect(session)
    executions = []
    for _attempt in range(2):
        savepoint = await session.begin_nested()
        result = await DailySimulationProducer(session).produce(
            sect_id=sect_id,
            simulation_date=date(2026, 10, 19),
            deterministic_seed=481,
        )
        assert result.events == 5
        executions.append(await canonical_facts(session, sect_id))
        await savepoint.rollback()
    assert executions[0] == executions[1]


@pytest.mark.asyncio
async def test_partial_producer_failure_rolls_back_all_gameplay(proof_session, monkeypatch):
    session = proof_session
    sect_id = await seed_fresh_sect(session)
    queued = await DailySimulationScheduler(session).enqueue(
        sect_id=sect_id, simulation_date=date(2026, 10, 19)
    )
    worker = DailySimulationWorker(session)
    run = await worker.get_run(run_id=queued.run_id)
    run.status = "running"
    await session.commit()
    before = await canonical_facts(session, sect_id)
    original = MemoryMaterializationService.upsert_hooks
    calls = 0

    async def fail_after_write(service, hooks):
        nonlocal calls
        rows = await original(service, hooks)
        calls += 1
        if calls == 2:
            raise RuntimeError("injected partial producer failure")
        return rows

    monkeypatch.setattr(MemoryMaterializationService, "upsert_hooks", fail_after_write)
    with pytest.raises(RuntimeError, match="injected partial"):
        await worker.commit_and_finalize(run=run)
    assert await canonical_facts(session, sect_id) == before
    await session.commit()
    assert await canonical_facts(session, sect_id) == before


@pytest.mark.asyncio
async def test_chronicle_failure_keeps_gameplay_and_retry_does_not_repeat_it(
    proof_session, monkeypatch
):
    session = proof_session
    sect_id = await seed_fresh_sect(session)
    queued = await DailySimulationScheduler(session).enqueue(
        sect_id=sect_id, simulation_date=date(2026, 10, 19)
    )
    worker = DailySimulationWorker(session)
    run = await worker.get_run(run_id=queued.run_id)
    run.status = "running"

    async def fail_narration(service, **kwargs):
        raise RuntimeError("injected Chronicle failure")

    monkeypatch.setattr(ChronicleService, "generate_with_context", fail_narration)
    with pytest.raises(RuntimeError, match="injected Chronicle"):
        await worker.commit_and_finalize(run=run)
    assert run.status == "chronicle_pending"
    before = await canonical_facts(session, sect_id)
    assert len([event for event in before[0] if event["context"].get("agent_action_id")]) == 5
    monkeypatch.undo()
    original = ChronicleService.generate_with_context

    async def offline_narration(service, **kwargs):
        kwargs["allow_llm"] = False
        return await original(service, **kwargs)

    monkeypatch.setattr(ChronicleService, "generate_with_context", offline_narration)
    await worker.commit_and_finalize(run=run)
    assert run.status == "completed"
    assert await canonical_facts(session, sect_id) == before


async def canonical_facts(session, sect_id):
    facts = []
    for model, predicate, excluded in (
        (EventORM, EventORM.sect_id == sect_id, {"story_id"}),
        (WorldEventORM, WorldEventORM.sect_id == sect_id, {"global_position"}),
        (RelationshipORM, RelationshipORM.sect_id == sect_id, set()),
        (RelationshipChangeORM, RelationshipChangeORM.sect_id == sect_id, set()),
        (
            MemoryORM,
            MemoryORM.agent_id.in_(select(AgentORM.id).where(AgentORM.sect_id == sect_id)),
            set(),
        ),
        (AgentORM, AgentORM.sect_id == sect_id, set()),
    ):
        rows = (await session.scalars(select(model).where(predicate))).all()
        facts.append(
            sorted(
                [
                    {
                        column.key: getattr(row, column.key)
                        for column in model.__table__.columns
                        if column.key not in excluded and column.key != "metadata"
                    }
                    for row in rows
                ],
                key=lambda item: str(item.get("id", item.get("event_id"))),
            )
        )
    return facts


@pytest.mark.asyncio
async def test_new_backdated_production_is_rejected_but_existing_days_replay(proof_session):
    session = proof_session
    sect_id = await seed_fresh_sect(session)
    producer = DailySimulationProducer(session)
    await producer.produce(sect_id=sect_id, simulation_date=date(2026, 10, 20))
    before = await canonical_facts(session, sect_id)
    with pytest.raises(ValueError, match="chronological"):
        await producer.produce(sect_id=sect_id, simulation_date=date(2026, 10, 19))
    assert await canonical_facts(session, sect_id) == before
    assert (await producer.produce(sect_id=sect_id, simulation_date=date(2026, 10, 20))).events == 0


@pytest.mark.asyncio
async def test_later_production_waits_for_earlier_uncommitted_run(proof_session):
    session = proof_session
    sect_id = await seed_fresh_sect(session)
    await DailySimulationScheduler(session).enqueue(
        sect_id=sect_id, simulation_date=date(2026, 10, 19)
    )
    with pytest.raises(ValueError, match="chronological"):
        await DailySimulationProducer(session).produce(
            sect_id=sect_id, simulation_date=date(2026, 10, 20)
        )
    assert not (await canonical_facts(session, sect_id))[0]


@pytest.mark.asyncio
async def test_delayed_chronicle_preserves_day_one_relationship_facts(proof_session, monkeypatch):
    session = proof_session
    sect_id = await seed_fresh_sect(session)
    worker = DailySimulationWorker(session)
    queued = await DailySimulationScheduler(session).enqueue(
        sect_id=sect_id, simulation_date=date(2026, 10, 19)
    )
    run = await worker.get_run(run_id=queued.run_id)
    run.status = "running"
    producer = DailySimulationProducer(session)
    await producer.produce(sect_id=sect_id, simulation_date=date(2026, 10, 19))
    await worker.commit_deterministic_result(run=run)
    await session.commit()
    expected = await worker._relationship_signals_as_of(
        sect_id=sect_id,
        end_dt=datetime(2026, 10, 20, tzinfo=UTC),
    )
    await producer.produce(sect_id=sect_id, simulation_date=date(2026, 10, 20))
    original = ChronicleService.generate_with_context

    async def check_day_one_facts(service, **kwargs):
        assert kwargs["relationships"] == expected
        kwargs["allow_llm"] = False
        return await original(service, **kwargs)

    monkeypatch.setattr(ChronicleService, "generate_with_context", check_day_one_facts)
    await worker.complete_run_outputs(run_id=run.id)


@pytest.mark.asyncio
async def test_scoped_completion_does_not_lease_other_sects_and_recovers_expired_jobs(
    proof_session,
):
    session = proof_session
    other_sect_id = await seed_fresh_sect(session)
    sect_id = await seed_fresh_sect(session)
    producer = DailySimulationProducer(session)
    for scope in (other_sect_id, sect_id):
        await producer.produce(sect_id=scope, simulation_date=date(2026, 10, 19))
    other_jobs = list(
        (
            await session.scalars(
                select(EventOutboxORM).where(
                    EventOutboxORM.kind == "story.opportunity.relationship",
                    EventOutboxORM.event_id.in_(
                        select(EventORM.id).where(EventORM.sect_id == other_sect_id)
                    ),
                )
            )
        ).all()
    )
    assert other_jobs
    worker = DailySimulationWorker(session)
    assert (
        await worker.process_pending_relationship_story_opportunities(sect_id=sect_id, limit=1) == 1
    )
    assert all(job.status == "pending" for job in other_jobs)
    other_jobs[0].status = "processing"
    other_jobs[0].lease_expires_at = datetime.now(UTC) - timedelta(minutes=1)
    await session.flush()
    await worker.process_pending_relationship_story_opportunities(sect_id=other_sect_id, limit=100)
    assert all(job.status == "published" for job in other_jobs)


@pytest.mark.asyncio
async def test_narration_recovers_in_a_fresh_session_without_repeating_gameplay(
    proof_session, monkeypatch
):
    session = proof_session
    sect_id = await seed_fresh_sect(session)
    queued = await DailySimulationScheduler(session).enqueue(
        sect_id=sect_id, simulation_date=date(2026, 10, 19)
    )
    worker = DailySimulationWorker(session)
    run = await worker.get_run(run_id=queued.run_id)
    run.status = "running"
    original = ChronicleService.generate_with_context

    async def fail_narration(service, **kwargs):
        raise RuntimeError("process lost before narration")

    monkeypatch.setattr(ChronicleService, "generate_with_context", fail_narration)
    with pytest.raises(RuntimeError, match="process lost"):
        await worker.commit_and_finalize(run=run)
    world_ids = set(
        (
            await session.scalars(
                select(WorldEventORM.event_id).where(
                    WorldEventORM.sect_id == sect_id,
                )
            )
        ).all()
    )
    factory = async_sessionmaker(
        bind=session.bind,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
    )
    await session.close()

    async def offline_narration(service, **kwargs):
        kwargs["allow_llm"] = False
        return await original(service, **kwargs)

    monkeypatch.setattr(ChronicleService, "generate_with_context", offline_narration)
    async with factory() as recovered:
        new_worker = DailySimulationWorker(recovered)
        persisted_run = await new_worker.get_run(run_id=queued.run_id)
        assert persisted_run.status == "chronicle_pending"
        await new_worker.commit_and_finalize(run=persisted_run)
        assert persisted_run.status == "completed"
        assert (
            set(
                (
                    await recovered.scalars(
                        select(WorldEventORM.event_id).where(
                            WorldEventORM.sect_id == sect_id,
                        )
                    )
                ).all()
            )
            == world_ids
        )
        assert (
            await recovered.scalar(
                select(func.count())
                .select_from(DailyChronicleORM)
                .where(
                    DailyChronicleORM.run_id == queued.run_id,
                )
            )
            == 1
        )


async def snapshot(session, sect_id):
    result = []
    for model in (EventORM, RelationshipORM, RelationshipChangeORM, DailyChronicleORM):
        rows = list((await session.scalars(select(model).where(model.sect_id == sect_id))).all())
        result.append(sorted(str(row.id) for row in rows))
    result.append(
        list(
            (
                await session.execute(
                    select(
                        RelationshipORM.source_agent_id,
                        RelationshipORM.target_agent_id,
                        RelationshipORM.score,
                        RelationshipORM.last_event_id,
                    )
                    .where(RelationshipORM.sect_id == sect_id)
                    .order_by(RelationshipORM.id)
                )
            ).all()
        )
    )
    result.append(
        await session.scalar(
            select(func.count())
            .select_from(MemoryORM)
            .join(
                AgentORM,
                AgentORM.id == MemoryORM.agent_id,
            )
            .where(AgentORM.sect_id == sect_id)
        )
    )
    result.append(
        await session.scalar(
            select(func.count())
            .select_from(EventOutboxORM)
            .where(
                EventOutboxORM.event_id.in_(select(EventORM.id).where(EventORM.sect_id == sect_id)),
            )
        )
    )
    return result
