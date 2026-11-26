"""Offline sect-day production through the real worker and PostgreSQL."""

from __future__ import annotations

import os
import uuid
from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace

import pytest
import pytest_asyncio
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import wuxia.application.daily_simulation_producer as daily_producer_module
from wuxia.application.auth_service import AuthService
from wuxia.application.chronicle_service import ChronicleService
from wuxia.application.daily_simulation_producer import DailySimulationProducer
from wuxia.application.founding_situation_contract import FoundingSituationResponse
from wuxia.application.founding_situation_service import FoundingSituationService
from wuxia.application.memory_service import MemoryMaterializationService
from wuxia.application.simulation_service import DailySimulationScheduler, DailySimulationWorker
from wuxia.core.config import settings
from wuxia.domain.agents.actions import ActionType
from wuxia.domain.event_sourcing.events import EventKind
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.domain.story_prioritization import StoryThreadStatus
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.chronicles import DailyChronicleORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.memories import MemoryORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.relationship_changes import RelationshipChangeORM
from wuxia.infrastructure.database.orm.relationships import RelationshipORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.story_issues import (
    StoryIssueThreadEventORM,
    StoryIssueThreadORM,
)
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
@pytest.mark.parametrize(
    ("action_type", "error", "message"),
    [
        (ActionType.FORGE_ALLIANCE, ValueError, "Alliance action requires a target agent"),
        (ActionType.REST, RuntimeError, "Daily agent action did not persist its canonical event"),
    ],
)
async def test_daily_producer_rejects_missing_action_facts(
    proof_session, monkeypatch, action_type, error, message
):
    session = proof_session
    sect_id = await seed_fresh_sect(session)
    monkeypatch.setattr(
        daily_producer_module,
        "decide",
        lambda *args, **kwargs: SimpleNamespace(
            action=SimpleNamespace(action_type=action_type, target_id=None),
            all_scores={},
        ),
    )
    if action_type is ActionType.REST:
        original_get = session.get

        async def missing_event(model, *args, **kwargs):
            if model is EventORM:
                return None
            return await original_get(model, *args, **kwargs)

        monkeypatch.setattr(session, "get", missing_event)

    with pytest.raises(error, match=message):
        await DailySimulationProducer(session).produce(
            sect_id=sect_id, simulation_date=date(2026, 10, 19)
        )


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
async def test_deferred_record_review_uses_one_daily_slot_and_replays_atomically(
    proof_session, monkeypatch
):
    monkeypatch.setattr(settings, "story_issues_enabled", True)
    session = proof_session
    sect_id = await seed_fresh_sect(session)
    sect = await session.get(SectORM, sect_id)
    agents = list(
        (
            await session.scalars(
                select(AgentORM)
                .where(AgentORM.sect_id == sect_id)
                .order_by(AgentORM.created_at.asc(), AgentORM.id.asc())
            )
        ).all()
    )
    assert len(agents) == 5
    elder_id, claimant_id = agents[1].id, agents[2].id
    founding_date = date(2026, 10, 19)
    founding_run_id = uuid.uuid4()
    session.add(
        DailySimulationRunORM(
            id=founding_run_id,
            sect_id=sect_id,
            simulation_date=founding_date,
            run_key=f"{sect_id}:{founding_date.isoformat()}",
            status="completed",
            deterministic_seed=481,
            committed_at=datetime(2026, 10, 19, 23, tzinfo=UTC),
            created_at=datetime(2026, 10, 19, 23, tzinfo=UTC),
            updated_at=datetime(2026, 10, 19, 23, tzinfo=UTC),
        )
    )
    await session.flush()
    root_id = uuid.uuid4()
    root = EventORM(
        id=root_id,
        sect_id=sect_id,
        event_type=EventType.RITUAL,
        severity=0.2,
        occurred_at=datetime(2026, 10, 19, 12, tzinfo=UTC),
        simulation_date=founding_date,
        context={
            "system": "founding_era",
            "founding_situation": {
                "schema_version": 1,
                "situation_key": "founding.courtyard_record.v1",
                "record_key": "courtyard_drill_record",
                "claimant_agent_id": str(claimant_id),
                "elder_agent_id": str(elder_id),
                "claim_kind": "important_detail_omitted",
                "elder_position": "review_before_amendment",
                "unresolved_question": "Should the shared courtyard account include the disciple's "
                'correction?',
                "follow_up_policy": "claimant_requests_review_once",
                "follow_up_policy_version": 1,
            },
        },
    )
    session.add(root)
    await session.flush()
    session.add_all(
        [
            EventParticipantORM(
                event_id=root_id,
                agent_id=claimant_id,
                role=EventParticipantRole.TARGET,
            ),
            EventParticipantORM(
                event_id=root_id,
                agent_id=elder_id,
                role=EventParticipantRole.INITIATOR,
            ),
        ]
    )
    await session.flush()
    deferred = await FoundingSituationService(session).record_response(
        actor_id=sect.player_id,
        sect_id=sect_id,
        response=FoundingSituationResponse(
            schema_version=1,
            situation_key="founding.courtyard_record.v1",
            root_event_id=root_id,
            response_kind="defer_for_review",
        ),
        idempotency_key="daily-record-review-defer-001",
    )
    deferred_event_id = uuid.UUID(str(deferred["event_id"]))
    simulation_date = date(2026, 10, 20)

    result = await DailySimulationProducer(session).produce(
        sect_id=sect_id,
        simulation_date=simulation_date,
    )

    assert result.actions == result.events == 5
    request_events = list(
        (
            await session.scalars(
                select(EventORM).where(
                    EventORM.sect_id == sect_id,
                    EventORM.event_type == EventType.RECORD_REVIEW_REQUESTED,
                )
            )
        ).all()
    )
    assert len(request_events) == 1
    request = request_events[0]
    assert request.context["action"] == "request_record_review"
    assert request.simulation_date == simulation_date
    lifecycle = request.context["record_review_lifecycle"]
    assert lifecycle["root_event_id"] == str(root_id)
    assert lifecycle["deferred_response_event_id"] == str(deferred_event_id)
    assert lifecycle["simulation_date"] == simulation_date.isoformat()
    participant_roles = dict(
        (
            await session.execute(
                select(EventParticipantORM.agent_id, EventParticipantORM.role).where(
                    EventParticipantORM.event_id == request.id
                )
            )
        ).all()
    )
    assert participant_roles == {
        claimant_id: EventParticipantRole.INITIATOR,
        elder_id: EventParticipantRole.TARGET,
    }
    outbox = await session.scalar(
        select(EventOutboxORM).where(EventOutboxORM.event_id == request.id)
    )
    stored = await session.scalar(select(WorldEventORM).where(WorldEventORM.event_id == request.id))
    assert outbox is not None and outbox.kind == EventKind.RECORD_REVIEW_REQUESTED.value
    assert outbox.metadata_json["simulation_date"] == simulation_date.isoformat()
    assert stored is not None and stored.kind == EventKind.RECORD_REVIEW_REQUESTED.value
    assert stored.simulation_date == simulation_date
    assert stored.metadata_json["causation_id"] == str(deferred_event_id)

    memories = list(
        (
            await session.scalars(select(MemoryORM).where(MemoryORM.source_event_id == request.id))
        ).all()
    )
    assert {memory.agent_id for memory in memories} == {claimant_id, elder_id}
    assert {memory.memory_type.value for memory in memories} == {"procedural"}
    assert {memory.emotional_weight for memory in memories} == {0.0}
    assert not list(
        (
            await session.scalars(
                select(RelationshipChangeORM).where(
                    RelationshipChangeORM.relationship_event_id == request.id
                )
            )
        ).all()
    )

    thread_id = uuid.uuid5(
        sect_id,
        f"founding-situation-v1:{root_id}:founding.courtyard_record.v1",
    )
    thread = await session.get(StoryIssueThreadORM, thread_id)
    assert thread is not None
    assert thread.status == StoryThreadStatus.ACTIVE.value
    assert thread.last_advanced_simulation_date == simulation_date
    assert thread.unresolved_question == root.context["founding_situation"]["unresolved_question"]
    assert (
        await session.get(
            StoryIssueThreadEventORM,
            {"thread_id": thread_id, "event_id": request.id},
        )
        is not None
    )

    claimant_day_actions = list(
        (
            await session.scalars(
                select(EventORM).where(
                    EventORM.sect_id == sect_id,
                    EventORM.context["agent_id"].as_string() == str(claimant_id),
                    EventORM.occurred_at >= datetime.combine(simulation_date, datetime.min.time()),
                    EventORM.occurred_at
                    < datetime.combine(simulation_date + timedelta(days=1), datetime.min.time()),
                )
            )
        ).all()
    )
    assert [event.id for event in claimant_day_actions] == [request.id]

    replay = await DailySimulationProducer(session).produce(
        sect_id=sect_id,
        simulation_date=simulation_date,
    )
    assert replay.actions == replay.events == 0
    assert (
        len(
            (
                await session.scalars(
                    select(MemoryORM).where(MemoryORM.source_event_id == request.id)
                )
            ).all()
        )
        == 2
    )

    blocked_date = simulation_date + timedelta(days=1)
    blocked_run_id = uuid.uuid4()
    blocked_committed_at = datetime(2026, 10, 21, 23, tzinfo=UTC)
    session.add(
        DailySimulationRunORM(
            id=blocked_run_id,
            sect_id=sect_id,
            simulation_date=blocked_date,
            run_key=f"{sect_id}:{blocked_date.isoformat()}",
            status="completed",
            deterministic_seed=482,
            committed_at=blocked_committed_at,
            created_at=blocked_committed_at,
            updated_at=blocked_committed_at,
        )
    )
    await session.flush()
    review_service = FoundingSituationService(session)
    blocked_id = await review_service.record_review_blocked(
        sect_id=sect_id,
        request_event_id=request.id,
        blocker_code="required_source_unavailable",
        simulation_date=blocked_date,
        occurred_at=datetime(2026, 10, 21, 12, tzinfo=UTC),
    )
    assert (
        await review_service.record_review_blocked(
            sect_id=sect_id,
            request_event_id=request.id,
            blocker_code="required_source_unavailable",
            simulation_date=blocked_date,
            occurred_at=datetime(2026, 10, 21, 12, tzinfo=UTC),
        )
        == blocked_id
    )
    blocked = await session.get(EventORM, blocked_id)
    assert blocked is not None and blocked.event_type is EventType.RECORD_REVIEW_BLOCKED
    assert (
        blocked.context["record_review_lifecycle"]["blocker_code"] == "required_source_unavailable"
    )
    assert (
        await session.scalar(
            select(WorldEventORM.event_id).where(WorldEventORM.event_id == blocked_id)
        )
        == blocked_id
    )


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
        simulation_date=date(2026, 10, 19),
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
