"""Real Postgres checks for historical site idempotency, visibility, and owner scope."""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import sys
import uuid
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import pytest_asyncio
from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import wuxia.infrastructure.database.orm  # noqa: F401
from wuxia.application.agent_development_service import record_expedition_discovery_growth
from wuxia.application.auth_service import AuthService
from wuxia.application.chronicle_service import ChronicleService
from wuxia.application.expedition_resolution_service import ExpeditionResolutionService
from wuxia.application.exploration_route_traversal_service import resolve_due_route_traversals
from wuxia.application.historical_site_projection import (
    process_pending_archive_fire_projections,
    process_pending_site_origin_projections,
)
from wuxia.application.simulation_service import DailySimulationScheduler, DailySimulationWorker
from wuxia.application.site_origin_producer import SiteOriginEventProducer
from wuxia.application.worker_plane import WorkerPlane, WorkerPlaneConfig
from wuxia.application.world_history_service import WorldHistoryService
from wuxia.domain.agents.character_development import (
    DISCOVERY_EXPEDITION_RULESET_VERSION,
    EXPLORATION_ROUTE_RULESET_VERSION,
    PERCEPTION_ROUTE_DETECTION_RULESET_VERSION,
)
from wuxia.domain.agents.models import CultivationStage
from wuxia.domain.event_sourcing.events import (
    ArchiveDestroyedEvent,
    CanonicalDiscoveryEvent,
    ConflictEvent,
    EventKind,
    EventMetadata,
    WorldDisasterOccurredEvent,
)
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.domain.sect.models import SectTier
from wuxia.domain.sites.lifecycle import SiteLifecycleState, SiteOriginFamily
from wuxia.domain.sites.source_predicates import (
    DestructionLevel,
    KnowledgeLossProfile,
    SiteArtifactProfile,
    SiteCandidate,
    SiteDangerTier,
    SiteKind,
    SiteResolutionProfile,
    VisibilityScope,
)
from wuxia.infrastructure.database.base import Base
from wuxia.infrastructure.database.expedition_submissions_repository import (
    record_expedition_submission,
)
from wuxia.infrastructure.database.historical_sites_repository import (
    list_sites_for_sect,
    record_site_candidate,
)
from wuxia.infrastructure.database.orm.agent_development import (
    AgentAttributeGrowthORM,
    AgentAttributeStateORM,
)
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.expedition_submissions import ExpeditionSubmissionORM
from wuxia.infrastructure.database.orm.exploration_routes import (
    AgentRouteFamiliarityORM,
    ExplorationRouteORM,
    RouteDetectionRecordORM,
)
from wuxia.infrastructure.database.orm.historical_sites import HistoricalSiteORM
from wuxia.infrastructure.database.orm.memories import MemoryORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.relationship_changes import RelationshipChangeORM
from wuxia.infrastructure.database.orm.sect_action_idempotency import SectActionIdempotencyORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.site_evolutions import SiteEvolutionORM
from wuxia.infrastructure.database.orm.story_issues import (
    StoryIssueThreadEventORM,
)
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM, WorldEventORM
from wuxia.infrastructure.event_sourcing.outbox import EventOutbox
from wuxia.infrastructure.event_sourcing.postgres_event_store import PostgresEventStore

POSTGRES_INTEGRATION_URL = os.getenv("POSTGRES_INTEGRATION_URL")

pytestmark = pytest.mark.skipif(
    not POSTGRES_INTEGRATION_URL,
    reason="POSTGRES_INTEGRATION_URL is not configured for integration tests.",
)


@pytest_asyncio.fixture(scope="function")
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


def _candidate(scope: VisibilityScope = VisibilityScope.PRIVATE) -> SiteCandidate:
    return SiteCandidate(
        source_event_id=uuid.uuid4(),
        site_kind=SiteKind.ARCHIVE_RUIN,
        source_subject_id=uuid.uuid4(),
        region_id=uuid.uuid4(),
        visibility_scope=scope,
    )


async def _sect(db: AsyncSession) -> SectORM:
    suffix = uuid.uuid4().hex[:8]
    player = PlayerORM(
        id=uuid.uuid4(),
        username=f"p{suffix}",
        email=f"{suffix}@example.com",
        created_at=datetime.now(UTC),
        last_active_at=datetime.now(UTC),
    )
    db.add(player)
    await db.flush()
    sect = SectORM(
        id=uuid.uuid4(),
        player_id=player.id,
        name=f"Sect {suffix}",
        tier=SectTier.MORTAL,
        qi_last_updated=datetime.now(UTC),
        created_at=datetime.now(UTC),
    )
    db.add(sect)
    await db.flush()
    return sect


async def _recovery_evidence_event(
    db: AsyncSession,
    *,
    sect_id: uuid.UUID,
    agent_id: uuid.UUID,
    discovery_input_value: int,
) -> uuid.UUID:
    event_id = uuid.uuid4()
    artifact_id = uuid.uuid4()
    occurred_at = datetime.now(UTC)
    db.add(
        EventORM(
            id=event_id,
            sect_id=sect_id,
            event_type=EventType.DISCOVERY,
            severity=0.7,
            context={
                "source": "expedition_artifact_recovery",
                "outcome": "successful_artifact_recovery",
                "artifact_ids": [str(artifact_id)],
                "recovery_contributor_agent_ids": [str(agent_id)],
                "recovery_agent_id": str(agent_id),
                "recovery_investigation": {
                    "agent_id": str(agent_id),
                    "status": "completed",
                    "evidence_artifact_ids": [str(artifact_id)],
                },
                "discovery_input_value": discovery_input_value,
                "discovery_ruleset_version": DISCOVERY_EXPEDITION_RULESET_VERSION,
            },
            occurred_at=occurred_at,
            simulation_date=occurred_at.date(),
        )
    )
    db.add(
        EventParticipantORM(
            event_id=event_id,
            agent_id=agent_id,
            role=EventParticipantRole.INITIATOR,
        )
    )
    await db.flush()
    return event_id


@pytest.mark.asyncio
async def test_sprint20_migration_preserves_populated_wisdom(
    sprint20_pre_migration_postgres_target: None,
):
    assert POSTGRES_INTEGRATION_URL is not None
    expected_database = os.getenv("POSTGRES_INTEGRATION_EXPECTED_DATABASE")
    expected_schema = os.getenv("POSTGRES_INTEGRATION_EXPECTED_SCHEMA")
    assert expected_database is not None
    assert expected_schema is not None

    engine = create_async_engine(POSTGRES_INTEGRATION_URL, echo=False)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with factory() as session:
            sect = await _sect(session)
            agent = AgentORM(
                id=uuid.uuid4(),
                sect_id=sect.id,
                name="Wisdom migration keeper",
                cultivation_stage=CultivationStage.CORE_FORMATION,
                qi_affinity=1.0,
                loyalty=0.8,
                traits=[],
                goals=[],
                created_at=datetime.now(UTC),
            )
            session.add(agent)
            await session.flush()
            session.add(
                AgentAttributeStateORM(
                    agent_id=agent.id,
                    attribute_key="wisdom",
                    current_value=5,
                )
            )
            await session.commit()
            agent_id = agent.id
        await engine.dispose()

        process = await asyncio.create_subprocess_exec(
            sys.executable,
            "-m",
            "alembic",
            "upgrade",
            "head",
            cwd=Path(__file__).resolve().parents[2],
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        assert await process.wait() == 0, "Alembic upgrade failed; command output is redacted."

        engine = create_async_engine(POSTGRES_INTEGRATION_URL, echo=False)
        async with engine.connect() as connection:
            database, schema, revision = (
                await connection.execute(
                    text(
                        """
                        SELECT current_database(), current_schema(),
                            (SELECT version_num FROM alembic_version)
                        """
                    )
                )
            ).one()
            assert (database, schema, revision) == (
                expected_database,
                expected_schema,
                "2026_12_21_0056",
            )
            assert (
                await connection.scalar(
                    select(AgentAttributeStateORM.current_value).where(
                        AgentAttributeStateORM.agent_id == agent_id,
                        AgentAttributeStateORM.attribute_key == "wisdom",
                    )
                )
                == 5
            )
            assert (
                await connection.scalar(
                    text(
                        """
                    SELECT constraint_name
                    FROM information_schema.table_constraints
                    WHERE table_schema = :schema
                        AND table_name = 'expedition_submissions'
                        AND constraint_name = 'fk_expedition_submissions_recovery_agent'
                        AND constraint_type = 'FOREIGN KEY'
                    """
                    ),
                    {"schema": expected_schema},
                )
                == "fk_expedition_submissions_recovery_agent"
            )
    finally:
        await engine.dispose()


async def _committed_run(db: AsyncSession, sect_id: uuid.UUID, simulation_date) -> None:
    committed_at = datetime.combine(simulation_date, datetime.min.time(), tzinfo=UTC)
    run_id = uuid.uuid4()
    db.add(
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
    await db.flush()


async def _record_archive_record_use(
    db: AsyncSession,
    *,
    sect: SectORM,
    archive_id: uuid.UUID,
    record_id: uuid.UUID,
    simulation_date,
    occurred_at: datetime,
) -> tuple[uuid.UUID, uuid.UUID]:
    person = AgentORM(
        id=uuid.uuid4(),
        sect_id=sect.id,
        name="Archive reader",
        cultivation_stage=CultivationStage.QI_CONDENSATION,
        qi_affinity=0.8,
        loyalty=0.8,
        traits=[],
        goals=[],
        created_at=occurred_at,
    )
    event_id = uuid.uuid4()
    payload = {
        "archive_record": {
            "archive_id": str(archive_id),
            "record_id": str(record_id),
        }
    }
    db.add(person)
    db.add(
        EventORM(
            id=event_id,
            sect_id=sect.id,
            event_type=EventType.DISCOVERY,
            severity=0.5,
            context=payload,
            occurred_at=occurred_at,
            simulation_date=simulation_date,
        )
    )
    db.add(
        EventParticipantORM(
            event_id=event_id,
            agent_id=person.id,
            role=EventParticipantRole.INITIATOR,
        )
    )
    await db.flush()
    await PostgresEventStore(
        lambda: db,
        outbox=EventOutbox(lambda: db),
    ).append_many_in_session(
        db,
        [
            CanonicalDiscoveryEvent(
                meta=EventMetadata(
                    event_id=event_id,
                    stream_id=sect.id,
                    actor_id=person.id,
                    sect_id=sect.id,
                    occurred_at=occurred_at,
                    simulation_date=simulation_date,
                ),
                payload=payload,
            )
        ],
    )
    await db.flush()
    return event_id, person.id


@pytest.mark.asyncio
async def test_replay_returns_same_row_and_inserts_once(session: AsyncSession):
    sect = await _sect(session)
    candidate = _candidate()
    first = await record_site_candidate(session, candidate, origin_sect_id=sect.id)
    second = await record_site_candidate(session, candidate, origin_sect_id=sect.id)
    assert first.id == second.id
    assert first.resolution_profile is None


@pytest.mark.asyncio
async def test_private_site_without_owner_is_rejected(session: AsyncSession):
    with pytest.raises(IntegrityError):
        await record_site_candidate(session, _candidate(), origin_sect_id=None)


@pytest.mark.asyncio
async def test_owner_scope_hides_other_sects_private_sites(session: AsyncSession):
    owner, other = await _sect(session), await _sect(session)
    private = await record_site_candidate(session, _candidate(), origin_sect_id=owner.id)
    public = await record_site_candidate(
        session, _candidate(VisibilityScope.REGIONAL), origin_sect_id=owner.id
    )

    assert {s.id for s in await list_sites_for_sect(session, owner.id)} >= {private.id, public.id}
    other_ids = {s.id for s in await list_sites_for_sect(session, other.id)}
    assert public.id in other_ids
    assert private.id not in other_ids
    assert isinstance(private, HistoricalSiteORM)


@pytest.mark.asyncio
async def test_completed_expedition_action_does_not_create_a_site(
    session: AsyncSession,
):
    sect = await _sect(session)
    now = datetime.now(UTC)
    action_id = uuid.uuid4()
    resolution_event_id = uuid.uuid4()
    session.add(
        SectActionIdempotencyORM(
            id=action_id,
            player_id=sect.player_id,
            sect_id=sect.id,
            idempotency_key=f"expedition-{action_id}",
            request_hash="a" * 64,
            response_payload={
                "action": "grouped_expedition",
                "event_id": str(resolution_event_id),
            },
            status="committed",
            timing_era="early_sect",
            expected_return_at=datetime(1970, 1, 1, tzinfo=UTC),
            resolution_event_id=resolution_event_id,
            created_at=now,
        )
    )
    await session.commit()
    factory = async_sessionmaker(session.bind, expire_on_commit=False, autoflush=False)
    assert (
        await WorkerPlane(
            factory,
            WorkerPlaneConfig(
                worker_id="site-producer-test",
                alpha_history_layer_enabled=True,
            ),
        ).run_action_lifecycle_once(limit=1)
        == 1
    )
    await session.commit()
    factory = async_sessionmaker(session.bind, expire_on_commit=False, autoflush=False)
    assert (
        await WorkerPlane(
            factory,
            WorkerPlaneConfig(
                worker_id="site-producer-test",
                alpha_history_layer_enabled=True,
            ),
        ).run_action_lifecycle_once(limit=1)
        == 0
    )
    assert (
        await session.scalar(
            select(func.count())
            .select_from(HistoricalSiteORM)
            .where(HistoricalSiteORM.source_event_id == resolution_event_id)
        )
        == 0
    )
    assert (
        await session.scalar(
            select(func.count())
            .select_from(WorldEventORM)
            .where(
                WorldEventORM.sect_id == sect.id,
                WorldEventORM.kind == "discovery.verified",
            )
        )
        == 0
    )


@pytest.mark.asyncio
async def test_archive_fire_producer_appends_two_events_and_outbox_rows_idempotently(
    session: AsyncSession,
):
    sect = await _sect(session)
    simulation_date = datetime.now(UTC).date()
    await _committed_run(session, sect.id, simulation_date)
    archive_id, record_id = uuid.uuid4(), uuid.uuid4()
    record_source_event_id, _person_id = await _record_archive_record_use(
        session,
        sect=sect,
        archive_id=archive_id,
        record_id=record_id,
        simulation_date=simulation_date,
        occurred_at=datetime.combine(simulation_date, datetime.min.time(), tzinfo=UTC),
    )
    await session.commit()
    factory = async_sessionmaker(session.bind, expire_on_commit=False)
    event_store = PostgresEventStore(factory, outbox=EventOutbox(factory))
    service = WorldHistoryService(factory, event_store)
    args = dict(
        actor_id=sect.player_id,
        sect_id=sect.id,
        idempotency_key="integration-fire-001",
        archive_id=archive_id,
        region_id=uuid.uuid4(),
        site_id=None,
        occurred_at=datetime.now(UTC),
        simulation_date=simulation_date,
        destruction_level=DestructionLevel.PARTIAL,
        records_lost=3,
        records_recovered=1,
        knowledge_loss_profile=KnowledgeLossProfile(
            discoveries_lost=(record_id,),
            fragments_survived=(uuid.uuid4(),),
        ),
        record_source_event_id=record_source_event_id,
    )

    first = await service.record_archive_fire(**args)
    replay = await service.record_archive_fire(**args)
    assert first == replay
    assert (
        await session.scalar(
            select(func.count())
            .select_from(WorldEventORM)
            .where(WorldEventORM.event_id.in_((first.disaster_event_id, first.impact_event_id)))
        )
        == 2
    )
    outbox_rows = (
        (
            await session.execute(
                select(EventOutboxORM).where(
                    EventOutboxORM.event_id.in_((first.disaster_event_id, first.impact_event_id))
                )
            )
        )
        .scalars()
        .all()
    )
    assert len(outbox_rows) == 2
    assert {row.kind for row in outbox_rows} == {
        EventKind.WORLD_DISASTER_OCCURRED.value,
        EventKind.ARCHIVE_DESTROYED.value,
    }
    stream = await event_store.read_stream(str(sect.id))
    assert isinstance(stream[-2], WorldDisasterOccurredEvent)
    assert isinstance(stream[-1], ArchiveDestroyedEvent)
    assert stream[-2].payload["disaster"]["record_source_event_id"] == str(record_source_event_id)
    assert stream[-2].payload["disaster"]["record_id"] == str(record_id)

    with pytest.raises(PermissionError):
        await service.record_archive_fire(
            **{**args, "actor_id": uuid.uuid4(), "idempotency_key": "foreign"}
        )


@pytest.mark.asyncio
async def test_archive_projection_site_write_rolls_back_with_outbox_and_replays_once(
    session: AsyncSession,
):
    await session.execute(
        delete(EventOutboxORM).where(EventOutboxORM.kind == EventKind.ARCHIVE_DESTROYED.value)
    )
    await session.commit()
    sect = await _sect(session)
    simulation_date = datetime.now(UTC).date()
    await _committed_run(session, sect.id, simulation_date)
    archive_id, record_id = uuid.uuid4(), uuid.uuid4()
    record_source_event_id, person_id = await _record_archive_record_use(
        session,
        sect=sect,
        archive_id=archive_id,
        record_id=record_id,
        simulation_date=simulation_date,
        occurred_at=datetime.combine(simulation_date, datetime.min.time(), tzinfo=UTC),
    )
    await session.commit()
    factory = async_sessionmaker(session.bind, expire_on_commit=False)
    service = WorldHistoryService(factory, PostgresEventStore(factory, outbox=EventOutbox(factory)))
    produced = await service.record_archive_fire(
        actor_id=sect.player_id,
        sect_id=sect.id,
        idempotency_key="projection-rollback-001",
        archive_id=archive_id,
        region_id=uuid.uuid4(),
        site_id=None,
        occurred_at=datetime.now(UTC),
        simulation_date=simulation_date,
        destruction_level=DestructionLevel.PARTIAL,
        records_lost=5,
        records_recovered=1,
        knowledge_loss_profile=KnowledgeLossProfile(
            discoveries_lost=(record_id,),
            fragments_survived=(uuid.uuid4(),),
        ),
        record_source_event_id=record_source_event_id,
    )

    assert await process_pending_archive_fire_projections(session) == 1
    pending_row = await session.scalar(
        select(EventOutboxORM).where(EventOutboxORM.event_id == produced.impact_event_id)
    )
    projected_site = await session.scalar(
        select(HistoricalSiteORM).where(
            HistoricalSiteORM.source_event_id == produced.disaster_event_id
        )
    )
    assert pending_row.status == "published"
    assert projected_site is not None
    assert projected_site.lifecycle_state == "declining"
    assert projected_site.origin_family == "disaster"
    assert projected_site.source_event_id == produced.disaster_event_id
    projected_source = await session.scalar(
        select(WorldEventORM).where(WorldEventORM.event_id == projected_site.source_event_id)
    )
    assert projected_source.payload["site_origin_facts"]["record_source_event_id"] == str(
        record_source_event_id
    )
    assert projected_source.payload["disaster"]["record_person_id"] == str(person_id)
    assert projected_source.payload["disaster"]["record_id"] == str(record_id)
    created_event_id = uuid.uuid5(
        produced.disaster_event_id,
        f"historical-site-created-v1:{projected_site.id}",
    )
    evolution_event_id = projected_site.last_transition_event_id
    canonical_site_events = (
        await session.execute(
            select(WorldEventORM.event_id, WorldEventORM.kind).where(
                WorldEventORM.event_id.in_((created_event_id, evolution_event_id))
            )
        )
    ).all()
    assert {event_id for event_id, _ in canonical_site_events} == {
        created_event_id,
        evolution_event_id,
    }
    assert {kind for _, kind in canonical_site_events} == {
        "historical_site.created",
        "historical_site.evolved",
    }
    assert (
        await session.scalar(
            select(func.count())
            .select_from(SiteEvolutionORM)
            .where(
                SiteEvolutionORM.site_id == projected_site.id,
                SiteEvolutionORM.source_event_id == produced.disaster_event_id,
            )
        )
        == 1
    )


    assert (
        await session.scalar(
            select(func.count())
            .select_from(EventOutboxORM)
            .where(EventOutboxORM.event_id == projected_site.last_transition_event_id)
        )
        == 1
    )

    await session.rollback()
    async with factory() as replay_session:
        rolled_back_row = await replay_session.scalar(
            select(EventOutboxORM).where(EventOutboxORM.event_id == produced.impact_event_id)
        )
        rolled_back_site = await replay_session.scalar(
            select(HistoricalSiteORM).where(
                HistoricalSiteORM.source_event_id == produced.disaster_event_id
            )
        )
        assert rolled_back_row.status == "pending"
        assert rolled_back_site is None

        assert await process_pending_archive_fire_projections(replay_session) == 1
        await replay_session.commit()
        assert await process_pending_archive_fire_projections(replay_session) == 0
        replayed_site = await replay_session.scalar(
            select(HistoricalSiteORM).where(
                HistoricalSiteORM.source_event_id == produced.disaster_event_id
            )
        )
        published_row = await replay_session.scalar(
            select(EventOutboxORM).where(EventOutboxORM.event_id == produced.impact_event_id)
        )
        assert replayed_site is not None
        assert published_row.status == "published"


@pytest.mark.asyncio
async def test_sprint22_migration_preserves_populated_development(
    sprint18_migrated_postgres_engine,
):
    engine = sprint18_migrated_postgres_engine
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as setup:
        sect = await _sect(setup)
        agent = AgentORM(
            id=uuid.uuid4(), sect_id=sect.id, name="Sprint 22 migration keeper",
            cultivation_stage=CultivationStage.CORE_FORMATION, qi_affinity=1.0,
            loyalty=0.8, traits=[], goals=[], created_at=datetime.now(UTC),
        )
        setup.add(agent)
        await setup.flush()
        setup.add_all([
            AgentAttributeStateORM(agent_id=agent.id, attribute_key="wisdom", current_value=5),
            AgentAttributeStateORM(agent_id=agent.id, attribute_key="discovery", current_value=1),
        ])
        event_id = uuid.uuid4()
        setup.add(EventORM(
            id=event_id, sect_id=sect.id, event_type=EventType.DISCOVERY,
            context={"source": "expedition_artifact_recovery"}, occurred_at=datetime.now(UTC),
        ))
        await setup.flush()
        growth = AgentAttributeGrowthORM(
            agent_id=agent.id, attribute_key="discovery", source_event_id=event_id,
            source_action_id=None, previous_value=0, gained_value=1, new_value=1,
            ruleset_version=DISCOVERY_EXPEDITION_RULESET_VERSION,
            source_occurred_at=datetime.now(UTC),
        )
        setup.add(growth)
        await setup.commit()
        before_states = (await setup.execute(text(
            "SELECT row_to_json(s)::text FROM agent_attribute_states s "
            "WHERE agent_id = :id ORDER BY attribute_key"
        ), {"id": agent.id})).scalars().all()
        before_growth = await setup.scalar(text(
            "SELECT row_to_json(g)::text FROM agent_attribute_growth_records g WHERE id = :id"
        ), {"id": growth.id})
    process = await asyncio.create_subprocess_exec(
        sys.executable, "-m", "alembic", "upgrade", "2026_12_22_0058",
        cwd=Path(__file__).resolve().parents[2],
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
    )
    output, _ = await process.communicate()
    assert process.returncode == 0, output.decode()
    await engine.dispose()
    async with factory() as verify:
        assert await verify.scalar(text("SELECT version_num FROM alembic_version")) == (
            "2026_12_22_0058"
        )
        assert (await verify.execute(text(
            "SELECT row_to_json(s)::text FROM agent_attribute_states s "
            "WHERE agent_id = :id ORDER BY attribute_key"
        ), {"id": agent.id})).scalars().all() == before_states
        assert await verify.scalar(text(
            "SELECT row_to_json(g)::text FROM agent_attribute_growth_records g WHERE id = :id"
        ), {"id": growth.id}) == before_growth
        await verify.execute(delete(AgentAttributeGrowthORM).where(
            AgentAttributeGrowthORM.id == growth.id
        ))
        await verify.execute(delete(EventORM).where(EventORM.id == event_id))
        await verify.execute(delete(AgentORM).where(AgentORM.id == agent.id))
        await verify.execute(delete(SectORM).where(SectORM.id == sect.id))
        await verify.execute(delete(PlayerORM).where(PlayerORM.id == sect.player_id))
        await verify.commit()


@pytest.mark.asyncio
@pytest.mark.parametrize("initial_value", [99, 100])
async def test_authored_route_cap_and_deadline(
    sprint22_migrated_postgres_session: AsyncSession, initial_value: int
):
    session = sprint22_migrated_postgres_session
    sect, agent, route = await _authored_route_case(session)
    session.add(AgentAttributeStateORM(
        agent_id=agent.id, attribute_key="exploration", current_value=initial_value
    ))
    await session.flush()
    scheduled_at = datetime.now(UTC)
    submission = await _submit_authored_route(
        session, sect, [agent], route, key=uuid.uuid4().hex, scheduled_at=scheduled_at
    )
    deadline = submission.traversal_expected_return_at
    assert deadline is not None
    assert (deadline - scheduled_at).total_seconds() == (856 if initial_value == 99 else 855)
    assert await resolve_due_route_traversals(
        session, now=deadline - timedelta(microseconds=1)
    ) == 0
    assert await session.get(AgentRouteFamiliarityORM, (agent.id, route.id)) is None
    assert await resolve_due_route_traversals(session, now=deadline) == 1
    state = await session.get(AgentAttributeStateORM, (agent.id, "exploration"))
    assert state.current_value == 100
    assert await session.get(AgentRouteFamiliarityORM, (agent.id, route.id)) is not None
    assert len(submission.traversal_result["exploration_growth"]) == (initial_value == 99)
    assert submission.resolution_status == "pending"


@pytest.mark.asyncio
async def test_authored_route_optional_detection_and_legacy_submission_use_sql_null(
    sprint23_migrated_postgres_session: AsyncSession,
):
    session = sprint23_migrated_postgres_session
    sect, agent, route = await _authored_route_case(session)
    legacy = await record_expedition_submission(
        session,
        player_id=sect.player_id,
        sect_id=sect.id,
        site_id=route.site_id,
        leader_agent_id=agent.id,
        member_agent_ids=[agent.id],
        strategy="grouped",
        idempotency_key=uuid.uuid4().hex,
        request_hash="a" * 64,
    )
    assert await session.scalar(text(
        "SELECT route_snapshot IS NULL AND detection_snapshot IS NULL "
        "AND traversal_result IS NULL FROM expedition_submissions WHERE id = :id"
    ), {"id": legacy.id}) is True
    assert await session.scalar(text(
        "SELECT detection_fact IS NULL FROM exploration_routes WHERE id = :id"
    ), {"id": route.id}) is True
    traversing = await _submit_authored_route(
        session, sect, [agent], route, key=uuid.uuid4().hex,
        scheduled_at=datetime.now(UTC),
    )
    assert await session.scalar(text(
        "SELECT detection_snapshot IS NULL FROM expedition_submissions WHERE id = :id"
    ), {"id": traversing.id}) is True


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("active", "perception", "expected_status"),
    [(True, 49, "missed"), (True, 50, "detected"), (False, 50, None)],
)
async def test_authored_perception_detection_canonical_hazard_api_and_worker(
    sprint23_migrated_postgres_session: AsyncSession,
    monkeypatch,
    active: bool,
    perception: int,
    expected_status: str | None,
):
    from httpx import ASGITransport, AsyncClient

    import wuxia.api.v1.sects as sects_api
    from wuxia.api import dependencies
    from wuxia.application.auth_service import Principal
    from wuxia.main import app

    session = sprint23_migrated_postgres_session
    sect, agent, route = await _authored_route_case(session)
    monkeypatch.setattr(sects_api.settings, "perception_detection_enabled", True)
    if not active:
        await SiteOriginEventProducer(session).record_site_hazard(
            actor_id=sect.player_id, sect_id=sect.id, site_id=route.site_id,
            idempotency_key=uuid.uuid4().hex, active=True,
            perception_difficulty=50, occurred_at=datetime.now(UTC),
        )
    source_id = await SiteOriginEventProducer(session).record_site_hazard(
        actor_id=sect.player_id, sect_id=sect.id, site_id=route.site_id,
        idempotency_key=uuid.uuid4().hex, active=active,
        perception_difficulty=50, occurred_at=datetime.now(UTC),
    )
    session.add(AgentAttributeStateORM(
        agent_id=agent.id, attribute_key="perception", current_value=perception,
    ))
    await session.flush()
    source = await session.scalar(
        select(WorldEventORM).where(WorldEventORM.event_id == source_id)
    )
    assert source is not None and source.kind == "historical_site.hazard_recorded"
    assert await session.scalar(select(func.count()).select_from(EventOutboxORM).where(
        EventOutboxORM.event_id == source_id
    )) == 1
    principal = Principal(
        user_id=uuid.uuid4(), player_id=sect.player_id,
        session_id=uuid.uuid4(), jti=uuid.uuid4(),
    )
    app.dependency_overrides[dependencies.get_current_principal] = lambda: principal
    app.dependency_overrides[dependencies.get_session] = lambda: session
    app.dependency_overrides[dependencies.get_auth_service] = lambda: AuthService(session)
    monkeypatch.setattr(sects_api.settings, "alpha_history_layer_enabled", True)
    monkeypatch.setattr(sects_api.settings, "exploration_route_traversal_enabled", True)
    monkeypatch.setattr(sects_api.settings, "perception_detection_enabled", True)
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            route_path = (
                f"/api/v1/sects/{sect.id}/historical-sites/{route.site_id}/routes"
            )
            override = await client.post(route_path, json={
                "detection_kind": "hazard", "detection_threshold": 0,
            })
            assert override.status_code == 422, override.text
            authored = await client.post(route_path, json={"detection_kind": "hazard"})
            if not active:
                assert authored.status_code == 409, authored.text
                assert route.detection_fact is None
                return
            assert authored.status_code == 201, authored.text
            assert authored.json()["has_detection_fact"] is True
            assert "source_facts" not in authored.text
            assert route.detection_threshold == 50
            assert route.detection_fact["source_event_id"] == str(source_id)
            body = {
                "leader_agent_id": str(agent.id), "member_agent_ids": [str(agent.id)],
                "strategy": "grouped", "route_id": str(route.id),
                "detector_agent_id": str(agent.id),
            }
            path = f"/api/v1/sects/{sect.id}/historical-sites/{route.site_id}/expeditions"
            headers = {"Idempotency-Key": uuid.uuid4().hex}
            receipt = await client.post(path, json=body, headers=headers)
            assert receipt.status_code == 202, receipt.text
            accepted = receipt.json()
            assert "source_facts" not in receipt.text
            submission = await session.get(
                ExpeditionSubmissionORM, uuid.UUID(accepted["id"])
            )
            await SiteOriginEventProducer(session).record_site_hazard(
                actor_id=sect.player_id, sect_id=sect.id, site_id=route.site_id,
                idempotency_key=uuid.uuid4().hex, active=False,
                perception_difficulty=100, occurred_at=datetime.now(UTC),
            )
            monkeypatch.setattr(sects_api.settings, "perception_detection_enabled", False)
            replay = await client.post(path, json=body, headers=headers)
            assert replay.status_code == 202 and replay.json() == accepted
            assert await resolve_due_route_traversals(
                session, now=submission.traversal_expected_return_at,
            ) == 1
            assert await resolve_due_route_traversals(
                session, now=submission.traversal_expected_return_at,
            ) == 0
            result = submission.traversal_result["detection"]
            assert result["status"] == expected_status
            assert result["detector_agent_id"] == str(agent.id)
            receipt_record = await session.get(RouteDetectionRecordORM, route.id)
            growth = (await session.scalars(select(AgentAttributeGrowthORM).where(
                AgentAttributeGrowthORM.agent_id == agent.id,
                AgentAttributeGrowthORM.attribute_key == "perception",
            ))).all()
            if expected_status == "detected":
                assert result["detection_fact"]["fact_type"] == "active_site_hazard"
                assert result["detection_fact"]["source_event_id"] == str(source_id)
                assert receipt_record is not None and len(growth) == 1
                assert growth[0].new_value == perception + 1
            else:
                assert "detection_fact" not in result
                assert "detection_kind" not in result
                assert "detection_fact_id" not in result
                assert receipt_record is None and growth == []
            event = await session.scalar(select(WorldEventORM).where(
                WorldEventORM.event_id == submission.traversal_event_id
            ))
            assert event.payload["route_detection"] == result
            development = await client.get(f"/api/v1/agents/{agent.id}/development")
            assert development.status_code == 200, development.text
            assert development.headers["cache-control"] == "private, no-store"
            perception_read = development.json()["perception"]
            if expected_status == "detected":
                assert perception_read["status"] == "available"
                assert perception_read["value"] == perception + 1
                assert perception_read["recent_changes"][0]["source_event_id"] == str(
                    submission.traversal_event_id
                )
            else:
                assert perception_read["status"] == "not_started"
                assert perception_read["value"] is None
            assert "source_facts" not in development.text
            assert await session.scalar(select(func.count()).select_from(EventOutboxORM).where(
                EventOutboxORM.event_id == submission.traversal_event_id,
            )) == 1
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_authored_perception_detection_hazard_producer_rollback_and_replay(
    sprint23_migrated_postgres_session: AsyncSession,
    monkeypatch,
):
    from wuxia.core.config import settings

    session = sprint23_migrated_postgres_session
    sect, _, route = await _authored_route_case(session)
    monkeypatch.setattr(settings, "perception_detection_enabled", True)
    args = {
        "actor_id": sect.player_id, "sect_id": sect.id, "site_id": route.site_id,
        "idempotency_key": uuid.uuid4().hex, "active": True,
        "perception_difficulty": 50, "occurred_at": datetime.now(UTC),
    }
    original_enqueue = EventOutbox.enqueue

    async def fail_after_enqueue(self, *values, **kwargs):
        await original_enqueue(self, *values, **kwargs)
        raise RuntimeError("injected hazard source outbox failure")

    monkeypatch.setattr(EventOutbox, "enqueue", fail_after_enqueue)
    with pytest.raises(RuntimeError, match="injected hazard source outbox failure"):
        async with session.begin_nested():
            await SiteOriginEventProducer(session).record_site_hazard(**args)
    assert await session.scalar(select(func.count()).select_from(WorldEventORM).where(
        WorldEventORM.kind == "historical_site.hazard_recorded",
        WorldEventORM.sect_id == sect.id,
    )) == 0
    monkeypatch.setattr(EventOutbox, "enqueue", original_enqueue)
    source_id = await SiteOriginEventProducer(session).record_site_hazard(**args)
    assert await SiteOriginEventProducer(session).record_site_hazard(**args) == source_id
    assert await session.scalar(select(func.count()).select_from(WorldEventORM).where(
        WorldEventORM.event_id == source_id,
    )) == 1
    assert await session.scalar(select(func.count()).select_from(EventOutboxORM).where(
        EventOutboxORM.event_id == source_id,
    )) == 1
    with pytest.raises(ValueError):
        await SiteOriginEventProducer(session).record_site_hazard(
            **{**args, "perception_difficulty": 0}
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("invalid_fact", ["foreign", "site", "subject", "region"])
async def test_authored_perception_detection_hazard_rejects_mismatched_canonical_facts(
    sprint23_migrated_postgres_session: AsyncSession,
    monkeypatch,
    invalid_fact: str,
):
    from httpx import ASGITransport, AsyncClient

    import wuxia.api.v1.sects as sects_api
    from wuxia.api import dependencies
    from wuxia.application.auth_service import Principal
    from wuxia.main import app

    session = sprint23_migrated_postgres_session
    sect, _, route = await _authored_route_case(session)
    monkeypatch.setattr(sects_api.settings, "perception_detection_enabled", True)
    source_id = await SiteOriginEventProducer(session).record_site_hazard(
        actor_id=sect.player_id, sect_id=sect.id, site_id=route.site_id,
        idempotency_key=uuid.uuid4().hex, active=True,
        perception_difficulty=50, occurred_at=datetime.now(UTC),
    )
    source = await session.scalar(
        select(WorldEventORM).where(WorldEventORM.event_id == source_id)
    )
    facts = dict(source.payload["site_hazard_facts"])
    field = {
        "foreign": "origin_sect_id", "site": "site_id",
        "subject": "subject_id", "region": "region_id",
    }[invalid_fact]
    assert field in facts
    facts[field] = str(uuid.uuid4())
    source.payload = {**source.payload, "site_hazard_facts": facts}
    await session.flush()
    principal = Principal(
        user_id=uuid.uuid4(), player_id=sect.player_id,
        session_id=uuid.uuid4(), jti=uuid.uuid4(),
    )
    app.dependency_overrides[dependencies.get_current_principal] = lambda: principal
    app.dependency_overrides[dependencies.get_session] = lambda: session
    app.dependency_overrides[dependencies.get_auth_service] = lambda: AuthService(session)
    monkeypatch.setattr(sects_api.settings, "alpha_history_layer_enabled", True)
    monkeypatch.setattr(sects_api.settings, "exploration_route_traversal_enabled", True)
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            authored = await client.post(
                f"/api/v1/sects/{sect.id}/historical-sites/{route.site_id}/routes",
                json={"detection_kind": "hazard"},
            )
        assert authored.status_code == 409, authored.text
        assert facts["subject_id"] not in authored.text
        assert route.detection_fact is None
        assert await session.get(RouteDetectionRecordORM, route.id) is None
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
@pytest.mark.parametrize(("threshold", "expected_status"), [(0, "detected"), (1, "missed")])
async def test_authored_perception_detection_commits_only_confirmed_growth(
    sprint23_migrated_postgres_session: AsyncSession,
    threshold: int,
    expected_status: str,
):
    session = sprint23_migrated_postgres_session
    sect, agent, route = await _authored_route_case(session)
    now = datetime.now(UTC)
    route.detection_kind = "clue"
    route.detection_threshold = threshold
    route.detection_fact_id = uuid.uuid4()
    route.detection_author_player_id = sect.player_id
    route.detection_authored_at = now
    route.detection_fact = await _source_backed_detection_fact(session, route)
    await session.flush()
    detection_snapshot = {
        "ruleset_version": PERCEPTION_ROUTE_DETECTION_RULESET_VERSION,
        "detection_fact_id": str(route.detection_fact_id),
        "detection_kind": route.detection_kind,
        "detection_threshold": route.detection_threshold,
        "perception_state": "missing",
        "perception_value": 0,
        "detection_fact": route.detection_fact,
    }
    first = await _submit_authored_route(
        session,
        sect,
        [agent],
        route,
        key=uuid.uuid4().hex,
        scheduled_at=now - timedelta(minutes=16),
        detector_agent_id=agent.id,
        detection_snapshot=detection_snapshot,
    )
    due_at = first.traversal_expected_return_at
    assert due_at is not None
    assert await resolve_due_route_traversals(session, now=due_at) == 1
    assert first.traversal_result["detection"]["status"] == expected_status
    assert first.traversal_result["detection"]["detector_agent_id"] == str(agent.id)
    assert first.traversal_event_id is not None
    event = await session.get(EventORM, first.traversal_event_id)
    assert event.context["route_detection"]["status"] == expected_status
    assert event.context["route_detection"]["detector_agent_id"] == str(agent.id)

    detection_record = await session.get(RouteDetectionRecordORM, route.id)
    perception_state = await session.get(AgentAttributeStateORM, (agent.id, "perception"))
    perception_growth = await session.scalar(
        select(AgentAttributeGrowthORM).where(
            AgentAttributeGrowthORM.agent_id == agent.id,
            AgentAttributeGrowthORM.attribute_key == "perception",
        )
    )
    if expected_status == "detected":
        assert first.traversal_result["detection"]["detection_fact"] == route.detection_fact
        assert detection_record is not None
        assert detection_record.detection_fact_id == route.detection_fact_id
        assert detection_record.detector_agent_id == agent.id
        assert perception_state is not None and perception_state.current_value == 1
        assert perception_growth is not None
        assert perception_growth.source_event_id == first.traversal_event_id
        assert perception_growth.ruleset_version == PERCEPTION_ROUTE_DETECTION_RULESET_VERSION
        from wuxia.application.attribute_development_projection import (
            attribute_development_projection,
        )

        projected = await attribute_development_projection(
            session, agent_id=agent.id, sect_id=sect.id, attribute="perception"
        )
        assert projected["status"] == "available" and projected["value"] == 1
        assert projected["recent_changes"][0]["source_event_id"] == first.traversal_event_id

        second = await _submit_authored_route(
            session,
            sect,
            [agent],
            route,
            key=uuid.uuid4().hex,
            scheduled_at=due_at + timedelta(seconds=1),
            detector_agent_id=agent.id,
            detection_snapshot={
                **detection_snapshot,
                "perception_state": "recorded",
                "perception_value": 1,
            },
        )
        second_due_at = second.traversal_expected_return_at
        assert second_due_at is not None
        assert await resolve_due_route_traversals(session, now=second_due_at) == 1
        assert second.traversal_result["detection"]["status"] == "known"
        assert await session.scalar(
            select(func.count()).select_from(RouteDetectionRecordORM).where(
                RouteDetectionRecordORM.route_id == route.id
            )
        ) == 1
        assert await session.scalar(
            select(func.count()).select_from(AgentAttributeGrowthORM).where(
                AgentAttributeGrowthORM.agent_id == agent.id,
                AgentAttributeGrowthORM.attribute_key == "perception",
            )
        ) == 1
    else:
        assert "detection_fact" not in first.traversal_result["detection"]
        assert "detection_fact_id" not in first.traversal_result["detection"]
        assert detection_record is None
        assert perception_state is None
        assert perception_growth is None


@pytest.mark.asyncio
@pytest.mark.parametrize("blocker", ["route_not_traversable", "route_roster_ownership_changed"])
async def test_authored_route_blocked_grants_nothing(
    sprint22_migrated_postgres_session: AsyncSession, blocker: str
):
    session = sprint22_migrated_postgres_session
    sect, agent, route = await _authored_route_case(session)
    submission = await _submit_authored_route(
        session, sect, [agent], route, key=uuid.uuid4().hex,
        scheduled_at=datetime.now(UTC) - timedelta(minutes=16),
    )
    if blocker == "route_not_traversable":
        route.traversable = False
    else:
        agent.sect_id = (await _sect(session)).id
    await session.flush()
    assert await resolve_due_route_traversals(session) == 1
    assert submission.traversal_status == "blocked"
    assert submission.traversal_blockers == [blocker]
    assert submission.traversal_result["actual_traverser_ids"] == []
    assert submission.traversal_result["exploration_growth"] == []
    assert await session.get(AgentRouteFamiliarityORM, (agent.id, route.id)) is None
    assert await session.get(AgentAttributeStateORM, (agent.id, "exploration")) is None
    assert await ExpeditionResolutionService(session).resolve_pending(sect_id=sect.id) == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("with_detection", [False, True])
async def test_authored_route_outbox_failure_rolls_back_and_retries_once(
    sprint22_migrated_postgres_session: AsyncSession,
    monkeypatch,
    with_detection: bool,
):
    session = sprint22_migrated_postgres_session
    sect, agent, route = await _authored_route_case(session)
    detection_snapshot = None
    detector_agent_id = None
    if with_detection:
        route.detection_kind = "clue"
        route.detection_threshold = 0
        route.detection_fact_id = uuid.uuid4()
        route.detection_author_player_id = sect.player_id
        route.detection_authored_at = datetime.now(UTC)
        route.detection_fact = await _source_backed_detection_fact(session, route)
        detection_snapshot = {
            "ruleset_version": PERCEPTION_ROUTE_DETECTION_RULESET_VERSION,
            "detection_fact_id": str(route.detection_fact_id),
            "detection_kind": route.detection_kind,
            "detection_threshold": route.detection_threshold,
            "perception_state": "missing",
            "perception_value": 0,
            "detection_fact": route.detection_fact,
        }
        detector_agent_id = agent.id
        await session.flush()
    submission = await _submit_authored_route(
        session, sect, [agent], route, key=uuid.uuid4().hex,
        scheduled_at=datetime.now(UTC) - timedelta(minutes=16),
        detector_agent_id=detector_agent_id,
        detection_snapshot=detection_snapshot,
    )
    event_id = uuid.uuid5(submission.id, "authored-route-traversal")
    original_enqueue = EventOutbox.enqueue

    async def fail_after_enqueue(self, *args, **kwargs):
        await original_enqueue(self, *args, **kwargs)
        raise RuntimeError("injected failure after outbox write")

    monkeypatch.setattr(EventOutbox, "enqueue", fail_after_enqueue)
    now = datetime.now(UTC)
    assert await resolve_due_route_traversals(session, now=now) == 0
    assert submission.traversal_status == "pending"
    assert submission.traversal_retry_count == 1
    assert submission.traversal_last_error == "ROUTE_TRAVERSAL_RESOLUTION_FAILED"
    assert await session.get(EventORM, event_id) is None
    assert await session.scalar(select(WorldEventORM).where(
        WorldEventORM.event_id == event_id
    )) is None
    assert await session.scalar(select(EventOutboxORM).where(
        EventOutboxORM.event_id == event_id
    )) is None
    assert await session.get(AgentRouteFamiliarityORM, (agent.id, route.id)) is None
    assert await session.get(AgentAttributeStateORM, (agent.id, "exploration")) is None
    assert await session.get(AgentAttributeStateORM, (agent.id, "perception")) is None
    assert await session.get(RouteDetectionRecordORM, route.id) is None
    assert await session.scalar(select(AgentAttributeGrowthORM).where(
        AgentAttributeGrowthORM.source_event_id == event_id
    )) is None
    monkeypatch.setattr(EventOutbox, "enqueue", original_enqueue)
    assert await resolve_due_route_traversals(session, now=now) == 0
    assert await resolve_due_route_traversals(session, now=now + timedelta(seconds=2)) == 1
    assert await resolve_due_route_traversals(session, now=now + timedelta(seconds=3)) == 0
    assert await session.scalar(select(func.count()).select_from(EventOutboxORM).where(
        EventOutboxORM.event_id == event_id
    )) == 1
    if with_detection:
        assert await session.get(RouteDetectionRecordORM, route.id) is not None
        perception_state = await session.get(
            AgentAttributeStateORM,
            (agent.id, "perception"),
        )
        assert perception_state is not None and perception_state.current_value == 1
        assert await session.scalar(
            select(func.count()).select_from(AgentAttributeGrowthORM).where(
                AgentAttributeGrowthORM.source_event_id == event_id,
                AgentAttributeGrowthORM.attribute_key == "perception",
            )
        ) == 1


@pytest.mark.asyncio
async def test_authored_route_metadata_matches_migrated_schema(
    sprint22_migrated_postgres_session: AsyncSession,
):
    from alembic.autogenerate import compare_metadata
    from alembic.migration import MigrationContext

    tables = {
        "exploration_routes", "agent_route_familiarity", "expedition_submissions",
        "route_detection_records", "agent_attribute_states", "agent_attribute_growth_records",
    }

    def compare(connection):
        def include_object(obj, name, type_, reflected, compare_to):
            table_name = name if type_ == "table" else getattr(obj.table, "name", None)
            return table_name in tables

        context = MigrationContext.configure(connection, opts={
            "compare_type": True, "compare_server_default": True,
            "include_object": include_object,
        })
        return compare_metadata(context, Base.metadata)

    connection = await sprint22_migrated_postgres_session.connection()
    differences = await connection.run_sync(compare)
    assert differences == [], repr(differences)
    from sqlalchemy import inspect

    def constraint_names(connection):
        inspector = inspect(connection)
        for table_name in tables:
            table = Base.metadata.tables[table_name]
            reflected = {
                item["name"]
                for method in (
                    inspector.get_check_constraints,
                    inspector.get_foreign_keys,
                    inspector.get_unique_constraints,
                )
                for item in method(table_name)
            }
            expected = {
                constraint.name for constraint in table.constraints
                if constraint.__class__.__name__ != "PrimaryKeyConstraint"
            }
            assert reflected == expected, (table_name, reflected, expected)

    await connection.run_sync(constraint_names)


@pytest.mark.asyncio
@pytest.mark.parametrize("invalid_duration", [899, 43201])
async def test_authored_route_migrated_checks_reject_invalid_inputs(
    sprint22_migrated_postgres_session: AsyncSession, invalid_duration: int
):
    session = sprint22_migrated_postgres_session
    sect, agent, route = await _authored_route_case(session)
    with pytest.raises(IntegrityError):
        async with session.begin_nested():
            await session.execute(text(
                "UPDATE exploration_routes SET base_duration_seconds = :duration WHERE id = :id"
            ), {"id": route.id, "duration": invalid_duration})
    submission = await _submit_authored_route(
        session, sect, [agent], route, key=uuid.uuid4().hex,
        scheduled_at=datetime.now(UTC),
    )
    with pytest.raises(IntegrityError):
        async with session.begin_nested():
            await session.execute(text(
                "UPDATE expedition_submissions SET traversal_status = 'completed' WHERE id = :id"
            ), {"id": submission.id})


@pytest.mark.asyncio
@pytest.mark.parametrize("invalid_fact", [{}, {"schema_version": 2}, []])
async def test_authored_perception_detection_migrated_fact_check(
    sprint23_migrated_postgres_session: AsyncSession, invalid_fact
):
    session = sprint23_migrated_postgres_session
    sect, _, route = await _authored_route_case(session)
    route.detection_kind = "clue"
    route.detection_threshold = 0
    route.detection_fact_id = uuid.uuid4()
    route.detection_author_player_id = sect.player_id
    route.detection_authored_at = datetime.now(UTC)
    route.detection_fact = await _source_backed_detection_fact(session, route)
    await session.flush()
    with pytest.raises(IntegrityError):
        async with session.begin_nested():
            await session.execute(
                text(
                    "UPDATE exploration_routes SET detection_fact = CAST(:fact AS jsonb) "
                    "WHERE id = :id"
                ),
                {"id": route.id, "fact": json.dumps(invalid_fact)},
            )


@pytest.mark.asyncio
async def test_authored_route_regional_foreign_source_is_rejected_and_blocked(
    sprint22_migrated_postgres_session: AsyncSession, monkeypatch
):
    from httpx import ASGITransport, AsyncClient

    import wuxia.api.v1.sects as sects_api
    from wuxia.api import dependencies
    from wuxia.application.auth_service import Principal
    from wuxia.main import app

    session = sprint22_migrated_postgres_session
    sect, agent, route = await _authored_route_case(session)
    foreign_sect = await _sect(session)
    foreign_source_id = uuid.uuid4()
    now = datetime.now(UTC)
    session.add(
        WorldEventORM(
            event_id=foreign_source_id,
            stream_id=foreign_sect.id,
            stream_version=1,
            kind="discovery.verified",
            actor_id=foreign_sect.player_id,
            sect_id=foreign_sect.id,
            occurred_at=now,
            simulation_date=now.date(),
            payload={"source": "verified_discovery"},
            metadata_json={"idempotency_key": f"foreign-source-{foreign_source_id}"},
        )
    )
    site = await session.get(HistoricalSiteORM, route.site_id)
    assert site is not None
    site.source_event_id = foreign_source_id
    site.origin_sect_id = foreign_sect.id
    site.visibility_scope = VisibilityScope.REGIONAL.value
    await session.flush()

    principal = Principal(
        user_id=uuid.uuid4(), player_id=sect.player_id, session_id=uuid.uuid4(), jti=uuid.uuid4()
    )
    app.dependency_overrides[dependencies.get_current_principal] = lambda: principal
    app.dependency_overrides[dependencies.get_session] = lambda: session
    app.dependency_overrides[dependencies.get_auth_service] = lambda: AuthService(session)
    monkeypatch.setattr(sects_api.settings, "alpha_history_layer_enabled", True)
    monkeypatch.setattr(sects_api.settings, "exploration_route_traversal_enabled", True)
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            routes_path = (
                f"/api/v1/sects/{sect.id}/historical-sites/{site.id}/routes"
            )
            expedition_path = (
                f"/api/v1/sects/{sect.id}/historical-sites/{site.id}/expeditions"
            )
            responses = [
                await client.get(routes_path),
                await client.post(routes_path),
                await client.post(
                    expedition_path,
                    json={
                        "leader_agent_id": str(agent.id),
                        "member_agent_ids": [str(agent.id)],
                        "strategy": "grouped",
                        "route_id": str(route.id),
                    },
                    headers={"Idempotency-Key": uuid.uuid4().hex},
                ),
            ]
        assert [response.status_code for response in responses] == [409, 409, 409]
        assert all(
            response.json()["error"]["code"] == "CROSS_SECT_ROUTE_PROVENANCE_UNSUPPORTED"
            for response in responses
        )

        submission = await _submit_authored_route(
            session,
            sect,
            [agent],
            route,
            key=uuid.uuid4().hex,
            scheduled_at=datetime.now(UTC) - timedelta(minutes=16),
        )
        assert await resolve_due_route_traversals(session) == 1
        assert submission.traversal_status == "blocked"
        assert submission.traversal_blockers == [
            "site_source_cross_sect_provenance_unavailable"
        ]
        assert submission.traversal_retry_count == 0
        assert submission.traversal_dead_lettered_at is None
        assert submission.traversal_event_id is None
        assert submission.traversal_result["status"] == "blocked"
        assert submission.traversal_result["blockers"] == submission.traversal_blockers
        assert await session.get(AgentRouteFamiliarityORM, (agent.id, route.id)) is None
        blocked_event_id = uuid.uuid5(submission.id, "authored-route-traversal")
        assert await session.scalar(
            select(func.count())
            .select_from(AgentAttributeGrowthORM)
            .where(AgentAttributeGrowthORM.source_event_id == blocked_event_id)
        ) == 0
        assert await session.get(EventORM, blocked_event_id) is None
        assert await session.scalar(
            select(WorldEventORM).where(WorldEventORM.event_id == blocked_event_id)
        ) is None
        assert await session.scalar(
            select(EventOutboxORM).where(EventOutboxORM.event_id == blocked_event_id)
        ) is None
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
@pytest.mark.parametrize("with_accepted_detection", [False, True])
async def test_authored_route_api_replay_and_normal_worker_path(
    sprint22_migrated_postgres_session: AsyncSession,
    monkeypatch,
    with_accepted_detection: bool,
):
    from httpx import ASGITransport, AsyncClient

    import wuxia.api.v1.sects as sects_api
    from wuxia.api import dependencies
    from wuxia.application.auth_service import Principal
    from wuxia.main import app

    session = sprint22_migrated_postgres_session
    sect, agent, route = await _authored_route_case(session)
    principal = Principal(
        user_id=uuid.uuid4(), player_id=sect.player_id, session_id=uuid.uuid4(), jti=uuid.uuid4()
    )
    app.dependency_overrides[dependencies.get_current_principal] = lambda: principal
    app.dependency_overrides[dependencies.get_session] = lambda: session
    app.dependency_overrides[dependencies.get_auth_service] = lambda: AuthService(session)
    monkeypatch.setattr(sects_api.settings, "alpha_history_layer_enabled", True)
    monkeypatch.setattr(sects_api.settings, "exploration_route_traversal_enabled", True)
    monkeypatch.setattr(sects_api.settings, "perception_detection_enabled", True)
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            route_response = await client.post(
                f"/api/v1/sects/{sect.id}/historical-sites/{route.site_id}/routes",
                json={},
            )
            assert route_response.status_code == 201, route_response.text
            assert route_response.json()["has_detection_fact"] is False
            path = f"/api/v1/sects/{sect.id}/historical-sites/{route.site_id}/expeditions"
            body = {
                "leader_agent_id": str(agent.id), "member_agent_ids": [str(agent.id)],
                "strategy": "grouped", "route_id": str(route.id),
            }
            headers = {"Idempotency-Key": uuid.uuid4().hex}
            if with_accepted_detection:
                route.detection_kind = "clue"
                route.detection_threshold = 0
                route.detection_fact_id = uuid.uuid4()
                route.detection_author_player_id = sect.player_id
                route.detection_authored_at = datetime.now(UTC)
                route.detection_fact = await _source_backed_detection_fact(session, route)
                await session.flush()
                body["detector_agent_id"] = str(agent.id)
                accepted_submission = await _submit_authored_route(
                    session, sect, [agent], route,
                    key=headers["Idempotency-Key"],
                    scheduled_at=datetime.now(UTC),
                    detector_agent_id=agent.id,
                    detection_snapshot={
                        "ruleset_version": PERCEPTION_ROUTE_DETECTION_RULESET_VERSION,
                        "detection_fact_id": str(route.detection_fact_id),
                        "detection_kind": "clue",
                        "detection_threshold": 0,
                        "perception_state": "missing",
                        "perception_value": 0,
                        "detection_fact": route.detection_fact,
                    },
                )
                accepted_submission.request_hash = hashlib.sha256(
                    json.dumps(
                        {"sect_id": str(sect.id), "site_id": str(route.site_id), **body},
                        sort_keys=True, separators=(",", ":"),
                    ).encode("utf-8")
                ).hexdigest()
                await session.flush()
                monkeypatch.setattr(sects_api.settings, "perception_detection_enabled", False)
            receipt = await client.post(path, json=body, headers=headers)
            assert receipt.status_code == 202, receipt.text
            accepted = receipt.json()
            deadline = datetime.fromisoformat(accepted["traversal_expected_return_at"])
            submission_id = uuid.UUID(accepted["id"])
            assert accepted["traversal_status"] == "pending"
            monkeypatch.setattr(sects_api.settings, "exploration_route_traversal_enabled", False)
            replay = await client.post(path, json=body, headers=headers)
            assert replay.status_code == 202
            assert replay.json() == accepted
            different = await client.post(path, json={**body, "strategy": "split"}, headers=headers)
            assert different.status_code == 409
            new_request = await client.post(path, json=body, headers={
                "Idempotency-Key": uuid.uuid4().hex
            })
            assert new_request.status_code == 404

            connection = await session.connection()
            factory = async_sessionmaker(
                connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
            )
            plane = WorkerPlane(factory, WorkerPlaneConfig(
                worker_id="s22-acceptance", alpha_history_layer_enabled=False
            ), clock=lambda: deadline)
            assert await plane.run_outbox_once() == 1
            assert await plane.run_outbox_once() == 0
            await session.refresh(await session.get(ExpeditionSubmissionORM, submission_id))
            results = await client.get(f"/api/v1/sects/{sect.id}/expeditions")
            assert results.status_code == 200
            result = next(row for row in results.json() if row["id"] == str(submission_id))
            assert result["traversal_status"] == "completed"
            assert result["resolution_status"] == "pending"
            assert result["route_snapshot"] == accepted["route_snapshot"]
            assert result["traversal_result"]["novel_traverser_ids"] == [str(agent.id)]
            site = await session.get(HistoricalSiteORM, route.site_id)
            assert site is not None
            detection = result["traversal_result"]["detection"]
            if with_accepted_detection:
                assert detection["status"] == "detected"
                assert detection["detection_fact"] == route.detection_fact
            else:
                assert detection is None
            event_id = uuid.UUID(result["traversal_event_id"])
            canonical = await session.scalar(select(WorldEventORM).where(
                WorldEventORM.event_id == event_id
            ))
            assert canonical.metadata_json["causation_id"] == str(site.source_event_id)
            assert canonical.payload["route_detection"] == detection
            assert await session.scalar(select(func.count()).select_from(EventOutboxORM).where(
                EventOutboxORM.event_id == event_id
            )) == 1
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
@pytest.mark.parametrize("overlapping_roster", [False, True])
async def test_authored_route_concurrent_first_visits_award_once(
    sprint22_migrated_postgres_session: AsyncSession, overlapping_roster: bool
):
    assert POSTGRES_INTEGRATION_URL is not None
    engine = create_async_engine(POSTGRES_INTEGRATION_URL)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    sect_id = None
    player_id = None
    try:
        async with factory() as setup:
            sect, agent, route = await _authored_route_case(setup)
            sect_id, player_id = sect.id, sect.player_id
            members = [agent]
            if overlapping_roster:
                other = AgentORM(
                    id=uuid.uuid4(), sect_id=sect.id, name="Second traverser",
                    cultivation_stage=CultivationStage.CORE_FORMATION, qi_affinity=1.0,
                    loyalty=0.8, traits=[], goals=[], created_at=datetime.now(UTC),
                )
                setup.add(other)
                await setup.flush()
                members.append(other)
            scheduled_at = datetime.now(UTC) - timedelta(minutes=16)
            first = await _submit_authored_route(
                setup, sect, [agent], route, key=uuid.uuid4().hex, scheduled_at=scheduled_at
            )
            second = await _submit_authored_route(
                setup, sect, members, route, key=uuid.uuid4().hex, scheduled_at=scheduled_at
            )
            ids = [first.id, second.id]
            agent_ids = [member.id for member in members]
            await setup.commit()

        async def resolve():
            async with factory() as writer:
                count = await resolve_due_route_traversals(writer, limit=1)
                await writer.commit()
                return count

        assert await asyncio.wait_for(asyncio.gather(resolve(), resolve()), timeout=15) == [1, 1]
        async with factory() as verify:
            submissions = (await verify.scalars(select(ExpeditionSubmissionORM).where(
                ExpeditionSubmissionORM.id.in_(ids)
            ))).all()
            assert all(row.traversal_status == "completed" for row in submissions)
            assert all(row.traversal_retry_count == 0 for row in submissions)
            assert sum(len(row.traversal_result["exploration_growth"]) for row in submissions) == (
                len(agent_ids)
            )
            states = (await verify.scalars(select(AgentAttributeStateORM).where(
                AgentAttributeStateORM.agent_id.in_(agent_ids),
                AgentAttributeStateORM.attribute_key == "exploration",
            ))).all()
            assert len(states) == len(agent_ids)
            assert all(state.current_value == 1 for state in states)
            assert await verify.scalar(select(func.count()).select_from(
                AgentRouteFamiliarityORM
            ).where(AgentRouteFamiliarityORM.route_id == route.id)) == len(agent_ids)
            assert await verify.scalar(select(func.count()).select_from(
                EventOutboxORM
            ).where(EventOutboxORM.event_id.in_([
                uuid.uuid5(value, "authored-route-traversal") for value in ids
            ]))) == 2
    finally:
        if sect_id is not None:
            async with factory() as cleanup:
                event_ids = select(EventORM.id).where(EventORM.sect_id == sect_id)
                agent_ids_query = select(AgentORM.id).where(AgentORM.sect_id == sect_id)
                await cleanup.execute(delete(ExpeditionSubmissionORM).where(
                    ExpeditionSubmissionORM.sect_id == sect_id
                ))
                await cleanup.execute(delete(AgentAttributeGrowthORM).where(
                    AgentAttributeGrowthORM.agent_id.in_(agent_ids_query)
                ))
                await cleanup.execute(delete(AgentRouteFamiliarityORM).where(
                    AgentRouteFamiliarityORM.agent_id.in_(agent_ids_query)
                ))
                await cleanup.execute(delete(EventOutboxORM).where(
                    EventOutboxORM.event_id.in_(select(WorldEventORM.event_id).where(
                        WorldEventORM.sect_id == sect_id
                    ))
                ))
                await cleanup.execute(delete(WorldEventORM).where(WorldEventORM.sect_id == sect_id))
                await cleanup.execute(delete(EventParticipantORM).where(
                    EventParticipantORM.event_id.in_(event_ids)
                ))
                await cleanup.execute(delete(EventORM).where(EventORM.sect_id == sect_id))
                await cleanup.execute(delete(ExplorationRouteORM).where(
                    ExplorationRouteORM.sect_id == sect_id
                ))
                await cleanup.execute(delete(HistoricalSiteORM).where(
                    HistoricalSiteORM.origin_sect_id == sect_id
                ))
                await cleanup.execute(delete(AgentORM).where(AgentORM.sect_id == sect_id))
                await cleanup.execute(delete(SectORM).where(SectORM.id == sect_id))
                await cleanup.execute(delete(PlayerORM).where(PlayerORM.id == player_id))
                await cleanup.commit()
        await engine.dispose()


@pytest.mark.asyncio
async def test_authored_perception_detection_competing_detectors_award_once(
    sprint23_migrated_postgres_session: AsyncSession,
    monkeypatch,
):
    from wuxia.application import exploration_route_traversal_service as traversal_service

    assert POSTGRES_INTEGRATION_URL is not None
    engine = create_async_engine(POSTGRES_INTEGRATION_URL)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    sect_id = None
    player_id = None
    try:
        async with factory() as setup:
            sect, first_agent, route = await _authored_route_case(setup)
            second_agent = AgentORM(
                id=uuid.uuid4(),
                sect_id=sect.id,
                name="Second detector",
                cultivation_stage=CultivationStage.CORE_FORMATION,
                qi_affinity=1.0,
                loyalty=0.8,
                traits=[],
                goals=[],
                created_at=datetime.now(UTC),
            )
            setup.add(second_agent)
            now = datetime.now(UTC)
            route.detection_kind = "clue"
            route.detection_threshold = 0
            route.detection_fact_id = uuid.uuid4()
            route.detection_author_player_id = sect.player_id
            route.detection_authored_at = now
            route.detection_fact = await _source_backed_detection_fact(setup, route)
            await setup.flush()
            sect_id, player_id = sect.id, sect.player_id

            detection_snapshot = {
                "ruleset_version": PERCEPTION_ROUTE_DETECTION_RULESET_VERSION,
                "detection_fact_id": str(route.detection_fact_id),
                "detection_kind": route.detection_kind,
                "detection_threshold": route.detection_threshold,
                "perception_state": "missing",
                "perception_value": 0,
                "detection_fact": route.detection_fact,
            }
            scheduled_at = now - timedelta(minutes=16)
            first = await _submit_authored_route(
                setup,
                sect,
                [first_agent],
                route,
                key=uuid.uuid4().hex,
                scheduled_at=scheduled_at,
                detector_agent_id=first_agent.id,
                detection_snapshot=detection_snapshot,
            )
            second = await _submit_authored_route(
                setup,
                sect,
                [second_agent],
                route,
                key=uuid.uuid4().hex,
                scheduled_at=scheduled_at,
                detector_agent_id=second_agent.id,
                detection_snapshot=detection_snapshot,
            )
            submission_ids = [first.id, second.id]
            agent_ids = [first_agent.id, second_agent.id]
            route_id = route.id
            await setup.commit()

        both_claimed = asyncio.Event()
        claimed_count = 0
        original_resolve = traversal_service._resolve_one

        async def overlapped_resolve(session, event_store, submission, now):
            nonlocal claimed_count
            claimed_count += 1
            if claimed_count == 2:
                both_claimed.set()
            await asyncio.wait_for(both_claimed.wait(), timeout=10)
            await original_resolve(session, event_store, submission, now)

        monkeypatch.setattr(traversal_service, "_resolve_one", overlapped_resolve)

        async def resolve_one():
            async with factory() as worker:
                count = await resolve_due_route_traversals(worker, limit=1)
                await worker.commit()
                return count

        assert await asyncio.wait_for(
            asyncio.gather(resolve_one(), resolve_one()), timeout=15
        ) == [1, 1]

        async with factory() as verify:
            assert await resolve_due_route_traversals(verify) == 0
            submissions = (
                await verify.scalars(
                    select(ExpeditionSubmissionORM).where(
                        ExpeditionSubmissionORM.id.in_(submission_ids)
                    )
                )
            ).all()
            assert all(row.traversal_status == "completed" for row in submissions)
            assert all(row.traversal_retry_count == 0 for row in submissions)
            by_detection_status = {
                row.traversal_result["detection"]["status"]: row for row in submissions
            }
            assert set(by_detection_status) == {"detected", "known"}
            detected = by_detection_status["detected"]
            known = by_detection_status["known"]
            detected_agent_id = uuid.UUID(
                detected.traversal_result["detection"]["detector_agent_id"]
            )
            known_agent_id = uuid.UUID(known.traversal_result["detection"]["detector_agent_id"])
            assert detected_agent_id != known_agent_id

            receipt = await verify.get(RouteDetectionRecordORM, route_id)
            assert receipt is not None
            assert receipt.detector_agent_id == detected_agent_id
            assert receipt.first_detection_event_id == detected.traversal_event_id
            growth_rows = (
                await verify.scalars(
                    select(AgentAttributeGrowthORM).where(
                        AgentAttributeGrowthORM.agent_id.in_(agent_ids),
                        AgentAttributeGrowthORM.attribute_key == "perception",
                    )
                )
            ).all()
            assert len(growth_rows) == 1
            assert growth_rows[0].agent_id == detected_agent_id
            assert growth_rows[0].source_event_id == detected.traversal_event_id
            assert growth_rows[0].gained_value == 1
            assert "perception_growth" not in known.traversal_result["detection"]
            states = (
                await verify.scalars(
                    select(AgentAttributeStateORM).where(
                        AgentAttributeStateORM.agent_id.in_(agent_ids),
                        AgentAttributeStateORM.attribute_key == "perception",
                    )
                )
            ).all()
            assert [(row.agent_id, row.current_value) for row in states] == [
                (detected_agent_id, 1)
            ]
            assert await verify.scalar(
                select(func.count())
                .select_from(RouteDetectionRecordORM)
                .where(RouteDetectionRecordORM.route_id == route_id)
            ) == 1
            events = (
                await verify.scalars(
                    select(EventORM).where(
                        EventORM.id.in_([row.traversal_event_id for row in submissions])
                    )
                )
            ).all()
            assert {
                event.context["route_detection"]["status"] for event in events
            } == {"detected", "known"}
            assert await verify.scalar(
                select(func.count())
                .select_from(EventOutboxORM)
                .where(
                    EventOutboxORM.event_id.in_(
                        [row.traversal_event_id for row in submissions]
                    )
                )
            ) == 2
    finally:
        if sect_id is not None:
            async with factory() as cleanup:
                event_ids = select(EventORM.id).where(EventORM.sect_id == sect_id)
                agent_ids_query = select(AgentORM.id).where(AgentORM.sect_id == sect_id)
                route_ids_query = select(ExplorationRouteORM.id).where(
                    ExplorationRouteORM.sect_id == sect_id
                )
                await cleanup.execute(
                    delete(ExpeditionSubmissionORM).where(
                        ExpeditionSubmissionORM.sect_id == sect_id
                    )
                )
                await cleanup.execute(
                    delete(AgentAttributeGrowthORM).where(
                        AgentAttributeGrowthORM.agent_id.in_(agent_ids_query)
                    )
                )
                await cleanup.execute(
                    delete(AgentRouteFamiliarityORM).where(
                        AgentRouteFamiliarityORM.agent_id.in_(agent_ids_query)
                    )
                )
                await cleanup.execute(
                    delete(RouteDetectionRecordORM).where(
                        RouteDetectionRecordORM.route_id.in_(route_ids_query)
                    )
                )
                await cleanup.execute(
                    delete(EventOutboxORM).where(
                        EventOutboxORM.event_id.in_(
                            select(WorldEventORM.event_id).where(
                                WorldEventORM.sect_id == sect_id
                            )
                        )
                    )
                )
                await cleanup.execute(
                    delete(WorldEventORM).where(WorldEventORM.sect_id == sect_id)
                )
                await cleanup.execute(
                    delete(EventParticipantORM).where(EventParticipantORM.event_id.in_(event_ids))
                )
                await cleanup.execute(delete(EventORM).where(EventORM.sect_id == sect_id))
                await cleanup.execute(
                    delete(ExplorationRouteORM).where(ExplorationRouteORM.sect_id == sect_id)
                )
                await cleanup.execute(
                    delete(HistoricalSiteORM).where(HistoricalSiteORM.origin_sect_id == sect_id)
                )
                await cleanup.execute(delete(AgentORM).where(AgentORM.sect_id == sect_id))
                await cleanup.execute(delete(SectORM).where(SectORM.id == sect_id))
                await cleanup.execute(delete(PlayerORM).where(PlayerORM.id == player_id))
                await cleanup.commit()
        await engine.dispose()


@pytest.mark.asyncio
async def test_expedition_submission_persists_inputs_once_per_player_key(session: AsyncSession):
    sect = await _sect(session)
    candidate = _candidate()
    site = await record_site_candidate(session, candidate, origin_sect_id=sect.id)
    submission_args = dict(
        player_id=sect.player_id,
        sect_id=sect.id,
        site_id=site.id,
        leader_agent_id=uuid.uuid4(),
        member_agent_ids=[uuid.UUID(int=701), uuid.UUID(int=702)],
        strategy="grouped",
        idempotency_key="expedition-inputs-once",
        request_hash="a" * 64,
    )

    first = await record_expedition_submission(session, **submission_args)
    replay = await record_expedition_submission(session, **submission_args)
    assert first.id == replay.id
    assert replay.member_agent_ids == [str(value) for value in submission_args["member_agent_ids"]]
    assert replay.status == "submitted"
    assert replay.resolution_status == "pending"
    assert (
        await session.scalar(
            select(func.count())
            .select_from(ExpeditionSubmissionORM)
            .where(
                ExpeditionSubmissionORM.player_id == sect.player_id,
                ExpeditionSubmissionORM.idempotency_key == "expedition-inputs-once",
            )
        )
        == 1
    )


@pytest.mark.asyncio
async def test_explicit_site_resolution_profile_persists_as_json(session: AsyncSession):
    sect = await _sect(session)
    profile = SiteResolutionProfile(
        site_name="Ashen Archive",
        danger_tier=SiteDangerTier.EARTH,
        primary_affinity="scholar",
        base_required_power=350.0,
        discovered_at=datetime(2026, 10, 14, tzinfo=UTC),
        artifacts=(
            SiteArtifactProfile(
                id=uuid.UUID(int=801),
                name="Ashen Leaf",
                mastery_affinity="scholar",
                prestige_value=12.0,
                lore_summary="A source-recorded fragment.",
            ),
        ),
        investigation_progress=25.0,
    )
    candidate = replace(_candidate(), resolution_profile=profile)

    site = await record_site_candidate(session, candidate, origin_sect_id=sect.id)
    await session.flush()
    await session.refresh(site)

    assert site.resolution_profile["site_name"] == "Ashen Archive"
    assert site.resolution_profile["danger_tier"] == "earth"
    assert site.resolution_profile["artifacts"][0]["id"] == str(uuid.UUID(int=801))


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("case", "blocker"),
    [
        ("future", "site_origin_after_simulation_date"),
        ("foreign", "site_profile_visibility_unverified"),
    ],
)
async def test_backlogged_daily_run_commits_with_blocked_expedition(
    session: AsyncSession, monkeypatch: pytest.MonkeyPatch, case: str, blocker: str
):
    sect = await _sect(session)
    origin = await _sect(session) if case == "foreign" else sect
    simulation_date = datetime.now(UTC).date() - timedelta(days=2)
    created_at = datetime.combine(
        simulation_date - timedelta(days=1), datetime.min.time(), tzinfo=UTC
    )
    await AuthService(session)._provision_founder_roster(sect_id=sect.id, created_at=created_at)
    if origin.id != sect.id:
        await AuthService(session)._provision_founder_roster(
            sect_id=origin.id, created_at=created_at
        )
    leader = await session.scalar(select(AgentORM).where(AgentORM.sect_id == sect.id).limit(1))
    origin_agent = await session.scalar(
        select(AgentORM).where(AgentORM.sect_id == origin.id).limit(1)
    )
    assert leader is not None and origin_agent is not None
    source_id = uuid.uuid4()
    site = HistoricalSiteORM(
        id=uuid.uuid4(),
        source_event_id=source_id,
        site_kind="archive_ruin",
        source_subject_id=uuid.uuid4(),
        region_id=uuid.uuid4(),
        origin_sect_id=origin.id,
        visibility_scope="world" if case == "foreign" else "private",
        lifecycle_state="ruined",
        version=1,
        resolution_profile=SiteResolutionProfile(
            site_name="Archive",
            danger_tier=SiteDangerTier.MORTAL,
            primary_affinity="fire",
            base_required_power=10.0,
            discovered_at=created_at,
            artifacts=(),
            investigation_progress=0.0,
        ).to_payload(),
        created_at=created_at,
    )
    source_date = simulation_date + timedelta(days=1) if case == "future" else simulation_date
    event_store = PostgresEventStore(lambda: session, outbox=EventOutbox(lambda: session))
    await event_store.append_many_in_session(
        session,
        [
            CanonicalDiscoveryEvent(
                meta=EventMetadata(
                    event_id=source_id,
                    stream_id=origin.id,
                    actor_id=origin_agent.id,
                    sect_id=origin.id,
                    occurred_at=created_at,
                    simulation_date=source_date,
                ),
                payload={"site_id": str(site.id)},
            )
        ],
    )
    session.add(site)
    await session.flush()
    submission = ExpeditionSubmissionORM(
        id=uuid.uuid4(),
        player_id=sect.player_id,
        sect_id=sect.id,
        site_id=site.id,
        leader_agent_id=leader.id,
        member_agent_ids=[str(leader.id)],
        strategy="grouped",
        idempotency_key=str(uuid.uuid4()),
        request_hash="b" * 64,
        status="submitted",
        resolution_status="pending",
        submitted_at=datetime.now(UTC),
    )
    session.add(submission)
    await session.commit()

    original = ChronicleService.generate_with_context

    async def offline_narration(service, **kwargs):
        kwargs["allow_llm"] = False
        return await original(service, **kwargs)

    monkeypatch.setattr(ChronicleService, "generate_with_context", offline_narration)
    queued = await DailySimulationScheduler(session).enqueue(
        sect_id=sect.id, simulation_date=simulation_date
    )
    worker = DailySimulationWorker(session, resolve_expeditions=True)
    run = await worker.get_run(run_id=queued.run_id)
    assert run is not None
    run.status = "running"
    await worker.commit_and_finalize(run=run)
    await session.refresh(submission)
    assert run.status == "completed"
    assert run.committed_at is not None
    assert submission.resolution_status == "pending"
    assert submission.resolution_blockers == [blocker]
    assert submission.resolution_event_id is None
    assert (
        await session.scalar(
            select(func.count())
            .select_from(WorldEventORM)
            .where(WorldEventORM.sect_id == sect.id, WorldEventORM.kind == "daily.agent.action")
        )
        > 0
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("case", "blocker"),
    [
        ("ready", None),
        ("ready_unscoped", None),
        ("future", "site_origin_after_simulation_date"),
        ("undated", "site_origin_canonical_date_missing"),
        ("missing", "site_origin_canonical_date_missing"),
        ("wrong_source_sect", "site_origin_canonical_date_missing"),
        ("foreign_world", "site_profile_visibility_unverified"),
        ("foreign_regional", "site_profile_visibility_unverified"),
        ("foreign_private", "private_site_ownership_changed"),
    ],
)
async def test_expedition_resolution_replay_materializes_once_with_provenance(
    sprint20_migrated_postgres_session: AsyncSession,
    case: str,
    blocker: str | None,
):
    session = sprint20_migrated_postgres_session
    sect = await _sect(session)
    origin = (
        await _sect(session) if case.startswith("foreign_") or case == "wrong_source_sect" else sect
    )
    now = datetime.now(UTC)
    simulation_date = now.date()
    origin_date = simulation_date + timedelta(days=1) if case == "future" else simulation_date
    await _committed_run(session, sect.id, simulation_date)
    agent = AgentORM(
        id=uuid.uuid4(),
        sect_id=sect.id,
        name="Expedition leader",
        cultivation_stage=CultivationStage.CORE_FORMATION,
        qi_affinity=1.0,
        loyalty=0.8,
        traits=[],
        goals=[],
        created_at=now,
    )
    companion = AgentORM(
        id=uuid.uuid4(),
        sect_id=sect.id,
        name="Expedition companion",
        cultivation_stage=CultivationStage.CORE_FORMATION,
        qi_affinity=1.0,
        loyalty=0.8,
        traits=[],
        goals=[],
        created_at=now,
    )
    origin_agent = agent
    if origin.id != sect.id:
        origin_agent = AgentORM(
            id=uuid.uuid4(),
            sect_id=origin.id,
            name="Site originator",
            cultivation_stage=CultivationStage.QI_CONDENSATION,
            qi_affinity=1.0,
            loyalty=0.8,
            traits=[],
            goals=[],
            created_at=now,
        )
        session.add(origin_agent)
    artifact_id = uuid.uuid4()
    site = HistoricalSiteORM(
        id=uuid.uuid4(),
        source_event_id=uuid.uuid4(),
        site_kind="archive_ruin",
        source_subject_id=uuid.uuid4(),
        region_id=uuid.uuid4(),
        origin_sect_id=sect.id if case == "wrong_source_sect" else origin.id,
        visibility_scope=(
            case.removeprefix("foreign_") if case.startswith("foreign_") else "private"
        ),
        lifecycle_state="ruined",
        version=1,
        resolution_profile=SiteResolutionProfile(
            site_name="Ashen Archive",
            danger_tier=SiteDangerTier.MORTAL,
            primary_affinity="fire",
            base_required_power=10.0,
            discovered_at=now,
            artifacts=(
                SiteArtifactProfile(
                    id=artifact_id,
                    name="Ashen Leaf",
                    mastery_affinity="fire",
                    prestige_value=5.0,
                    lore_summary="A source-recorded fragment.",
                ),
            ),
            investigation_progress=25.0,
        ).to_payload(),
        created_at=now,
    )
    source_event_id = site.source_event_id
    source_context = {
        "source": "integration_site_fixture",
        "site_id": str(site.id),
    }
    session.add(
        EventORM(
            id=source_event_id,
            sect_id=origin.id,
            event_type=EventType.DISCOVERY,
            severity=0.5,
            context=source_context,
            occurred_at=now,
            simulation_date=origin_date,
        )
    )
    await session.flush()
    source_store = PostgresEventStore(
        lambda: session,
        outbox=EventOutbox(lambda: session),
    )
    await source_store.append_many_in_session(
        session,
        [
            CanonicalDiscoveryEvent(
                meta=EventMetadata(
                    event_id=source_event_id,
                    stream_id=origin.id,
                    actor_id=origin_agent.id,
                    sect_id=origin.id,
                    occurred_at=now,
                    simulation_date=origin_date,
                ),
                payload=source_context,
            )
        ],
    )
    if case == "undated":
        source_row = await session.scalar(
            select(WorldEventORM).where(WorldEventORM.event_id == source_event_id)
        )
        assert source_row is not None
        source_row.simulation_date = None
    elif case == "missing":
        site.source_event_id = uuid.uuid4()
    submission = ExpeditionSubmissionORM(
        id=uuid.uuid4(),
        player_id=sect.player_id,
        sect_id=sect.id,
        site_id=site.id,
        leader_agent_id=agent.id,
        recovery_agent_id=agent.id,
        member_agent_ids=[str(agent.id), str(companion.id)],
        strategy="grouped",
        idempotency_key=f"replay-{uuid.uuid4()}",
        request_hash="b" * 64,
        status="submitted",
        resolution_status="pending",
        submitted_at=now,
    )
    session.add_all((agent, companion, site))
    await session.flush()
    session.add(submission)
    await session.commit()

    service = ExpeditionResolutionService(session)
    run_kwargs = (
        {} if case == "ready_unscoped" else {"sect_id": sect.id, "simulation_date": simulation_date}
    )
    resolved = await service.resolve_pending(
        limit=10, submission_ids=(submission.id,), **run_kwargs
    )
    if blocker is not None:
        assert resolved == 0
        await session.commit()
        await session.refresh(submission)
        assert submission.resolution_status == "pending"
        assert submission.resolution_blockers == [blocker]
        assert submission.resolution_event_id is None
        assert site.lifecycle_state == "ruined"
        resolution_id = uuid.uuid5(submission.id, "expedition-resolved-v1")
        assert (
            await session.scalar(
                select(func.count())
                .select_from(WorldEventORM)
                .where(WorldEventORM.event_id == resolution_id)
            )
            == 0
        )
        assert await session.get(EventORM, resolution_id) is None
        assert (
            await session.scalar(
                select(func.count())
                .select_from(EventOutboxORM)
                .where(EventOutboxORM.event_id == resolution_id)
            )
            == 0
        )
        assert (
            await session.scalar(
                select(func.count())
                .select_from(RelationshipChangeORM)
                .where(RelationshipChangeORM.sect_id == sect.id)
            )
            == 0
        )
        assert (
            await session.scalar(
                select(func.count())
                .select_from(MemoryORM)
                .where(MemoryORM.agent_id.in_((agent.id, companion.id)))
            )
            == 0
        )
        if case != "future":
            assert (
                await service.resolve_pending(
                    limit=10,
                    submission_ids=(submission.id,),
                    sect_id=sect.id,
                    simulation_date=simulation_date,
                )
                == 0
            )
            return
        simulation_date += timedelta(days=1)
        assert (
            await service.resolve_pending(
                limit=10,
                submission_ids=(submission.id,),
                sect_id=sect.id,
                simulation_date=simulation_date,
            )
            == 1
        )
    else:
        assert resolved == 1
    await session.commit()
    assert await service.resolve_pending(limit=10, submission_ids=(submission.id,)) == 0

    await session.refresh(submission)
    await session.refresh(site)
    assert submission.resolution_status == "resolved"
    assert submission.resolution_event_id == uuid.uuid5(submission.id, "expedition-resolved-v1")
    assert submission.discovery_event_ids
    discovery_event_id = uuid.UUID(submission.discovery_event_ids[0])
    discovery_event = await session.get(EventORM, discovery_event_id)
    assert discovery_event is not None
    recovered_artifact_ids = [str(artifact_id)]
    assert discovery_event.context["recovery_agent_id"] == str(agent.id)
    assert discovery_event.context["recovery_investigation"] == {
        "agent_id": str(agent.id),
        "status": "completed",
        "evidence_artifact_ids": recovered_artifact_ids,
    }
    assert discovery_event.context["recovery_contributor_agent_ids"] == [str(agent.id)]
    assert (
        await session.scalar(
            select(EventParticipantORM.role).where(
                EventParticipantORM.event_id == discovery_event_id,
                EventParticipantORM.agent_id == agent.id,
            )
        )
        == EventParticipantRole.INITIATOR
    )
    contributor_ids = [
        uuid.UUID(value) for value in discovery_event.context["recovery_contributor_agent_ids"]
    ]
    assert contributor_ids
    for contributor_id in contributor_ids:
        assert (
            await session.scalar(
                select(AgentAttributeStateORM.current_value).where(
                    AgentAttributeStateORM.agent_id == contributor_id,
                    AgentAttributeStateORM.attribute_key == "discovery",
                )
            )
            == 1
        )
        assert (
            await session.scalar(
                select(func.count())
                .select_from(AgentAttributeGrowthORM)
                .where(
                    AgentAttributeGrowthORM.agent_id == contributor_id,
                    AgentAttributeGrowthORM.attribute_key == "discovery",
                    AgentAttributeGrowthORM.source_event_id == discovery_event_id,
                )
            )
            == 1
        )
    assert site.lifecycle_state == "recovered"
    assert site.version == 2
    assert site.last_transition_event_id == uuid.uuid5(
        submission.resolution_event_id,
        f"historical-site-evolution-v1:{site.id}:recovered",
    )
    assert submission.outcome["site_source_event_id"] == str(site.source_event_id)
    assert submission.outcome["request_hash"] == "b" * 64
    assert submission.outcome["recovery_agent_id"] == str(agent.id)
    assert submission.outcome["recovery_investigation"] == {
        "agent_id": str(agent.id),
        "status": "completed",
        "evidence_artifact_ids": [str(artifact_id)],
    }
    assert submission.outcome["deterministic_adjustments"]["discovery_input"] == {
        "ruleset_version": "discovery_expedition_investigator_v2",
        "recovery_agent_id": str(agent.id),
        "recovery_investigation": {
            "agent_id": str(agent.id),
            "status": "completed",
            "evidence_artifact_ids": [str(artifact_id)],
        },
        "value": 0,
    }
    assert submission.outcome["site_source_event_id"] == str(site.source_event_id)
    assert submission.outcome["artifacts_acquired"]
    assert "story_issue" not in submission.outcome
    resolution_event = await session.get(EventORM, submission.resolution_event_id)
    assert resolution_event is not None
    assert resolution_event.simulation_date == simulation_date
    assert (
        resolution_event.context["relationship_impact"] == submission.outcome["relationship_impact"]
    )
    canonical_resolution = await session.scalar(
        select(WorldEventORM).where(WorldEventORM.event_id == submission.resolution_event_id)
    )
    assert (
        canonical_resolution.payload["relationship_impact"]
        == submission.outcome["relationship_impact"]
    )
    assert (
        await session.scalar(
            select(func.count())
            .select_from(StoryIssueThreadEventORM)
            .where(StoryIssueThreadEventORM.event_id == submission.resolution_event_id)
        )
        == 0
    )
    assert submission.outcome["deterministic_adjustments"]["random_roll"] == 0.0
    assert len(submission.outcome["relationship_impact"]["pairs"]) == 1
    assert submission.outcome["relationship_impact"]["pairs"][0]["source_delta"] == 15
    assert (
        await session.scalar(
            select(func.count())
            .select_from(EventORM)
            .where(
                EventORM.id == submission.resolution_event_id,
            )
        )
        == 1
    )
    assert (
        await session.scalar(
            select(func.count())
            .select_from(WorldEventORM)
            .where(
                WorldEventORM.event_id == submission.resolution_event_id,
            )
        )
        == 1
    )
    assert (
        await session.scalar(
            select(func.count())
            .select_from(EventOutboxORM)
            .where(
                EventOutboxORM.event_id == submission.resolution_event_id,
            )
        )
        == 1
    )
    assert (
        await session.scalar(
            select(func.count())
            .select_from(MemoryORM)
            .where(
                MemoryORM.source_event_id == submission.resolution_event_id,
                MemoryORM.agent_id.in_((agent.id, companion.id)),
            )
        )
        == 2
    )
    assert (
        await session.scalar(
            select(func.count())
            .select_from(RelationshipChangeORM)
            .where(
                RelationshipChangeORM.relationship_event_id.in_(
                    [
                        pair["event_id"]
                        for pair in submission.outcome["relationship_impact"]["pairs"]
                    ]
                )
            )
        )
        == 2
    )


@pytest.mark.asyncio
async def test_discovery_growth_postgres_replay_cap_rollback_and_owner_isolation(
    sprint20_migrated_postgres_session: AsyncSession,
):
    session = sprint20_migrated_postgres_session
    sect = await _sect(session)
    sect_id = sect.id
    agent = AgentORM(
        id=uuid.uuid4(),
        sect_id=sect_id,
        name="Evidence investigator",
        cultivation_stage=CultivationStage.CORE_FORMATION,
        qi_affinity=1.0,
        loyalty=0.8,
        traits=[],
        goals=[],
        created_at=datetime.now(UTC),
    )
    agent_id = agent.id
    session.add(agent)
    await session.flush()
    session.add(
        AgentAttributeStateORM(
            agent_id=agent_id,
            attribute_key="wisdom",
            current_value=5,
        )
    )
    first_event_id = await _recovery_evidence_event(
        session,
        sect_id=sect_id,
        agent_id=agent_id,
        discovery_input_value=0,
    )

    assert await record_expedition_discovery_growth(session, first_event_id) == 1
    assert await record_expedition_discovery_growth(session, first_event_id) == 0

    second_event_id = await _recovery_evidence_event(
        session,
        sect_id=sect_id,
        agent_id=agent_id,
        discovery_input_value=1,
    )
    assert await record_expedition_discovery_growth(session, second_event_id) == 1
    assert (
        await session.scalar(
            select(AgentAttributeStateORM.current_value).where(
                AgentAttributeStateORM.agent_id == agent_id,
                AgentAttributeStateORM.attribute_key == "discovery",
            )
        )
        == 2
    )
    assert (
        await session.scalar(
            select(AgentAttributeStateORM.current_value).where(
                AgentAttributeStateORM.agent_id == agent_id,
                AgentAttributeStateORM.attribute_key == "wisdom",
            )
        )
        == 5
    )

    rollback = await session.begin_nested()
    rollback_event_id = await _recovery_evidence_event(
        session,
        sect_id=sect_id,
        agent_id=agent_id,
        discovery_input_value=2,
    )
    assert await record_expedition_discovery_growth(session, rollback_event_id) == 1
    await rollback.rollback()
    session.expire_all()
    assert (
        await session.scalar(
            select(func.count())
            .select_from(AgentAttributeGrowthORM)
            .where(AgentAttributeGrowthORM.source_event_id == rollback_event_id)
        )
        == 0
    )

    cap_agent = AgentORM(
        id=uuid.uuid4(),
        sect_id=sect_id,
        name="Capped investigator",
        cultivation_stage=CultivationStage.CORE_FORMATION,
        qi_affinity=1.0,
        loyalty=0.8,
        traits=[],
        goals=[],
        created_at=datetime.now(UTC),
    )
    cap_agent_id = cap_agent.id
    session.add(cap_agent)
    await session.flush()
    session.add(
        AgentAttributeStateORM(
            agent_id=cap_agent_id,
            attribute_key="discovery",
            current_value=100,
        )
    )
    cap_event_id = await _recovery_evidence_event(
        session,
        sect_id=sect_id,
        agent_id=cap_agent_id,
        discovery_input_value=100,
    )
    assert await record_expedition_discovery_growth(session, cap_event_id) == 0
    assert (
        await session.scalar(
            select(func.count())
            .select_from(AgentAttributeGrowthORM)
            .where(AgentAttributeGrowthORM.source_event_id == cap_event_id)
        )
        == 0
    )

    foreign_sect = await _sect(session)
    foreign_agent = AgentORM(
        id=uuid.uuid4(),
        sect_id=foreign_sect.id,
        name="Foreign investigator",
        cultivation_stage=CultivationStage.CORE_FORMATION,
        qi_affinity=1.0,
        loyalty=0.8,
        traits=[],
        goals=[],
        created_at=datetime.now(UTC),
    )
    session.add(foreign_agent)
    await session.flush()
    foreign_event_id = await _recovery_evidence_event(
        session,
        sect_id=sect_id,
        agent_id=foreign_agent.id,
        discovery_input_value=0,
    )
    with pytest.raises(ValueError, match="not in the source event's sect"):
        await record_expedition_discovery_growth(session, foreign_event_id)


@pytest.mark.asyncio
async def test_discovery_growth_postgres_concurrent_same_event_is_exactly_once(
    sprint20_migrated_postgres_session: AsyncSession,
):
    assert POSTGRES_INTEGRATION_URL is not None
    engine = create_async_engine(POSTGRES_INTEGRATION_URL, echo=False)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with factory() as setup:
            sect = await _sect(setup)
            agent = AgentORM(
                id=uuid.uuid4(),
                sect_id=sect.id,
                name="Concurrent investigator",
                cultivation_stage=CultivationStage.CORE_FORMATION,
                qi_affinity=1.0,
                loyalty=0.8,
                traits=[],
                goals=[],
                created_at=datetime.now(UTC),
            )
            setup.add(agent)
            await setup.flush()
            event_id = await _recovery_evidence_event(
                setup,
                sect_id=sect.id,
                agent_id=agent.id,
                discovery_input_value=0,
            )
            await setup.commit()

        async def award() -> int:
            async with factory() as writer:
                recorded = await record_expedition_discovery_growth(writer, event_id)
                await writer.commit()
                return recorded

        assert sorted(await asyncio.gather(award(), award())) == [0, 1]
        async with factory() as verify:
            assert (
                await verify.scalar(
                    select(AgentAttributeStateORM.current_value).where(
                        AgentAttributeStateORM.agent_id == agent.id,
                        AgentAttributeStateORM.attribute_key == "discovery",
                    )
                )
                == 1
            )
            assert (
                await verify.scalar(
                    select(func.count())
                    .select_from(AgentAttributeGrowthORM)
                    .where(AgentAttributeGrowthORM.source_event_id == event_id)
                )
                == 1
            )
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_concurrent_expeditions_serialize_discovery_for_shared_investigator(
    sprint20_migrated_postgres_session: AsyncSession,
):
    assert POSTGRES_INTEGRATION_URL is not None
    engine = create_async_engine(POSTGRES_INTEGRATION_URL, echo=False)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with factory() as setup:
            sect = await _sect(setup)
            now = datetime.now(UTC)
            simulation_date = now.date()
            await _committed_run(setup, sect.id, simulation_date)
            agent = AgentORM(
                id=uuid.uuid4(),
                sect_id=sect.id,
                name="Shared recovery investigator",
                cultivation_stage=CultivationStage.CORE_FORMATION,
                qi_affinity=1.0,
                loyalty=0.8,
                traits=[],
                goals=[],
                created_at=now,
            )
            setup.add(agent)
            await setup.flush()
            source_store = PostgresEventStore(
                lambda: setup,
                outbox=EventOutbox(lambda: setup),
            )
            submissions: list[ExpeditionSubmissionORM] = []
            for index in range(2):
                site_id = uuid.uuid4()
                source_event_id = uuid.uuid4()
                artifact_id = uuid.uuid4()
                source_context = {
                    "source": "concurrent_expedition_fixture",
                    "site_id": str(site_id),
                }
                site = HistoricalSiteORM(
                    id=site_id,
                    source_event_id=source_event_id,
                    site_kind="archive_ruin",
                    source_subject_id=uuid.uuid4(),
                    region_id=uuid.uuid4(),
                    origin_sect_id=sect.id,
                    visibility_scope="private",
                    lifecycle_state="ruined",
                    version=1,
                    resolution_profile=SiteResolutionProfile(
                        site_name=f"Concurrent Archive {index}",
                        danger_tier=SiteDangerTier.MORTAL,
                        primary_affinity="fire",
                        base_required_power=10.0,
                        discovered_at=now,
                        artifacts=(
                            SiteArtifactProfile(
                                id=artifact_id,
                                name=f"Archive Leaf {index}",
                                mastery_affinity="fire",
                                prestige_value=5.0,
                                lore_summary="A source-recorded fragment.",
                            ),
                        ),
                        investigation_progress=25.0,
                    ).to_payload(),
                    created_at=now,
                )
                setup.add(
                    EventORM(
                        id=source_event_id,
                        sect_id=sect.id,
                        event_type=EventType.DISCOVERY,
                        severity=0.5,
                        context=source_context,
                        occurred_at=now,
                        simulation_date=simulation_date,
                    )
                )
                await setup.flush()
                await source_store.append_many_in_session(
                    setup,
                    [
                        CanonicalDiscoveryEvent(
                            meta=EventMetadata(
                                event_id=source_event_id,
                                stream_id=sect.id,
                                actor_id=agent.id,
                                sect_id=sect.id,
                                occurred_at=now,
                                simulation_date=simulation_date,
                            ),
                            payload=source_context,
                        )
                    ],
                )
                submission = ExpeditionSubmissionORM(
                    id=uuid.uuid4(),
                    player_id=sect.player_id,
                    sect_id=sect.id,
                    site_id=site.id,
                    leader_agent_id=agent.id,
                    recovery_agent_id=agent.id,
                    member_agent_ids=[str(agent.id)],
                    strategy="grouped",
                    idempotency_key=f"concurrent-{uuid.uuid4()}",
                    request_hash="c" * 64,
                    status="submitted",
                    resolution_status="pending",
                    submitted_at=now,
                )
                setup.add(site)
                await setup.flush()
                setup.add(submission)
                submissions.append(submission)
            await setup.commit()

        async def resolve(submission_id: uuid.UUID) -> int:
            async with factory() as resolver, resolver.begin():
                service = ExpeditionResolutionService(resolver)
                return await service.resolve_pending(
                    limit=1,
                    submission_ids=(submission_id,),
                    sect_id=sect.id,
                    simulation_date=simulation_date,
                )

        assert await asyncio.gather(*(resolve(item.id) for item in submissions)) == [1, 1]

        async with factory() as verify:
            assert (
                await verify.scalar(
                    select(AgentAttributeStateORM.current_value).where(
                        AgentAttributeStateORM.agent_id == agent.id,
                        AgentAttributeStateORM.attribute_key == "discovery",
                    )
                )
                == 2
            )
            growths = list(
                (
                    await verify.scalars(
                        select(AgentAttributeGrowthORM)
                        .where(
                            AgentAttributeGrowthORM.agent_id == agent.id,
                            AgentAttributeGrowthORM.attribute_key == "discovery",
                        )
                        .order_by(AgentAttributeGrowthORM.previous_value)
                    )
                ).all()
            )
            assert [growth.previous_value for growth in growths] == [0, 1]
            assert [growth.new_value for growth in growths] == [1, 2]
    finally:
        await engine.dispose()


@pytest.mark.parametrize(
    ("family", "facts", "expected_state"),
    [
        (
            SiteOriginFamily.DISCOVERY,
            {"verification_state": "verified"},
            SiteLifecycleState.ACTIVE,
        ),
        (
            SiteOriginFamily.COLLAPSE,
            {"collapse_state": "committed", "terminal": True},
            SiteLifecycleState.RUINED,
        ),
        (
            SiteOriginFamily.WAR,
            {"resolution_state": "committed", "site_impact": "damage"},
            SiteLifecycleState.DECLINING,
        ),
        (
            SiteOriginFamily.MIGRATION,
            {"settlement_state": "established"},
            SiteLifecycleState.ACTIVE,
        ),
    ],
)
@pytest.mark.asyncio
async def test_approved_site_origin_events_project_and_replay_once(
    session: AsyncSession,
    family,
    facts,
    expected_state,
):
    sect = await _sect(session)
    await _committed_run(session, sect.id, datetime.now(UTC).date())
    await session.commit()
    subject_id = uuid.uuid4()
    region_id = uuid.uuid4()
    producer = SiteOriginEventProducer(session)
    idempotency_key = f"site-origin-{family.value}-{uuid.uuid4()}"
    producer_args = dict(
        family=family,
        actor_id=sect.player_id,
        sect_id=sect.id,
        idempotency_key=idempotency_key,
        subject_id=subject_id,
        region_id=region_id,
        visibility_scope=VisibilityScope.PRIVATE,
        public_exposure=False,
        source_facts=facts,
        occurred_at=datetime.now(UTC),
    )
    source_id = await producer.record_source_outcome(**producer_args)
    assert await producer.record_source_outcome(**producer_args) == source_id

    source_outbox = await session.scalar(
        select(EventOutboxORM).where(EventOutboxORM.event_id == source_id)
    )
    assert source_outbox is not None
    assert (
        source_outbox.kind
        == {
            SiteOriginFamily.DISCOVERY: "discovery.verified",
            SiteOriginFamily.COLLAPSE: "sect.collapse",
            SiteOriginFamily.WAR: "war.resolved",
            SiteOriginFamily.MIGRATION: "migration.settled",
        }[family]
    )
    assert source_outbox.status == "pending"
    processed = await process_pending_site_origin_projections(
        session,
        source_event_ids=(source_id,),
    )
    await session.refresh(source_outbox)
    assert processed == 1, (source_outbox.status, source_outbox.last_error)
    origin_event_id = uuid.uuid5(source_id, f"historical-site-origin-v1:{family.value}")
    origin_event = await session.scalar(
        select(WorldEventORM).where(WorldEventORM.event_id == origin_event_id)
    )
    assert origin_event is not None
    assert origin_event.kind == f"historical_site.origin.{family.value}"
    assert origin_event.metadata_json["causation_id"] == str(source_id)
    site = await session.scalar(
        select(HistoricalSiteORM).where(HistoricalSiteORM.source_event_id == origin_event_id)
    )
    assert site is not None
    assert site.origin_family == family.value
    assert site.lifecycle_state == expected_state.value
    await session.commit()
    assert (
        await process_pending_site_origin_projections(
            session,
            source_event_ids=(source_id,),
        )
        == 0
    )
    assert (
        await session.scalar(
            select(func.count())
            .select_from(HistoricalSiteORM)
            .where(
                HistoricalSiteORM.source_event_id == origin_event_id,
            )
        )
        == 1
    )
    assert (
        await session.scalar(
            select(func.count())
            .select_from(EventOutboxORM)
            .where(EventOutboxORM.event_id == site.last_transition_event_id)
        )
        == 1
    )


@pytest.mark.asyncio
async def test_generic_discovery_and_conflict_events_never_create_sites(session: AsyncSession):
    sect = await _sect(session)
    await _committed_run(session, sect.id, datetime.now(UTC).date())
    await session.commit()
    now = datetime.now(UTC)
    subject_id, region_id = uuid.uuid4(), uuid.uuid4()
    facts = {
        "family": "discovery",
        "verification_state": "verified",
        "subject_id": str(subject_id),
        "origin_sect_id": str(sect.id),
        "region_id": str(region_id),
        "visibility_scope": "private",
        "public_exposure": False,
    }
    factory = async_sessionmaker(session.bind, expire_on_commit=False)
    store = PostgresEventStore(factory, outbox=EventOutbox(factory))
    generic_discovery_id, generic_conflict_id = uuid.uuid4(), uuid.uuid4()
    await store.append_many(
        [
            CanonicalDiscoveryEvent(
                meta=EventMetadata(
                    event_id=generic_discovery_id,
                    stream_id=sect.id,
                    actor_id=sect.player_id,
                    sect_id=sect.id,
                    occurred_at=now,
                ),
                payload={"site_origin_facts": facts},
            ),
            ConflictEvent(
                meta=EventMetadata(
                    event_id=generic_conflict_id,
                    stream_id=sect.id,
                    actor_id=sect.player_id,
                    sect_id=sect.id,
                    occurred_at=now,
                ),
                payload={
                    "site_origin_facts": {
                        **facts,
                        "family": "war",
                        "resolution_state": "committed",
                        "site_impact": "destruction",
                    }
                },
            ),
        ]
    )

    assert (
        await process_pending_site_origin_projections(
            session,
            source_event_ids=(generic_discovery_id, generic_conflict_id),
        )
        == 0
    )
    assert (
        await session.scalar(
            select(func.count())
            .select_from(HistoricalSiteORM)
            .where(
                HistoricalSiteORM.source_subject_id == subject_id,
            )
        )
        == 0
    )
    assert (
        await session.scalar(
            select(func.count())
            .select_from(EventOutboxORM)
            .where(
                EventOutboxORM.event_id.in_((generic_discovery_id, generic_conflict_id)),
                EventOutboxORM.status == "pending",
            )
        )
        == 2
    )


@pytest.mark.asyncio
async def test_origin_source_writer_rejects_unverified_discovery(session: AsyncSession):
    sect = await _sect(session)
    await session.commit()
    with pytest.raises(ValueError, match="do not qualify"):
        await SiteOriginEventProducer(session).record_source_outcome(
            family=SiteOriginFamily.DISCOVERY,
            actor_id=sect.player_id,
            sect_id=sect.id,
            idempotency_key=f"unverified-{uuid.uuid4()}",
            subject_id=uuid.uuid4(),
            region_id=uuid.uuid4(),
            visibility_scope=VisibilityScope.PRIVATE,
            public_exposure=False,
            source_facts={"verification_state": "claimed"},
            occurred_at=datetime.now(UTC),
        )
    assert (
        await session.scalar(
            select(func.count())
            .select_from(WorldEventORM)
            .where(
                WorldEventORM.sect_id == sect.id,
                WorldEventORM.kind == "discovery.verified",
            )
        )
        == 0
    )


async def _authored_route_case(
    session: AsyncSession,
) -> tuple[SectORM, AgentORM, ExplorationRouteORM]:
    sect = await _sect(session)
    now = datetime.now(UTC)
    source_event_id = uuid.uuid4()
    candidate = replace(_candidate(), source_event_id=source_event_id)
    session.add(
        WorldEventORM(
            event_id=source_event_id,
            stream_id=sect.id,
            stream_version=1,
            kind="world.disaster.occurred",
            actor_id=sect.player_id,
            sect_id=sect.id,
            occurred_at=now,
            simulation_date=now.date(),
            payload={"site_origin_facts": {
                "family": "disaster",
                "subject_id": str(candidate.source_subject_id),
                "region_id": str(candidate.region_id),
                "origin_sect_id": str(sect.id),
                "visibility_scope": "private",
                "impact_state": "committed",
                "site_impact": "destruction",
            }},
            metadata_json={"idempotency_key": f"source-{source_event_id}"},
        )
    )
    await session.flush()
    site = await record_site_candidate(session, candidate, origin_sect_id=sect.id)
    site.lifecycle_state = SiteLifecycleState.RUINED.value
    site.resolution_profile = {"profile_version": 1}

    agent = AgentORM(
        id=uuid.uuid4(),
        sect_id=sect.id,
        name="Route traverser",
        cultivation_stage=CultivationStage.CORE_FORMATION,
        qi_affinity=1.0,
        loyalty=0.8,
        traits=[],
        goals=[],
        created_at=now,
    )
    route = ExplorationRouteORM(
        id=uuid.uuid4(),
        sect_id=sect.id,
        site_id=site.id,
        author_player_id=sect.player_id,
        route_version=1,
        base_duration_seconds=900,
        traversable=True,
        created_at=now,
    )
    session.add_all((agent, route))
    await session.flush()
    return sect, agent, route


async def _source_backed_detection_fact(
    session: AsyncSession, route: ExplorationRouteORM
) -> dict[str, object]:
    from wuxia.domain.agents.route_detection import site_origin_detection_fact

    site = await session.get(HistoricalSiteORM, route.site_id)
    assert site is not None
    source = await session.scalar(
        select(WorldEventORM).where(WorldEventORM.event_id == site.source_event_id)
    )
    assert source is not None
    return site_origin_detection_fact(
        source_event_id=source.event_id,
        source_event_kind=source.kind,
        source_sect_id=source.sect_id,
        source_payload=source.payload,
        sect_id=route.sect_id,
        subject_id=site.source_subject_id,
        region_id=site.region_id,
        origin_family=site.origin_family,
        visibility_scope=site.visibility_scope,
    )


async def _submit_authored_route(
    session: AsyncSession,
    sect: SectORM,
    agents: list[AgentORM],
    route: ExplorationRouteORM,
    *,
    key: str,
    scheduled_at: datetime,
    detector_agent_id: uuid.UUID | None = None,
    detection_snapshot: dict[str, object] | None = None,
) -> ExpeditionSubmissionORM:
    from wuxia.domain.agents.route_traversal import effective_route_duration

    participants = []
    for agent in agents:
        state = await session.get(AgentAttributeStateORM, (agent.id, "exploration"))
        familiar = await session.get(AgentRouteFamiliarityORM, (agent.id, route.id))
        value = state.current_value if state is not None else None
        participants.append({
            "agent_id": str(agent.id),
            "exploration_state": "recorded" if value is not None else "missing",
            "exploration_snapshot": value,
            "effective_duration_seconds": effective_route_duration(
                route.base_duration_seconds, value or 0
            ),
            "familiar_before": familiar is not None,
        })
    duration = max(participant["effective_duration_seconds"] for participant in participants)
    snapshot = {
        "ruleset_version": EXPLORATION_ROUTE_RULESET_VERSION,
        "route_id": str(route.id),
        "route_version": route.route_version,
        "base_duration_seconds": route.base_duration_seconds,
        "group_policy": "slowest_traverser",
        "scheduled_duration_seconds": duration,
        "saved_duration_seconds": route.base_duration_seconds - duration,
        "scheduled_at": scheduled_at.isoformat(),
        "participants": participants,
    }
    return await record_expedition_submission(
        session,
        player_id=sect.player_id,
        sect_id=sect.id,
        site_id=route.site_id,
        leader_agent_id=agents[0].id,
        member_agent_ids=[agent.id for agent in agents],
        strategy="grouped",
        idempotency_key=key,
        request_hash="a" * 64,
        route_id=route.id,
        route_version=route.route_version,
        route_snapshot=snapshot,
        detector_agent_id=detector_agent_id,
        detection_snapshot=detection_snapshot,
        traversal_expected_return_at=scheduled_at + timedelta(seconds=duration),
    )


@pytest.mark.asyncio
async def test_authored_route_traversal_is_atomic_and_familiarity_prevents_repeat_growth(
    sprint22_migrated_postgres_session: AsyncSession,
):
    session = sprint22_migrated_postgres_session
    sect, agent, route = await _authored_route_case(session)

    async def _submit(key: str) -> ExpeditionSubmissionORM:
        scheduled_at = datetime.now(UTC) - timedelta(minutes=16)
        return await _submit_authored_route(
            session, sect, [agent], route, key=key, scheduled_at=scheduled_at
        )

    first = await _submit(f"route-first-{uuid.uuid4()}")
    await session.flush()
    due_at = datetime.now(UTC) + timedelta(seconds=5)
    assert await resolve_due_route_traversals(session, now=due_at) == 1
    assert first.traversal_status == "completed"
    first_event_id = uuid.uuid5(first.id, "authored-route-traversal")
    assert first.traversal_event_id == first_event_id
    assert (
        await session.scalar(
            select(AgentAttributeStateORM.current_value).where(
                AgentAttributeStateORM.agent_id == agent.id,
                AgentAttributeStateORM.attribute_key == "exploration",
            )
        )
        == 1
    )
    familiarity_count = await session.scalar(
        select(func.count())
        .select_from(AgentRouteFamiliarityORM)
        .where(
            AgentRouteFamiliarityORM.agent_id == agent.id,
            AgentRouteFamiliarityORM.route_id == route.id,
        )
    )
    assert familiarity_count == 1
    assert await resolve_due_route_traversals(session, now=due_at) == 0

    second = await _submit(f"route-second-{uuid.uuid4()}")
    await session.flush()
    assert await resolve_due_route_traversals(session, now=due_at) == 1
    second_event_id = uuid.uuid5(second.id, "authored-route-traversal")
    second_event = await session.scalar(select(EventORM).where(EventORM.id == second_event_id))
    assert second.traversal_status == "completed"
    assert second_event is not None
    assert second_event.context["known_traverser_ids"] == [str(agent.id)]
    assert second_event.context["exploration_growth"] == []
    assert (
        await session.scalar(
            select(func.count())
            .select_from(AgentAttributeGrowthORM)
            .where(
                AgentAttributeGrowthORM.agent_id == agent.id,
                AgentAttributeGrowthORM.attribute_key == "exploration",
            )
        )
        == 1
    )
