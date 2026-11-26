"""Bounded Story Issue projection reads on PostgreSQL."""

from __future__ import annotations

import os
from datetime import UTC, date, datetime, time, timedelta
from math import ceil
from time import perf_counter
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from wuxia.application.auth_service import AuthService
from wuxia.application.story_issue_outcome_service import StoryIssueOutcomeService
from wuxia.application.story_issue_projection import StoryIssueProjectionService
from wuxia.application.story_issue_service import get_story_issue_snapshot
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.domain.events.story_chain_rules import build_story_chain_steps
from wuxia.domain.story_prioritization import StoryThreadStatus, StoryThreadTransition
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.story_issues import (
    StoryIssueParticipantORM,
    StoryIssueThreadEventORM,
    StoryIssueThreadORM,
)

URL = os.getenv("POSTGRES_INTEGRATION_URL")
pytestmark = pytest.mark.skipif(not URL, reason="POSTGRES_INTEGRATION_URL not configured")


@pytest.mark.asyncio
async def test_story_issue_read_is_bounded_and_anchored_to_committed_simulation_date() -> None:
    engine = create_async_engine(URL)
    try:
        async with engine.connect() as connection:
            transaction = await connection.begin()
            async with AsyncSession(bind=connection, expire_on_commit=False) as session:
                now = datetime.now(tz=UTC)
                player_id, sect_id = uuid4(), uuid4()
                session.add(
                    PlayerORM(
                        id=player_id,
                        username=str(player_id),
                        email=f"{player_id}@example.test",
                        created_at=now,
                        last_active_at=now,
                    )
                )
                await session.flush()
                session.add(
                    SectORM(
                        id=sect_id,
                        player_id=player_id,
                        name="Projection Test Sect",
                        tier="mortal",
                        qi_current=0,
                        qi_lifetime_total=0,
                        qi_last_updated=now,
                        momentum_current=0,
                        momentum_cap=100,
                        created_at=now,
                        specialization="balanced",
                        specialization_tier="founder",
                        evolution_mastery_states={},
                        evolution_identity_summary={},
                    )
                )
                await session.flush()
                await AuthService(session)._provision_founder_roster(
                    sect_id=sect_id,
                    created_at=now,
                )
                agents = list(
                    (
                        await session.scalars(
                            select(AgentORM)
                            .where(AgentORM.sect_id == sect_id)
                            .order_by(AgentORM.id)
                        )
                    ).all()
                )
                simulation_date = date(2026, 11, 2)
                simulation_start = datetime.combine(
                    simulation_date,
                    time(hour=9),
                    tzinfo=UTC,
                )
                run_id = uuid4()
                session.add(
                    DailySimulationRunORM(
                        id=run_id,
                        sect_id=sect_id,
                        simulation_date=simulation_date,
                        run_key=str(run_id),
                        status="chronicle_pending",
                        deterministic_seed=1,
                        committed_at=now,
                        created_at=now,
                        updated_at=now,
                    )
                )

                thread_rows: list[StoryIssueThreadORM] = []
                thread_events: list[StoryIssueThreadEventORM] = []
                participants: list[StoryIssueParticipantORM] = []
                event_participants: list[EventParticipantORM] = []
                source_events: list[EventORM] = []
                for index in range(500):
                    event_id, thread_id = uuid4(), uuid4()
                    occurred_at = simulation_start - timedelta(minutes=index)
                    source_events.append(
                        EventORM(
                            id=event_id,
                            sect_id=sect_id,
                            event_type=EventType.CONFLICT,
                            severity=0.5,
                            context={"source": "projection_fixture"},
                            occurred_at=occurred_at,
                        )
                    )
                    event_participants.extend(
                        [
                            EventParticipantORM(
                                event_id=event_id,
                                agent_id=agents[0].id,
                                role=EventParticipantRole.INITIATOR,
                            ),
                            EventParticipantORM(
                                event_id=event_id,
                                agent_id=agents[1].id,
                                role=EventParticipantRole.TARGET,
                            ),
                        ]
                    )
                    thread_rows.append(
                        StoryIssueThreadORM(
                            id=thread_id,
                            sect_id=sect_id,
                            status=StoryThreadStatus.OPEN.value,
                            root_event_id=event_id,
                            latest_event_id=event_id,
                            unresolved_consequence_event_id=event_id,
                            opened_simulation_date=simulation_date,
                            last_advanced_simulation_date=simulation_date,
                            human_stakes=index,
                            consequence_visibility=50,
                            relationship_impact=10,
                            continuity=0,
                            novelty=1,
                            updated_at=now,
                        )
                    )
                    thread_events.append(
                        StoryIssueThreadEventORM(
                            thread_id=thread_id,
                            event_id=event_id,
                            transition="open",
                            simulation_date=simulation_date,
                            occurred_at=occurred_at,
                        )
                    )
                    for agent in agents[:2]:
                        participants.append(
                            StoryIssueParticipantORM(
                                thread_id=thread_id,
                                agent_id=agent.id,
                                last_event_id=event_id,
                                last_occurred_at=occurred_at,
                                priority=50,
                            )
                        )

                daily_update_event_id = uuid4()
                source_events.append(
                    EventORM(
                        id=daily_update_event_id,
                        sect_id=sect_id,
                        event_type=EventType.TRAINING,
                        severity=1.0,
                        context={"source": "standalone_daily_update"},
                        occurred_at=simulation_start + timedelta(hours=1),
                    )
                )
                event_participants.append(
                    EventParticipantORM(
                        event_id=daily_update_event_id,
                        agent_id=agents[2].id,
                        role=EventParticipantRole.TARGET,
                    )
                )

                unrelated_events = [
                    EventORM(
                        id=uuid4(),
                        sect_id=sect_id,
                        event_type=EventType.RITUAL,
                        severity=0.1,
                        context={},
                        occurred_at=now - timedelta(days=365, minutes=index),
                    )
                    for index in range(5000)
                ]
                session.add_all([*source_events, *unrelated_events])
                await session.flush()
                session.add_all(thread_rows)
                await session.flush()
                session.add_all([*thread_events, *participants, *event_participants])
                await session.flush()

                query_durations = []
                snapshot = None
                for _sample in range(20):
                    started_at = perf_counter()
                    snapshot = await get_story_issue_snapshot(session, sect_id=sect_id)
                    query_durations.append(perf_counter() - started_at)
                p95_seconds = sorted(query_durations)[ceil(0.95 * len(query_durations)) - 1]
                selection = snapshot.selection

                assert selection.as_of_simulation_date == simulation_date
                assert selection.main_story is not None
                assert len(selection.secondary_stories) == 5
                assert selection.main_story.thread.root_event_id == source_events[499].id
                assert len(snapshot.latest_events) <= 500
                assert len(selection.main_story.thread.participant_ids) == 2
                assert len(selection.character_updates) == 1
                assert selection.character_updates[0].agent_id == agents[2].id
                assert selection.character_updates[0].source_event_id == daily_update_event_id
                assert p95_seconds <= 0.250, f"Story Issue p95 was {p95_seconds:.3f}s"
            await transaction.rollback()
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_distinct_roots_keep_distinct_threads_and_linked_dormant_thread_reactivates() -> None:
    engine = create_async_engine(URL)
    try:
        async with engine.connect() as connection:
            transaction = await connection.begin()
            async with AsyncSession(bind=connection, expire_on_commit=False) as session:
                now = datetime.now(tz=UTC)
                player_id, sect_id = uuid4(), uuid4()
                session.add(
                    PlayerORM(
                        id=player_id,
                        username=str(player_id),
                        email=f"{player_id}@example.test",
                        created_at=now,
                        last_active_at=now,
                    )
                )
                await session.flush()
                session.add(
                    SectORM(
                        id=sect_id,
                        player_id=player_id,
                        name="Relationship Thread Sect",
                        tier="mortal",
                        qi_current=0,
                        qi_lifetime_total=0,
                        qi_last_updated=now,
                        momentum_current=0,
                        momentum_cap=100,
                        created_at=now,
                        specialization="balanced",
                        specialization_tier="founder",
                        evolution_mastery_states={},
                        evolution_identity_summary={},
                    )
                )
                await session.flush()
                await AuthService(session)._provision_founder_roster(
                    sect_id=sect_id,
                    created_at=now,
                )
                agents = list(
                    (
                        await session.scalars(
                            select(AgentORM)
                            .where(AgentORM.sect_id == sect_id)
                            .order_by(AgentORM.id)
                        )
                    ).all()
                )
                projection = StoryIssueProjectionService(session)
                simulation_date = now.date() - timedelta(days=1)
                simulation_start = datetime.combine(
                    simulation_date,
                    time(hour=9),
                    tzinfo=UTC,
                )
                run_id = uuid4()
                session.add(
                    DailySimulationRunORM(
                        id=run_id,
                        sect_id=sect_id,
                        simulation_date=simulation_date,
                        run_key=str(run_id),
                        status="completed",
                        deterministic_seed=2,
                        committed_at=now,
                        created_at=now,
                        updated_at=now,
                    )
                )
                await session.flush()
                root_ids = [uuid4(), uuid4()]
                for index, root_id in enumerate(root_ids):
                    occurred_at = simulation_start + timedelta(hours=index)
                    session.add(
                        EventORM(
                            id=root_id,
                            sect_id=sect_id,
                            event_type=EventType.CONFLICT,
                            severity=0.6,
                            context={"system": "relationship"},
                            occurred_at=occurred_at,
                            simulation_date=simulation_date,
                        )
                    )
                    await session.flush()
                    steps = build_story_chain_steps(
                        root_event_id=root_id,
                        sect_id=sect_id,
                        interaction_kind="humiliation",
                        opportunities=[
                            {
                                "source_agent_id": str(agents[0].id),
                                "target_agent_id": str(agents[1].id),
                                "delta": -12,
                            }
                        ],
                        occurred_at=occurred_at,
                    )
                    await projection.open_relationship_tensions(
                        sect_id=sect_id,
                        root_event_id=root_id,
                        occurred_at=occurred_at,
                        event_severity=0.6,
                        steps=steps,
                    )
                threads = list(
                    (
                        await session.scalars(
                            select(StoryIssueThreadORM).where(
                                StoryIssueThreadORM.sect_id == sect_id
                            )
                        )
                    ).all()
                )
                assert len(threads) == 2
                threads_by_root = {thread.root_event_id: thread for thread in threads}
                assert set(threads_by_root) == set(root_ids)
                assert all(thread.status == StoryThreadStatus.OPEN.value for thread in threads)
                assert threads_by_root[root_ids[0]].id != threads_by_root[root_ids[1]].id

                dormant_dates = [simulation_date + timedelta(days=index) for index in (1, 2, 3)]
                continuation_dates = [
                    dormant_dates[-1] + timedelta(days=index) for index in (1, 2, 3)
                ]
                session.add_all(
                    [
                        DailySimulationRunORM(
                            id=uuid4(),
                            sect_id=sect_id,
                            simulation_date=run_date,
                            run_key=str(uuid4()),
                            status="completed",
                            deterministic_seed=index,
                            committed_at=now,
                            created_at=now,
                            updated_at=now,
                        )
                        for index, run_date in enumerate(dormant_dates, start=3)
                    ]
                    + [
                        DailySimulationRunORM(
                            id=uuid4(),
                            sect_id=sect_id,
                            simulation_date=run_date,
                            run_key=str(uuid4()),
                            status="completed",
                            deterministic_seed=index,
                            committed_at=now,
                            created_at=now,
                            updated_at=now,
                        )
                        for index, run_date in enumerate(continuation_dates, start=6)
                    ]
                )
                await session.flush()
                await projection.mark_dormant(
                    sect_id=sect_id,
                    as_of_simulation_date=dormant_dates[-1],
                )
                for thread in threads:
                    await session.refresh(thread)
                    assert thread.status == StoryThreadStatus.DORMANT.value

                reactivation_event_id = uuid4()
                reactivation_occurred_at = simulation_start + timedelta(days=4)
                session.add(
                    EventORM(
                        id=reactivation_event_id,
                        sect_id=sect_id,
                        event_type=EventType.CONFLICT,
                        severity=0.7,
                        context={"system": "relationship_interaction"},
                        occurred_at=reactivation_occurred_at,
                        simulation_date=continuation_dates[0],
                    )
                )
                await session.flush()
                await projection.apply_chain_event(
                    root_event_id=root_ids[0],
                    event_id=reactivation_event_id,
                    sect_id=sect_id,
                    occurred_at=reactivation_occurred_at,
                    transition=StoryThreadTransition.ADVANCE,
                    participant_ids=(agents[0].id, agents[1].id),
                    event_severity=0.7,
                    relationship_impact=15,
                )
                await session.refresh(threads_by_root[root_ids[0]])
                await session.refresh(threads_by_root[root_ids[1]])
                assert threads_by_root[root_ids[0]].status == StoryThreadStatus.ACTIVE.value
                assert threads_by_root[root_ids[0]].latest_event_id == reactivation_event_id
                assert threads_by_root[root_ids[1]].status == StoryThreadStatus.DORMANT.value

                outcome_service = StoryIssueOutcomeService(session)
                outcome_args = dict(
                    actor_id=player_id,
                    thread_id=threads_by_root[root_ids[0]].id,
                    root_event_id=root_ids[0],
                    evidence_event_ids=(root_ids[0], reactivation_event_id),
                    sect_id=sect_id,
                    transition=StoryThreadTransition.RESOLVE,
                    idempotency_key="explicit-resolution",
                    occurred_at=simulation_start + timedelta(days=5),
                )
                with pytest.raises(ValueError, match="owning player"):
                    await outcome_service.record_relationship_outcome(
                        **{**outcome_args, "actor_id": uuid4()}
                    )
                resolution_event_id = await outcome_service.record_relationship_outcome(
                    **outcome_args
                )
                assert (
                    await outcome_service.record_relationship_outcome(**outcome_args)
                    == resolution_event_id
                )
                with pytest.raises(ValueError, match="Conflicting"):
                    await outcome_service.record_relationship_outcome(
                        **{
                            **outcome_args,
                            "evidence_event_ids": (root_ids[0],),
                        }
                    )

                later_root_id = uuid4()
                later_occurred_at = simulation_start + timedelta(days=6)
                session.add(
                    EventORM(
                        id=later_root_id,
                        sect_id=sect_id,
                        event_type=EventType.CONFLICT,
                        severity=0.6,
                        context={"system": "relationship"},
                        occurred_at=later_occurred_at,
                        simulation_date=continuation_dates[1],
                    )
                )
                await session.flush()
                later_steps = build_story_chain_steps(
                    root_event_id=later_root_id,
                    sect_id=sect_id,
                    interaction_kind="humiliation",
                    opportunities=[
                        {
                            "source_agent_id": str(agents[0].id),
                            "target_agent_id": str(agents[1].id),
                            "delta": -12,
                        }
                    ],
                    occurred_at=later_occurred_at,
                )
                await projection.open_relationship_tensions(
                    sect_id=sect_id,
                    root_event_id=later_root_id,
                    occurred_at=later_occurred_at,
                    event_severity=0.6,
                    steps=later_steps,
                )
                all_threads = list(
                    (
                        await session.scalars(
                            select(StoryIssueThreadORM)
                            .where(StoryIssueThreadORM.sect_id == sect_id)
                            .order_by(
                                StoryIssueThreadORM.opened_simulation_date, StoryIssueThreadORM.id
                            )
                        )
                    ).all()
                )
                threads_by_root = {thread.root_event_id: thread for thread in all_threads}
                assert len(all_threads) == 3
                assert threads_by_root[root_ids[0]].status == StoryThreadStatus.RESOLVED.value
                assert (
                    threads_by_root[root_ids[0]].last_advanced_simulation_date
                    == continuation_dates[-1]
                )
                assert threads_by_root[root_ids[1]].status == StoryThreadStatus.DORMANT.value
                assert threads_by_root[later_root_id].status == StoryThreadStatus.OPEN.value
                assert (
                    threads_by_root[later_root_id].opened_simulation_date == continuation_dates[1]
                )
                assert threads_by_root[later_root_id].id != threads_by_root[root_ids[0]].id

                replacement_root_id = uuid4()
                replacement_occurred_at = simulation_start + timedelta(days=7)
                session.add(
                    EventORM(
                        id=replacement_root_id,
                        sect_id=sect_id,
                        event_type=EventType.CONFLICT,
                        severity=0.6,
                        context={"system": "relationship"},
                        occurred_at=replacement_occurred_at,
                        simulation_date=continuation_dates[2],
                    )
                )
                await session.flush()
                replacement_steps = build_story_chain_steps(
                    root_event_id=replacement_root_id,
                    sect_id=sect_id,
                    interaction_kind="humiliation",
                    opportunities=[
                        {
                            "source_agent_id": str(agents[2].id),
                            "target_agent_id": str(agents[3].id),
                            "delta": -15,
                        }
                    ],
                    occurred_at=replacement_occurred_at,
                )
                await projection.open_relationship_tensions(
                    sect_id=sect_id,
                    root_event_id=replacement_root_id,
                    occurred_at=replacement_occurred_at,
                    event_severity=0.6,
                    steps=replacement_steps,
                )
                replacement_thread = await session.scalar(
                    select(StoryIssueThreadORM).where(
                        StoryIssueThreadORM.sect_id == sect_id,
                        StoryIssueThreadORM.root_event_id == replacement_root_id,
                    )
                )
                assert replacement_thread is not None

                await outcome_service.record_relationship_outcome(
                    actor_id=player_id,
                    thread_id=threads_by_root[later_root_id].id,
                    root_event_id=later_root_id,
                    evidence_event_ids=(later_root_id, replacement_root_id),
                    sect_id=sect_id,
                    transition=StoryThreadTransition.SUPERSEDE,
                    replacement_thread_id=replacement_thread.id,
                    idempotency_key="explicit-absorption",
                    occurred_at=datetime.combine(continuation_dates[-1], time(hour=12), tzinfo=UTC),
                )
                await session.refresh(threads_by_root[later_root_id])
                assert threads_by_root[later_root_id].status == StoryThreadStatus.SUPERSEDED.value
                assert (
                    threads_by_root[later_root_id].superseded_by_thread_id == replacement_thread.id
                )
                assert replacement_thread.status == StoryThreadStatus.OPEN.value
            await transaction.rollback()
    finally:
        await engine.dispose()
