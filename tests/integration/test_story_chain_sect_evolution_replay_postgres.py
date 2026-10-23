"""Postgres replay/idempotency coverage for story chains and sect evolution."""

from __future__ import annotations

import os
import uuid
from datetime import UTC, datetime

import pytest
import pytest_asyncio
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from wuxia.application.sect_evolution_service import SectEvolutionDiscovery
from wuxia.application.simulation_service import DailySimulationWorker, _story_chain_step_id
from wuxia.domain.agents.models import CultivationStage
from wuxia.domain.events.models import EventType
from wuxia.domain.events.story_chain_rules import StoryChainStepKind
from wuxia.domain.sect.models import MasteryEvolutionTier, SectEvolutionStage, SectMasteryKind
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.story_event_chains import StoryEventChainORM

POSTGRES_INTEGRATION_URL = os.getenv("POSTGRES_INTEGRATION_URL")
pytestmark = pytest.mark.skipif(
    not POSTGRES_INTEGRATION_URL,
    reason="POSTGRES_INTEGRATION_URL is not configured for integration tests.",
)


@pytest_asyncio.fixture
async def session_factory():
    assert POSTGRES_INTEGRATION_URL is not None
    engine = create_async_engine(POSTGRES_INTEGRATION_URL, echo=False)
    try:
        yield async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    finally:
        await engine.dispose()


async def _seed_session(session: AsyncSession) -> tuple[uuid.UUID, uuid.UUID, uuid.UUID, uuid.UUID]:
    now_aware = datetime.now(tz=UTC)
    now_naive = now_aware.replace(tzinfo=None)
    player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    initiator_id = uuid.uuid4()
    target_id = uuid.uuid4()
    session.add(
        PlayerORM(
            id=player_id,
            username=f"replay-{player_id}",
            email=f"{player_id}@example.test",
            created_at=now_aware,
            last_active_at=now_aware,
        )
    )
    session.add(
        SectORM(
            id=sect_id,
            player_id=player_id,
            name=f"Replay Sect {sect_id}",
            tier="mortal",
            qi_current=0.0,
            qi_lifetime_total=0.0,
            qi_last_updated=now_aware,
            created_at=now_aware,
            momentum_current=72.0,
            momentum_cap=100.0,
            specialization="balanced",
            specialization_tier="founder",
            evolution_mastery_states={},
            evolution_identity_summary={},
        )
    )
    session.add_all(
        [
            AgentORM(
                id=initiator_id,
                sect_id=sect_id,
                name="Initiator",
                cultivation_stage=CultivationStage.QI_CONDENSATION,
                qi_affinity=1.0,
                loyalty=0.5,
                traits=[],
                goals=[],
                created_at=now_naive,
            ),
            AgentORM(
                id=target_id,
                sect_id=sect_id,
                name="Target",
                cultivation_stage=CultivationStage.QI_CONDENSATION,
                qi_affinity=1.0,
                loyalty=0.5,
                traits=[],
                goals=[],
                created_at=now_naive,
            ),
        ]
    )
    await session.flush()
    return player_id, sect_id, initiator_id, target_id


@pytest.mark.asyncio
async def test_story_chain_and_sect_evolution_materialization_is_replay_safe(
    session_factory,
) -> None:
    async with session_factory() as session:
        session.sync_session.autoflush = False
        _, sect_id, initiator_id, target_id = await _seed_session(session)
        source_event_id = uuid.uuid4()
        now_aware = datetime.now(tz=UTC)
        now_naive = now_aware.replace(tzinfo=None)
        session.add(
            EventORM(
                id=source_event_id,
                sect_id=sect_id,
                event_type=EventType.CONFLICT,
                severity=0.8,
                context={"system": "integration"},
                occurred_at=now_naive,
            )
        )
        await session.flush()

        worker = DailySimulationWorker(session)
        steps = await worker._upsert_story_chain_steps(
            event_id=source_event_id,
            sect_id=sect_id,
            interaction_kind="conflict",
            opportunities=[
                {
                    "source_agent_id": str(initiator_id),
                    "target_agent_id": str(target_id),
                    "delta": -10,
                }
            ],
            occurred_at=now_naive,
        )
        assert len(steps) == 3
        step = next(item for item in steps if item.step_kind == StoryChainStepKind.CHALLENGE)
        step_id = _story_chain_step_id(
            root_event_id=source_event_id,
            initiator_agent_id=initiator_id,
            target_agent_id=target_id,
            step_kind=step.step_kind.value,
        )
        await session.flush()
        first_chain_count = await session.scalar(
            select(func.count())
            .select_from(StoryEventChainORM)
            .where(StoryEventChainORM.id == step_id)
        )
        assert first_chain_count == 1

        discovery = SectEvolutionDiscovery(
            discovery_type="identity",
            stage=SectEvolutionStage.DISCOVERED,
            mastery=SectMasteryKind.SCHOLAR,
            identity_name="The Listening Tradition",
            tradition_score=61.0,
            mastery_tier=MasteryEvolutionTier.TRADITION,
        )
        await worker._materialize_sect_evolution_discoveries(
            sect_id=sect_id,
            source_event_id=source_event_id,
            discoveries=(discovery, discovery),
            occurred_at=now_naive,
        )
        await session.flush()
        first_discovery_count = await session.scalar(
            text(
                """
                SELECT COUNT(*)
                FROM events
                WHERE sect_id = :sect_id
                  AND event_type = :event_type
                """
            ),
            {"sect_id": sect_id, "event_type": EventType.DISCOVERY.value},
        )
        assert first_discovery_count == 1

        # Replaying the same inputs must not add another chain row or discovery event.
        replayed_steps = await worker._upsert_story_chain_steps(
            event_id=source_event_id,
            sect_id=sect_id,
            interaction_kind="conflict",
            opportunities=[
                {
                    "source_agent_id": str(initiator_id),
                    "target_agent_id": str(target_id),
                    "delta": -10,
                }
            ],
            occurred_at=now_naive,
        )
        assert len(replayed_steps) == 3
        existing_chain = await session.get(StoryEventChainORM, step_id)
        assert existing_chain is not None
        await worker._materialize_sect_evolution_discoveries(
            sect_id=sect_id,
            source_event_id=source_event_id,
            discoveries=(discovery,),
            occurred_at=now_naive,
        )
        await session.flush()
        second_chain_count = await session.scalar(
            select(func.count())
            .select_from(StoryEventChainORM)
            .where(StoryEventChainORM.id == step_id)
        )
        second_discovery_count = await session.scalar(
            text(
                """
                SELECT COUNT(*)
                FROM events
                WHERE sect_id = :sect_id
                  AND event_type = :event_type
                """
            ),
            {"sect_id": sect_id, "event_type": EventType.DISCOVERY.value},
        )
        assert second_chain_count == first_chain_count == 1
        assert second_discovery_count == first_discovery_count == 1

        await session.rollback()
