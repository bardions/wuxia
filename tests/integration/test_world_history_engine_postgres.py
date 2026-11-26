"""PostgreSQL lifecycle test for canonical evidence to future-generation history."""

from __future__ import annotations

import asyncio
import copy
import json
import os
import sys
import uuid
from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import wuxia.infrastructure.database.orm  # noqa: F401
from wuxia.application.world_history_engine import WorldHistoryEngine
from wuxia.application.world_history_service import WorldHistoryService
from wuxia.domain.agents.models import CultivationStage
from wuxia.domain.discoveries.legendary import LegendaryStatus
from wuxia.domain.event_sourcing.events import (
    CanonicalDiscoveryEvent,
    DiscoveryFragmentRecordedEvent,
    EventKind,
    EventMetadata,
    LegendaryDiscoveryEvaluatedEvent,
    LostDiscoveryTransitionEvent,
    SiteCreatedEvent,
)
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.domain.history.engine import (
    HistoryEvidence,
    HistoryEvidenceKind,
    HistoryPolarity,
    tradition_history_entity_id,
)
from wuxia.domain.sect.models import SectTier
from wuxia.domain.sites.source_predicates import DestructionLevel, KnowledgeLossProfile
from wuxia.infrastructure.database.base import Base
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.historical_sites import HistoricalSiteORM
from wuxia.infrastructure.database.orm.legendary_discoveries import LegendaryDiscoveryORM
from wuxia.infrastructure.database.orm.lost_discoveries import (
    DiscoveryFragmentORM,
    DiscoveryTransitionORM,
    LostDiscoveryORM,
)
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM, WorldEventORM
from wuxia.infrastructure.database.orm.world_history import (
    FutureGenerationImpactORM,
    WorldHistoryEvidenceORM,
    WorldHistoryLegacyORM,
)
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
    suffix = uuid.uuid4().hex[:8]
    now = datetime.now(UTC)
    player = PlayerORM(
        id=uuid.uuid4(),
        username=f"history{suffix}",
        email=f"history{suffix}@example.com",
        created_at=now,
        last_active_at=now,
    )
    session.add(player)
    await session.flush()
    sect = SectORM(
        id=uuid.uuid4(),
        player_id=player.id,
        name=f"History Sect {suffix}",
        tier=SectTier.MORTAL,
        qi_last_updated=now,
        created_at=now,
    )
    session.add(sect)
    await session.flush()
    return sect


def _meta(event_id: uuid.UUID, sect: SectORM, now: datetime) -> EventMetadata:
    return EventMetadata(
        event_id=event_id,
        stream_id=sect.id,
        actor_id=sect.player_id,
        sect_id=sect.id,
        occurred_at=now,
    )


def _history_fact(
    entity_id: uuid.UUID,
    generation_id: uuid.UUID,
    evidence_kind: str,
    *,
    polarity: str = "supports",
) -> dict[str, str | int]:
    return {
        "entity_id": str(entity_id),
        "generation_id": str(generation_id),
        "evidence_kind": evidence_kind,
        "polarity": polarity,
        "weight": 1,
    }


async def _record_counter_evidence(
    session: AsyncSession, sect: SectORM, generation_id: uuid.UUID
) -> tuple[uuid.UUID, uuid.UUID]:
    now = datetime.now(UTC)
    source_id, entity_id = uuid.uuid4(), uuid.uuid4()
    session.add(
        EventORM(
            id=source_id,
            sect_id=sect.id,
            event_type=EventType.DISCOVERY,
            severity=0.5,
            occurred_at=now,
            simulation_date=now.date(),
            context={
                "world_history_evidence": [
                    _history_fact(
                        entity_id, generation_id, "counter_evidence", polarity="contradicts"
                    )
                ],
                "history_counter_evidence": {
                    "entity_id": str(entity_id),
                    "basis_key": "documented_counter_record",
                },
            },
        )
    )
    await session.flush()
    await WorldHistoryEngine(session).record_evidence(
        sect_id=sect.id,
        source_event_id=source_id,
        entity_id=entity_id,
        generation_id=generation_id,
        evidence_kind=HistoryEvidenceKind.COUNTER_EVIDENCE,
        polarity=HistoryPolarity.CONTRADICTS,
    )
    return source_id, entity_id


@pytest.mark.asyncio
async def test_generation_opening_rejects_mixed_supported_and_unknown_lineage(
    session: AsyncSession,
) -> None:
    sect = await _sect(session)
    supported, unsupported, target = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    await _record_counter_evidence(session, sect, supported)

    with pytest.raises(ValueError, match="every ancestor"):
        await WorldHistoryEngine(session).open_generation(
            sect_id=sect.id,
            actor_id=sect.player_id,
            generation_id=target,
            source_generation_ids=(supported, unsupported),
            occurred_at=datetime.now(UTC),
        )


@pytest.mark.asyncio
async def test_lineage_readiness_rejects_orphaned_mis_scoped_stale_and_mismatched_evidence(
    session: AsyncSession,
) -> None:
    sect, foreign_sect = await _sect(session), await _sect(session)
    orphaned, mis_scoped, stale, mismatched = (uuid.uuid4() for _ in range(4))
    now = datetime.now(UTC)

    missing_source_id, missing_entity_id = uuid.uuid4(), uuid.uuid4()
    missing_evidence = HistoryEvidence(
        source_event_id=missing_source_id,
        entity_id=missing_entity_id,
        generation_id=orphaned,
        evidence_kind=HistoryEvidenceKind.COUNTER_EVIDENCE,
        polarity=HistoryPolarity.CONTRADICTS,
    )
    session.add(
        WorldHistoryEvidenceORM(
            id=uuid.uuid4(),
            sect_id=sect.id,
            evidence_id=missing_evidence.evidence_id,
            source_event_id=missing_source_id,
            entity_id=missing_entity_id,
            generation_id=orphaned,
            evidence_kind=missing_evidence.evidence_kind.value,
            polarity=missing_evidence.polarity.value,
            weight=missing_evidence.weight,
            created_event_id=uuid.uuid5(
                missing_evidence.evidence_id, "world-history-evidence-recorded-v1"
            ),
            occurred_at=now,
            simulation_date=now.date(),
        )
    )

    await _record_counter_evidence(session, foreign_sect, mis_scoped)
    mis_scoped_row = await session.scalar(
        select(WorldHistoryEvidenceORM).where(
            WorldHistoryEvidenceORM.sect_id == foreign_sect.id,
            WorldHistoryEvidenceORM.generation_id == mis_scoped,
        )
    )
    assert mis_scoped_row is not None
    mis_scoped_row.sect_id = sect.id

    await _record_counter_evidence(session, sect, stale)
    stale_row = await session.scalar(
        select(WorldHistoryEvidenceORM).where(
            WorldHistoryEvidenceORM.sect_id == sect.id,
            WorldHistoryEvidenceORM.generation_id == stale,
        )
    )
    assert stale_row is not None
    assert stale_row.simulation_date is not None
    stale_row.simulation_date = stale_row.simulation_date + timedelta(days=1)

    mismatched_source_id, _ = await _record_counter_evidence(session, sect, mismatched)
    mismatched_source = await session.get(EventORM, mismatched_source_id)
    assert mismatched_source is not None
    mismatched_context = dict(mismatched_source.context)
    mismatched_declaration = dict(mismatched_context["world_history_evidence"][0])
    mismatched_declaration["weight"] = 2
    mismatched_context["world_history_evidence"] = [mismatched_declaration]
    mismatched_source.context = mismatched_context
    await session.flush()

    engine = WorldHistoryEngine(session)
    candidate_generations = (orphaned, mis_scoped, stale, mismatched)
    readiness = await engine.inspect_generation_lineage(
        sect_id=sect.id,
        actor_id=sect.player_id,
        generation_id=uuid.uuid4(),
        source_generation_ids=candidate_generations,
    )
    assert readiness.supported == ()
    assert readiness.unavailable == ()
    assert set(readiness.rejected) == set(candidate_generations)

    for generation_id in candidate_generations:
        with pytest.raises(ValueError, match="every ancestor"):
            await engine.open_generation(
                sect_id=sect.id,
                actor_id=sect.player_id,
                generation_id=uuid.uuid4(),
                source_generation_ids=(generation_id,),
                occurred_at=now,
            )
    with pytest.raises(ValueError, match="every ancestor"):
        await engine.project_generation(
            sect_id=sect.id,
            generation_id=uuid.uuid4(),
            source_generation_ids=(orphaned,),
        )


@pytest.mark.asyncio
async def test_generation_projection_uses_only_canonically_validated_evidence(
    session: AsyncSession,
) -> None:
    sect = await _sect(session)
    source_generation, target_generation = uuid.uuid4(), uuid.uuid4()
    _, supported_entity_id = await _record_counter_evidence(
        session, sect, source_generation
    )
    orphaned_source_id, orphaned_entity_id = uuid.uuid4(), uuid.uuid4()
    orphaned_evidence = HistoryEvidence(
        source_event_id=orphaned_source_id,
        entity_id=orphaned_entity_id,
        generation_id=source_generation,
        evidence_kind=HistoryEvidenceKind.COUNTER_EVIDENCE,
        polarity=HistoryPolarity.CONTRADICTS,
    )
    now = datetime.now(UTC)
    session.add(
        WorldHistoryEvidenceORM(
            id=uuid.uuid4(),
            sect_id=sect.id,
            evidence_id=orphaned_evidence.evidence_id,
            source_event_id=orphaned_source_id,
            entity_id=orphaned_entity_id,
            generation_id=source_generation,
            evidence_kind=orphaned_evidence.evidence_kind.value,
            polarity=orphaned_evidence.polarity.value,
            weight=orphaned_evidence.weight,
            created_event_id=uuid.uuid5(
                orphaned_evidence.evidence_id, "world-history-evidence-recorded-v1"
            ),
            occurred_at=now,
            simulation_date=now.date(),
        )
    )
    await session.flush()

    legacy, _ = await WorldHistoryEngine(session).open_generation(
        sect_id=sect.id,
        actor_id=sect.player_id,
        generation_id=target_generation,
        source_generation_ids=(source_generation,),
        occurred_at=now,
    )

    assert legacy.counter_evidence == (supported_entity_id,)
    assert orphaned_entity_id not in legacy.counter_evidence


@pytest.mark.asyncio
async def test_lineage_readiness_rejects_undated_foreign_and_self_sources(
    session: AsyncSession,
) -> None:
    sect, foreign_sect = await _sect(session), await _sect(session)
    supported, undated, foreign, missing, target = (uuid.uuid4() for _ in range(5))
    await _record_counter_evidence(session, sect, supported)
    await _record_counter_evidence(session, sect, undated)
    await _record_counter_evidence(session, foreign_sect, foreign)
    undated_row = await session.scalar(
        select(WorldHistoryEvidenceORM).where(
            WorldHistoryEvidenceORM.sect_id == sect.id,
            WorldHistoryEvidenceORM.generation_id == undated,
        )
    )
    assert undated_row is not None
    undated_row.simulation_date = None
    await session.flush()
    engine = WorldHistoryEngine(session)
    readiness = await engine.inspect_generation_lineage(
        sect_id=sect.id,
        actor_id=sect.player_id,
        generation_id=target,
        source_generation_ids=(supported, undated, foreign, missing, target, supported),
    )
    assert readiness.supported == (supported,)
    assert set(readiness.unavailable) == {foreign, missing}
    assert set(readiness.rejected) == {undated, target}
    supported_date = await session.scalar(
        select(WorldHistoryEvidenceORM.simulation_date).where(
            WorldHistoryEvidenceORM.sect_id == sect.id,
            WorldHistoryEvidenceORM.generation_id == supported,
        )
    )
    assert readiness.latest_simulation_date == supported_date
    with pytest.raises(PermissionError):
        await engine.inspect_generation_lineage(
            sect_id=sect.id,
            actor_id=foreign_sect.player_id,
            generation_id=target,
            source_generation_ids=(supported,),
        )

    before_events = await session.scalar(
        select(func.count()).select_from(WorldEventORM).where(WorldEventORM.sect_id == sect.id)
    )
    before_outbox = await session.scalar(
        select(func.count()).select_from(EventOutboxORM).join(
            WorldEventORM, EventOutboxORM.event_id == WorldEventORM.event_id
        ).where(WorldEventORM.sect_id == sect.id)
    )
    for lineage in ((), (target,), (missing,), (supported, undated), (supported, foreign)):
        with pytest.raises(ValueError):
            await engine.open_generation(
                sect_id=sect.id,
                actor_id=sect.player_id,
                generation_id=target,
                source_generation_ids=lineage,
                occurred_at=datetime.now(UTC),
            )
    with pytest.raises(PermissionError):
        await engine.open_generation(
            sect_id=sect.id,
            actor_id=foreign_sect.player_id,
            generation_id=target,
            source_generation_ids=(supported,),
            occurred_at=datetime.now(UTC),
        )
    with pytest.raises(ValueError, match="every ancestor"):
        await engine.project_generation(
            sect_id=sect.id,
            generation_id=target,
            source_generation_ids=(supported, missing),
        )
    with pytest.raises(ValueError, match="itself"):
        await engine.project_generation(
            sect_id=sect.id, generation_id=target, source_generation_ids=(supported, target)
        )
    assert await session.scalar(
        select(func.count()).select_from(WorldEventORM).where(WorldEventORM.sect_id == sect.id)
    ) == before_events
    assert await session.scalar(
        select(func.count()).select_from(EventOutboxORM).join(
            WorldEventORM, EventOutboxORM.event_id == WorldEventORM.event_id
        ).where(WorldEventORM.sect_id == sect.id)
    ) == before_outbox
    for model in (WorldHistoryLegacyORM, FutureGenerationImpactORM):
        assert await session.scalar(
            select(func.count()).select_from(model).where(
                model.sect_id == sect.id, model.generation_id == target
            )
        ) == 0


@pytest.mark.asyncio
async def test_generation_opening_rolls_back_retries_and_preserves_gameplay(
    session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    sect = await _sect(session)
    agent = AgentORM(
        id=uuid.uuid4(),
        sect_id=sect.id,
        name="History witness",
        cultivation_stage=CultivationStage.QI_CONDENSATION,
        qi_affinity=0.8,
        loyalty=0.8,
        traits=[],
        goals=[],
        created_at=datetime.now(UTC),
    )
    session.add(agent)
    source, target = uuid.uuid4(), uuid.uuid4()
    await _record_counter_evidence(session, sect, source)
    await session.flush()
    sect_id, owner_id, agent_id = sect.id, sect.player_id, agent.id
    before_gameplay = (
        sect.player_id, sect.qi_current, sect.qi_lifetime_total, sect.momentum_current,
        sect.momentum_cap, sect.tier, sect.specialization, sect.specialization_tier,
        copy.deepcopy(sect.evolution_mastery_states),
        copy.deepcopy(sect.evolution_identity_summary),
        agent.sect_id, agent.cultivation_stage, copy.deepcopy(agent.traits),
        copy.deepcopy(agent.goals),
    )
    engine = WorldHistoryEngine(session)
    original_persist = engine._persist_projection
    before_counts = (
        await session.scalar(
            select(func.count()).select_from(WorldEventORM).where(WorldEventORM.sect_id == sect_id)
        ),
        await session.scalar(
            select(func.count()).select_from(EventORM).where(EventORM.sect_id == sect_id)
        ),
        await session.scalar(
            select(func.count()).select_from(EventOutboxORM).join(
                WorldEventORM, EventOutboxORM.event_id == WorldEventORM.event_id
            ).where(WorldEventORM.sect_id == sect_id)
        ),
    )

    async def fail_after_projection(**kwargs):
        await original_persist(**kwargs)
        raise RuntimeError("injected projection failure")

    monkeypatch.setattr(engine, "_persist_projection", fail_after_projection)
    with pytest.raises(RuntimeError, match="injected"):
        async with session.begin_nested():
            await engine.open_generation(
                sect_id=sect_id, actor_id=owner_id, generation_id=target,
                source_generation_ids=(source,), occurred_at=datetime.now(UTC),
            )
    opening_id = uuid.uuid5(target, f"world-generation-opened-v1:{sect_id}")
    assert await session.scalar(
        select(WorldEventORM.event_id).where(WorldEventORM.event_id == opening_id)
    ) is None
    assert await session.scalar(
        select(EventOutboxORM.event_id).where(EventOutboxORM.event_id == opening_id)
    ) is None
    for model in (WorldHistoryLegacyORM, FutureGenerationImpactORM):
        assert await session.scalar(
            select(func.count()).select_from(model).where(
                model.sect_id == sect_id, model.generation_id == target
            )
        ) == 0
    assert before_counts == (
        await session.scalar(
            select(func.count()).select_from(WorldEventORM).where(WorldEventORM.sect_id == sect_id)
        ),
        await session.scalar(
            select(func.count()).select_from(EventORM).where(EventORM.sect_id == sect_id)
        ),
        await session.scalar(
            select(func.count()).select_from(EventOutboxORM).join(
                WorldEventORM, EventOutboxORM.event_id == WorldEventORM.event_id
            ).where(WorldEventORM.sect_id == sect_id)
        ),
    )

    monkeypatch.setattr(engine, "_persist_projection", original_persist)
    now = datetime.now(UTC)
    legacy, impact = await engine.open_generation(
        sect_id=sect_id, actor_id=owner_id, generation_id=target,
        source_generation_ids=(source,), occurred_at=now,
    )
    replay = await engine.open_generation(
        sect_id=sect_id, actor_id=owner_id, generation_id=target,
        source_generation_ids=(source, source), occurred_at=now,
    )
    assert replay == (legacy, impact)
    for model in (WorldHistoryLegacyORM, FutureGenerationImpactORM):
        assert await session.scalar(
            select(func.count()).select_from(model).where(
                model.sect_id == sect_id, model.generation_id == target
            )
        ) == 1
    assert await session.scalar(
        select(func.count()).select_from(WorldEventORM).where(WorldEventORM.event_id == opening_id)
    ) == 1
    assert await session.scalar(
        select(func.count()).select_from(EventOutboxORM).where(
            EventOutboxORM.event_id == opening_id
        )
    ) == 1
    for kind in (
        EventKind.WORLD_HISTORY_LEGACY_PROJECTED,
        EventKind.WORLD_HISTORY_IMPACT_PROJECTED,
    ):
        assert await session.scalar(
            select(func.count()).select_from(EventOutboxORM).join(
                WorldEventORM, EventOutboxORM.event_id == WorldEventORM.event_id
            ).where(WorldEventORM.sect_id == sect_id, WorldEventORM.kind == kind.value)
        ) == 1
    sect = await session.get(SectORM, sect_id)
    agent = await session.get(AgentORM, agent_id)
    assert sect is not None and agent is not None
    await session.refresh(sect)
    await session.refresh(agent)
    assert before_gameplay == (
        sect.player_id, sect.qi_current, sect.qi_lifetime_total, sect.momentum_current,
        sect.momentum_cap, sect.tier, sect.specialization, sect.specialization_tier,
        sect.evolution_mastery_states, sect.evolution_identity_summary,
        agent.sect_id, agent.cultivation_stage, agent.traits, agent.goals,
    )


@pytest.mark.asyncio
async def test_read_only_lineage_report_uses_explicit_owner_scoped_sources(
    session: AsyncSession,
) -> None:
    sect, foreign_sect = await _sect(session), await _sect(session)
    supported, foreign, target = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    await _record_counter_evidence(session, sect, supported)
    await _record_counter_evidence(session, foreign_sect, foreign)
    await session.commit()
    before = await session.scalar(select(func.count()).select_from(WorldEventORM))
    assert POSTGRES_INTEGRATION_URL is not None
    environment = {
        **os.environ,
        "WORLD_HISTORY_READONLY_URL": POSTGRES_INTEGRATION_URL,
    }
    process = await asyncio.create_subprocess_exec(
        sys.executable, "scripts/report_world_history_lineage.py",
        "--sect-id", str(sect.id),
        "--actor-id", str(sect.player_id),
        "--generation-id", str(target),
        "--ancestor-id", str(supported),
        "--ancestor-id", str(foreign),
        "--ancestor-id", str(target),
        env=environment,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await process.communicate()
    assert process.returncode == 0, stderr.decode()
    result = json.loads(stdout)
    assert result["supported"] == [str(supported)]
    assert result["unavailable"] == [str(foreign)]
    assert result["rejected"] == [str(target)]
    assert result["latest_simulation_date"] is not None
    assert await session.scalar(select(func.count()).select_from(WorldEventORM)) == before


@pytest.mark.asyncio
async def test_world_history_reduces_assets_and_projects_future_generation_with_replay(
    session: AsyncSession,
):
    sect = await _sect(session)
    now = datetime.now(UTC)
    generations = (uuid.uuid4(), uuid.uuid4(), uuid.uuid4())
    future_generation = uuid.uuid4()
    site_id, archive_id = uuid.uuid4(), uuid.uuid4()
    simulation_date = now.date()
    record_id, reader_id, record_source_event_id, run_id = (
        uuid.uuid4(), uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    )
    discovery_id, fragment_id, legendary_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    source_ids: dict[str, uuid.UUID] = {}
    factory = async_sessionmaker(session.bind, expire_on_commit=False)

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

    site_origin_id = uuid.uuid4()
    session.add(
        HistoricalSiteORM(
            id=site_id,
            source_event_id=site_origin_id,
            site_kind="archive_ruin",
            origin_family="disaster",
            source_subject_id=archive_id,
            region_id=uuid.uuid4(),
            origin_sect_id=sect.id,
            visibility_scope="private",
            lifecycle_state="ruined",
            version=1,
            created_at=now,
        )
    )
    await session.commit()

    site_event_id = uuid.uuid4()
    source_ids["site"] = site_event_id
    await PostgresEventStore(factory, outbox=EventOutbox(factory)).append(
        SiteCreatedEvent(
            meta=_meta(site_event_id, sect, now),
            payload={
                "site_id": str(site_id),
                "site_kind": "archive_ruin",
                "world_history_evidence": [_history_fact(site_id, generations[0], "site")],
            },
        )
    )

    fire = await WorldHistoryService(
        factory,
        PostgresEventStore(factory, outbox=EventOutbox(factory)),
    ).record_archive_fire(
        actor_id=sect.player_id,
        sect_id=sect.id,
        idempotency_key=f"history-scar-{uuid.uuid4()}",
        archive_id=archive_id,
        region_id=uuid.uuid4(),
        site_id=None,
        occurred_at=now,
        simulation_date=simulation_date,
        destruction_level=DestructionLevel.PARTIAL,
        records_lost=4,
        records_recovered=0,
        knowledge_loss_profile=KnowledgeLossProfile(discoveries_lost=(record_id,)),
        record_source_event_id=record_source_event_id,
        historical_generation_id=generations[0],
    )
    scar_event_id = fire.impact_event_id
    source_ids["scar"] = scar_event_id

    lost_source_id = uuid.uuid4()
    session.add(
        LostDiscoveryORM(
            id=discovery_id,
            sect_id=sect.id,
            discovery_key=f"rediscovery-{uuid.uuid4()}",
            discovery_kind="archive_record",
            source_event_id=lost_source_id,
            lifecycle_state="fragmented",
            version=1,
            created_at=now,
            updated_at=now,
        )
    )
    await session.commit()
    fragment_event_id = uuid.uuid4()
    source_ids["fragment"] = fragment_event_id
    await PostgresEventStore(factory, outbox=EventOutbox(factory)).append(
        DiscoveryFragmentRecordedEvent(
            meta=_meta(fragment_event_id, sect, now),
            payload={
                "discovery_lifecycle": {"discovery_id": str(discovery_id)},
                "world_history_evidence": [_history_fact(fragment_id, generations[1], "fragment")],
            },
        )
    )
    session.add(
        DiscoveryFragmentORM(
            id=fragment_id,
            discovery_id=discovery_id,
            source_event_id=fragment_event_id,
            fragment_key="inscription-a",
            fragment_kind="inscription",
            content_digest="a" * 64,
            created_at=now,
        )
    )
    await session.commit()

    rediscovery_event_id = uuid.uuid4()
    source_ids["rediscovery"] = rediscovery_event_id
    await PostgresEventStore(factory, outbox=EventOutbox(factory)).append(
        LostDiscoveryTransitionEvent(
            meta=_meta(rediscovery_event_id, sect, now),
            payload={
                "discovery_id": str(discovery_id),
                "to_state": "rediscovered",
                "world_history_evidence": [
                    _history_fact(discovery_id, generations[1], "rediscovery")
                ],
            },
        )
    )
    session.add(
        DiscoveryTransitionORM(
            id=uuid.uuid5(
                rediscovery_event_id, f"discovery-transition-v1:{discovery_id}:rediscovered"
            ),
            discovery_id=discovery_id,
            source_event_id=rediscovery_event_id,
            from_state="fragmented",
            to_state="rediscovered",
            version=2,
            occurred_at=now,
        )
    )

    legendary_event_id = uuid.uuid4()
    source_ids["legend"] = legendary_event_id
    session.add(
        LegendaryDiscoveryORM(
            id=legendary_id,
            sect_id=sect.id,
            concept="rebirth",
            status=LegendaryStatus.EMERGENT.value,
            evaluation_event_id=legendary_event_id,
            generation_ids=[str(generations[0])],
            advantage_key="restore_records",
            vulnerability_key="counterevidence",
            updated_at=now,
        )
    )
    await session.flush()
    await PostgresEventStore(factory, outbox=EventOutbox(factory)).append(
        LegendaryDiscoveryEvaluatedEvent(
            meta=_meta(legendary_event_id, sect, now),
            payload={
                "legendary_discovery_id": str(legendary_id),
                "status": "emergent",
                "world_history_evidence": [_history_fact(legendary_id, generations[2], "legend")],
            },
        )
    )

    tradition_event_id = uuid.uuid4()
    source_ids["tradition"] = tradition_event_id
    session.add(
        EventORM(
            id=tradition_event_id,
            sect_id=sect.id,
            event_type=EventType.DISCOVERY,
            severity=0.6,
            context={
                "system": "tradition",
                "tradition_key": "keeper_lineage",
                "stage": "established",
                "world_history_evidence": [
                    _history_fact(
                        tradition_history_entity_id(sect.id, "keeper_lineage"),
                        generations[2],
                        "tradition",
                    )
                ],
            },
            occurred_at=now,
            simulation_date=simulation_date,
        )
    )
    counter_event_id = uuid.uuid4()
    source_ids["counter"] = counter_event_id
    session.add(
        EventORM(
            id=counter_event_id,
            sect_id=sect.id,
            event_type=EventType.CONFLICT,
            severity=0.4,
            context={
                "history_counter_evidence": {
                    "entity_id": str(legendary_id),
                    "basis_key": "contradictory_archive_record",
                },
                "world_history_evidence": [
                    _history_fact(
                        legendary_id,
                        generations[2],
                        "counter_evidence",
                        polarity="contradicts",
                    )
                ],
            },
            occurred_at=now,
            simulation_date=simulation_date,
        )
    )
    await session.commit()

    engine = WorldHistoryEngine(session)
    evidence_rows = (
        (
            HistoryEvidenceKind.SITE,
            "site",
            site_event_id,
            site_id,
            generations[0],
            HistoryPolarity.SUPPORTS,
        ),
        (
            HistoryEvidenceKind.SCAR,
            "scar",
            scar_event_id,
            archive_id,
            generations[0],
            HistoryPolarity.SUPPORTS,
        ),
        (
            HistoryEvidenceKind.FRAGMENT,
            "fragment",
            fragment_event_id,
            fragment_id,
            generations[1],
            HistoryPolarity.SUPPORTS,
        ),
        (
            HistoryEvidenceKind.REDISCOVERY,
            "rediscovery",
            rediscovery_event_id,
            discovery_id,
            generations[1],
            HistoryPolarity.SUPPORTS,
        ),
        (
            HistoryEvidenceKind.LEGEND,
            "legend",
            legendary_event_id,
            legendary_id,
            generations[2],
            HistoryPolarity.SUPPORTS,
        ),
        (
            HistoryEvidenceKind.TRADITION,
            "tradition",
            tradition_event_id,
            tradition_history_entity_id(sect.id, "keeper_lineage"),
            generations[2],
            HistoryPolarity.SUPPORTS,
        ),
        (
            HistoryEvidenceKind.COUNTER_EVIDENCE,
            "counter",
            counter_event_id,
            legendary_id,
            generations[2],
            HistoryPolarity.CONTRADICTS,
        ),
    )
    for kind, _name, source_id, entity_id, source_generation, polarity in evidence_rows:
        evidence = await engine.record_evidence(
            sect_id=sect.id,
            source_event_id=source_id,
            entity_id=entity_id,
            generation_id=source_generation,
            evidence_kind=kind,
            polarity=polarity,
        )
        assert (
            await engine.record_evidence(
                sect_id=sect.id,
                source_event_id=source_id,
                entity_id=entity_id,
                generation_id=source_generation,
                evidence_kind=kind,
                polarity=polarity,
            )
            == evidence
        )
    await session.commit()

    gameplay_state_before_open = (
        sect.qi_current,
        sect.momentum_current,
        copy.deepcopy(sect.evolution_mastery_states),
        copy.deepcopy(sect.evolution_identity_summary),
    )
    legacy, impact = await engine.open_generation(
        sect_id=sect.id,
        actor_id=sect.player_id,
        generation_id=future_generation,
        source_generation_ids=generations,
        occurred_at=now,
    )
    await session.commit()
    replay_legacy, replay_impact = await engine.open_generation(
        sect_id=sect.id,
        actor_id=sect.player_id,
        generation_id=future_generation,
        source_generation_ids=tuple(reversed(generations)),
        occurred_at=now,
    )
    await session.commit()

    await session.refresh(sect)
    assert legacy == replay_legacy
    assert impact == replay_impact
    assert gameplay_state_before_open == (
        sect.qi_current,
        sect.momentum_current,
        sect.evolution_mastery_states,
        sect.evolution_identity_summary,
    )
    assert site_id in legacy.sites
    assert archive_id in legacy.scars
    assert fragment_id in legacy.fragments
    assert legendary_id in legacy.legends
    assert discovery_id in legacy.rediscoveries
    assert legacy.has_independent_counter_evidence is True
    assert impact.generation_id == future_generation
    assert impact.available_options
    assert impact.vulnerabilities
    assert await session.scalar(
        select(func.count())
        .select_from(WorldHistoryEvidenceORM)
        .where(
            WorldHistoryEvidenceORM.sect_id == sect.id,
        )
    ) == len(evidence_rows)
    assert (
        await session.scalar(
            select(func.count())
            .select_from(WorldHistoryLegacyORM)
            .where(
                WorldHistoryLegacyORM.sect_id == sect.id,
                WorldHistoryLegacyORM.generation_id == future_generation,
            )
        )
        == 1
    )
    assert (
        await session.scalar(
            select(func.count())
            .select_from(FutureGenerationImpactORM)
            .where(
                FutureGenerationImpactORM.sect_id == sect.id,
                FutureGenerationImpactORM.generation_id == future_generation,
            )
        )
        == 1
    )
