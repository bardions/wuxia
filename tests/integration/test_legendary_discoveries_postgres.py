"""PostgreSQL replay tests for history-derived legendary interpretations."""

from __future__ import annotations

import os
import uuid
from datetime import UTC, datetime

import pytest
import pytest_asyncio
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import wuxia.infrastructure.database.orm  # noqa: F401
from wuxia.application.legendary_discovery_service import LegendaryDiscoveryService
from wuxia.application.world_history_service import WorldHistoryService
from wuxia.domain.agents.models import CultivationStage
from wuxia.domain.discoveries.legendary import LegendaryConcept, LegendaryStatus
from wuxia.domain.event_sourcing.events import CanonicalDiscoveryEvent, EventMetadata
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.domain.sect.models import SectTier
from wuxia.domain.sites.source_predicates import DestructionLevel, KnowledgeLossProfile
from wuxia.infrastructure.database.base import Base
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.legendary_discoveries import (
    LegendaryDiscoveryORM,
    LegendaryEvaluationORM,
    LegendaryEvidenceORM,
)
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM
from wuxia.infrastructure.event_sourcing.outbox import EventOutbox
from wuxia.infrastructure.event_sourcing.postgres_event_store import PostgresEventStore

POSTGRES_INTEGRATION_URL = os.getenv("POSTGRES_INTEGRATION_URL")
pytestmark = pytest.mark.skipif(
    not POSTGRES_INTEGRATION_URL,
    reason="POSTGRES_INTEGRATION_URL is not configured for integration tests.",
)


@pytest_asyncio.fixture
async def session():
    assert POSTGRES_INTEGRATION_URL is not None
    engine = create_async_engine(POSTGRES_INTEGRATION_URL, echo=False)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    maker = async_sessionmaker(engine, expire_on_commit=False)
    async with maker() as db:
        yield db
        await db.rollback()
    await engine.dispose()


async def _sect(session: AsyncSession) -> SectORM:
    suffix = uuid.uuid4().hex[:10]
    now = datetime.now(UTC)
    player = PlayerORM(
        id=uuid.uuid4(),
        username=f"legend{suffix}",
        email=f"legend{suffix}@example.com",
        created_at=now,
        last_active_at=now,
    )
    session.add(player)
    await session.flush()
    sect = SectORM(
        id=uuid.uuid4(),
        player_id=player.id,
        name=f"Legendary History Sect {suffix}",
        tier=SectTier.MORTAL,
        qi_last_updated=now,
        created_at=now,
    )
    session.add(sect)
    await session.flush()
    return sect


def _fact(
    concept: str,
    generation_id: uuid.UUID,
    evidence_kind: str,
    **fields,
) -> dict[str, object]:
    return {
        "concept": concept,
        "generation_id": str(generation_id),
        "evidence_kind": evidence_kind,
        "polarity": fields.pop("polarity", "supports"),
        **fields,
    }


@pytest.mark.asyncio
async def test_legendary_discovery_replays_from_multi_generation_history(
    session: AsyncSession,
):
    sect = await _sect(session)
    await session.commit()
    generation_ids = [uuid.uuid4() for _ in range(3)]
    source_ids: list[uuid.UUID] = []
    now = datetime.now(UTC)
    simulation_date = now.date()
    archive_id, record_id = uuid.uuid4(), uuid.uuid4()
    reader_id, record_source_event_id, run_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    record_payload = {
        "archive_record": {"archive_id": str(archive_id), "record_id": str(record_id)}
    }
    session.add(
        DailySimulationRunORM(
            id=run_id,
            sect_id=sect.id,
            simulation_date=simulation_date,
            run_key=f"{sect.id}:{simulation_date.isoformat()}:{run_id}",
            status="completed",
            deterministic_seed=1,
            committed_at=now,
            created_at=now,
            updated_at=now,
        )
    )
    session.add_all(
        [
            AgentORM(
                id=reader_id,
                sect_id=sect.id,
                name="Archive reader",
                cultivation_stage=CultivationStage.QI_CONDENSATION,
                qi_affinity=0.8,
                loyalty=0.8,
                traits=[],
                goals=[],
                created_at=now,
            ),
            EventORM(
                id=record_source_event_id,
                sect_id=sect.id,
                event_type=EventType.DISCOVERY,
                severity=0.5,
                context=record_payload,
                occurred_at=now,
                simulation_date=simulation_date,
            ),
            EventParticipantORM(
                event_id=record_source_event_id,
                agent_id=reader_id,
                role=EventParticipantRole.INITIATOR,
            ),
        ]
    )
    await session.flush()
    factory = async_sessionmaker(session.bind, expire_on_commit=False)
    await PostgresEventStore(factory, outbox=EventOutbox(factory)).append_many_in_session(
        session,
        [
            CanonicalDiscoveryEvent(
                meta=EventMetadata(
                    event_id=record_source_event_id,
                    stream_id=sect.id,
                    actor_id=reader_id,
                    sect_id=sect.id,
                    occurred_at=now,
                    simulation_date=simulation_date,
                ),
                payload=record_payload,
            )
        ],
    )
    await session.commit()

    for label, generation_id in zip(("old", "middle", "recent"), generation_ids, strict=True):
        source_id = uuid.uuid4()
        source_ids.append(source_id)
        session.add(
            EventORM(
                id=source_id,
                sect_id=sect.id,
                event_type=EventType.DISCOVERY,
                severity=0.7,
                context={
                    "system": "tradition",
                    "tradition_key": f"{label}_lineage",
                    "stage": "established",
                    "legendary_evidence": [_fact("rebirth", generation_id, "tradition")],
                },
                occurred_at=now,
                simulation_date=simulation_date,
            )
        )

    for generation_id in generation_ids[:2]:
        source_id = uuid.uuid4()
        source_ids.append(source_id)
        session.add(
            EventORM(
                id=source_id,
                sect_id=sect.id,
                event_type=EventType.DISCOVERY,
                severity=0.8,
                context={
                    "system": "sect_evolution",
                    "discovery_type": "tradition",
                    "stage": "established",
                    "is_drift": False,
                    "legendary_evidence": [_fact("rebirth", generation_id, "discovery")],
                },
                occurred_at=now,
                simulation_date=simulation_date,
            )
        )

    store = PostgresEventStore(factory, outbox=EventOutbox(factory))
    recorded_fire = await WorldHistoryService(factory, store).record_archive_fire(
        actor_id=sect.player_id,
        sect_id=sect.id,
        idempotency_key=f"legendary-scar-{uuid.uuid4()}",
        archive_id=archive_id,
        region_id=uuid.uuid4(),
        site_id=None,
        occurred_at=now,
        simulation_date=simulation_date,
        destruction_level=DestructionLevel.PARTIAL,
        records_lost=3,
        records_recovered=0,
        knowledge_loss_profile=KnowledgeLossProfile(discoveries_lost=(record_id,)),
        record_source_event_id=record_source_event_id,
        historical_generation_id=generation_ids[2],
    )
    scar_event_id = recorded_fire.impact_event_id
    source_ids.append(scar_event_id)

    counter_id = uuid.uuid4()
    session.add(
        EventORM(
            id=counter_id,
            sect_id=sect.id,
            event_type=EventType.CONFLICT,
            severity=0.4,
            context={
                "system": "historical_testimony",
                "legendary_evidence": [
                    _fact(
                        "rebirth",
                        generation_ids[1],
                        "counter_evidence",
                        polarity="contradicts",
                        counterevidence_basis="recorded_continuity",
                    )
                ],
            },
            occurred_at=now,
            simulation_date=simulation_date,
        )
    )
    source_ids.append(counter_id)
    await session.commit()
    service = LegendaryDiscoveryService(session)
    first = await service.evaluate_history(sect_id=sect.id, source_event_ids=tuple(source_ids))
    await session.commit()
    replay = await service.evaluate_history(
        sect_id=sect.id,
        source_event_ids=tuple(reversed(source_ids)),
    )
    await session.commit()

    assert first == replay
    assert len(first) == 1
    evaluation = first[0]
    assert evaluation.concept is LegendaryConcept.REBIRTH
    assert evaluation.status is LegendaryStatus.EMERGENT
    assert len(evaluation.generation_ids) == 3
    assert len(evaluation.tradition_generation_ids) == 3
    assert len(evaluation.discovery_generation_ids) == 2
    assert evaluation.scar_source_event_ids == (scar_event_id,)
    assert evaluation.counter_source_event_ids == (counter_id,)
    assert evaluation.tradeoff is not None

    discovery_id = uuid.uuid5(sect.id, "legendary-discovery-v1:rebirth")
    assert (
        await session.scalar(
            select(func.count())
            .select_from(LegendaryDiscoveryORM)
            .where(
                LegendaryDiscoveryORM.id == discovery_id,
                LegendaryDiscoveryORM.status == "emergent",
            )
        )
        == 1
    )
    assert await session.scalar(
        select(func.count())
        .select_from(LegendaryEvidenceORM)
        .where(
            LegendaryEvidenceORM.legendary_discovery_id == discovery_id,
        )
    ) == len(evaluation.evidence)
    assert (
        await session.scalar(
            select(func.count())
            .select_from(LegendaryEvaluationORM)
            .where(
                LegendaryEvaluationORM.event_id == evaluation.id,
            )
        )
        == 1
    )
    assert (
        await session.scalar(
            select(func.count())
            .select_from(EventOutboxORM)
            .where(
                EventOutboxORM.event_id == evaluation.id,
            )
        )
        == 1
    )


@pytest.mark.asyncio
async def test_missing_generation_or_counterevidence_stays_insufficient(session: AsyncSession):
    sect = await _sect(session)
    await session.commit()
    generation = uuid.uuid4()
    now = datetime.now(UTC)
    source_ids = []
    for kind, system in (
        ("tradition", "tradition"),
        ("discovery", "sect_evolution"),
    ):
        event_id = uuid.uuid4()
        source_ids.append(event_id)
        session.add(
            EventORM(
                id=event_id,
                sect_id=sect.id,
                event_type=EventType.DISCOVERY,
                severity=0.5,
                context={
                    "system": system,
                    "stage": "established",
                    "discovery_type": "tradition",
                    "legendary_evidence": [_fact("fate", generation, kind)],
                },
                occurred_at=now,
                simulation_date=now.date(),
            )
        )
    await session.commit()

    result = await LegendaryDiscoveryService(session).evaluate_history(
        sect_id=sect.id,
        source_event_ids=tuple(source_ids),
    )

    assert result[0].status is LegendaryStatus.INSUFFICIENT
    assert result[0].tradeoff is None
