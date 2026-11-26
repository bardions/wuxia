"""Read-only consequence projection on real PostgreSQL; all fixture writes roll back."""

from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from wuxia.api.public import get_event_consequences
from wuxia.application.auth_service import AuthService
from wuxia.application.memory_service import MemoryMaterializationService
from wuxia.application.relationship_service import RelationshipService
from wuxia.core.api_errors import ApiError
from wuxia.domain.agents.memory_hooks import build_relationship_memory_hooks
from wuxia.domain.agents.relationship_interactions import RelationshipInteractionKind
from wuxia.domain.events.models import EventType
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.chronicles import AgentJournalORM, DailyChronicleORM
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.memories import MemoryORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.stories import StoryORM

URL = os.getenv("POSTGRES_INTEGRATION_URL")
pytestmark = pytest.mark.skipif(not URL, reason="POSTGRES_INTEGRATION_URL not configured")


@pytest.mark.asyncio
async def test_exact_record_joins_persisted_consequences_and_never_leaks_foreign_sources():
    engine = create_async_engine(URL)
    try:
        async with engine.connect() as connection:
            transaction = await connection.begin()
            async with AsyncSession(bind=connection, expire_on_commit=False) as session:
                now = datetime.now(UTC)
                owner_id, foreign_owner_id, sect_id, foreign_sect_id = [uuid4() for _ in range(4)]
                for player_id, owned_sect in (
                    (owner_id, sect_id),
                    (foreign_owner_id, foreign_sect_id),
                ):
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
                            id=owned_sect,
                            player_id=player_id,
                            name=str(owned_sect),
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
                    sect_id=sect_id, created_at=now
                )
                people = (
                    await session.scalars(
                        select(AgentORM).where(AgentORM.sect_id == sect_id).order_by(AgentORM.id)
                    )
                ).all()
                relationship = await RelationshipService(session).apply_interaction(
                    sect_id=sect_id,
                    source_agent_id=people[0].id,
                    target_agent_id=people[1].id,
                    interaction_kind=RelationshipInteractionKind.SHARED_TRAINING,
                    occurred_at=now,
                    simulation_date=now.date(),
                )
                hooks = build_relationship_memory_hooks(
                    event_id=relationship.event_id,
                    interaction_kind="shared_training",
                    opportunities=[
                        {
                            "source_agent_id": str(item.source_agent_id),
                            "target_agent_id": str(item.target_agent_id),
                            "delta": item.delta,
                            "story_hook": item.hook,
                        }
                        for item in relationship.opportunities
                    ],
                    occurred_at=now,
                )
                await MemoryMaterializationService(session).upsert_hooks(hooks)
                root_id, foreign_event_id, discovery_id = uuid4(), uuid4(), uuid4()
                session.add_all(
                    [
                        EventORM(
                            id=root_id,
                            sect_id=sect_id,
                            event_type=EventType.TRAINING,
                            severity=0.2,
                            context={
                                "action": "train_disciple",
                                "relationship_event_id": str(relationship.event_id),
                                "source_event_id": str(foreign_event_id),
                                "root_event_id": "malformed",
                            },
                            occurred_at=now - timedelta(days=60),
                            simulation_date=now.date() - timedelta(days=60),
                        ),
                        EventORM(
                            id=foreign_event_id,
                            sect_id=foreign_sect_id,
                            event_type=EventType.CONFLICT,
                            severity=0.5,
                            context={"source_event_id": str(root_id)},
                            occurred_at=now,
                        ),
                        EventORM(
                            id=discovery_id,
                            sect_id=sect_id,
                            event_type=EventType.DISCOVERY,
                            severity=0.2,
                            context={"system": "sect_evolution", "source_event_id": str(root_id)},
                            occurred_at=now,
                            simulation_date=now.date(),
                        ),
                        *[
                            EventORM(
                                id=uuid4(),
                                sect_id=sect_id,
                                event_type=EventType.RITUAL,
                                severity=0.1,
                                context={},
                                occurred_at=now,
                            )
                            for _index in range(55)
                        ],
                    ]
                )
                session.add(
                    MemoryORM(
                        id=uuid4(),
                        agent_id=people[0].id,
                        event_id=root_id,
                        source_event_id=foreign_event_id,
                        memory_type="training",
                        summary="Legacy ID is not source authority",
                        importance=0.2,
                        emotional_weight=0.1,
                        timestamp=now.replace(tzinfo=None),
                        created_at=now.replace(tzinfo=None),
                    )
                )
                await session.flush()
                run_id, chronicle_id = uuid4(), uuid4()
                session.add(
                    DailySimulationRunORM(
                        id=run_id,
                        sect_id=sect_id,
                        simulation_date=now.date(),
                        run_key=str(run_id),
                        status="completed",
                        deterministic_seed=1,
                        created_at=now,
                        updated_at=now,
                    )
                )
                await session.flush()
                session.add(
                    DailyChronicleORM(
                        id=chronicle_id,
                        run_id=run_id,
                        sect_id=sect_id,
                        simulation_date=now.date(),
                        narrative="The circle trained together.",
                        style="classical",
                        locale="en-US",
                        used_fallback=True,
                        word_count=4,
                        generated_at=now,
                        generation_mode="deterministic",
                    )
                )
                await session.flush()
                session.add(
                    AgentJournalORM(
                        id=uuid4(),
                        chronicle_id=chronicle_id,
                        run_id=run_id,
                        sect_id=sect_id,
                        agent_id=people[0].id,
                        linked_event_id=relationship.event_id,
                        entry_text="We trained together.",
                        word_count=3,
                        created_at=now,
                    )
                )
                session.add(
                    StoryORM(
                        id=uuid4(),
                        sect_id=sect_id,
                        event_id=relationship.event_id,
                        narrative="They trained together.",
                        prompt_tokens=0,
                        completion_tokens=0,
                        model_deployment="deterministic",
                        generated_at=now.replace(tzinfo=None),
                    )
                )
                await session.flush()
                before = await session.scalar(select(func.count()).select_from(EventORM))
                record = await get_event_consequences(
                    event_id=root_id, session=session, principal=SimpleNamespace(player_id=owner_id)
                )
                assert record.event.id == root_id
                assert {event.id for event in record.linked_events} == {
                    relationship.event_id,
                    discovery_id,
                }
                assert len(record.relationships) == 2
                assert len(record.memories) == 2
                assert len(record.journals) == len(record.chronicles) == 1
                assert record.daily_chronicles == []
                assert record.journals[0].linked_event_id == relationship.event_id
                assert record.chronicles[0].event_id == relationship.event_id
                assert all(
                    memory.source_event_id == relationship.event_id for memory in record.memories
                )
                assert not record.event.context.get("memories")
                assert record.truncated is False
                assert await session.scalar(select(func.count()).select_from(EventORM)) == before
                assert not session.new and not session.dirty and not session.deleted
                with pytest.raises(ApiError):
                    await get_event_consequences(
                        event_id=root_id,
                        session=session,
                        principal=SimpleNamespace(player_id=foreign_owner_id),
                    )
                day_record = await get_event_consequences(
                    event_id=relationship.event_id,
                    session=session,
                    principal=SimpleNamespace(player_id=owner_id),
                )
                assert len(day_record.daily_chronicles) == 1
                source_ids = set(day_record.daily_chronicles[0].source_event_ids)
                assert relationship.event_id in source_ids
                assert discovery_id in source_ids
                assert foreign_event_id not in source_ids
            await transaction.rollback()
    finally:
        await engine.dispose()
