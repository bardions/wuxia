"""Real Postgres checks for historical site idempotency, visibility, and owner scope."""

from __future__ import annotations

import os
import uuid
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import wuxia.infrastructure.database.orm  # noqa: F401
from wuxia.application.auth_service import AuthService
from wuxia.application.chronicle_service import ChronicleService
from wuxia.application.expedition_resolution_service import ExpeditionResolutionService
from wuxia.application.historical_site_projection import (
    process_pending_archive_fire_projections,
    process_pending_site_origin_projections,
)
from wuxia.application.simulation_service import DailySimulationScheduler, DailySimulationWorker
from wuxia.application.site_origin_producer import SiteOriginEventProducer
from wuxia.application.worker_plane import WorkerPlane, WorkerPlaneConfig
from wuxia.application.world_history_service import WorldHistoryService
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
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.expedition_submissions import ExpeditionSubmissionORM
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
    assert await list_sites_for_sect(session, sect.id) == []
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
    assert (
        projected_source.payload["site_origin_facts"]["record_source_event_id"]
        == str(record_source_event_id)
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
    session: AsyncSession,
    case: str,
    blocker: str | None,
):
    sect = await _sect(session)
    origin = (
        await _sect(session)
        if case.startswith("foreign_") or case == "wrong_source_sect"
        else sect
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
        assert await session.scalar(
            select(func.count()).select_from(EventOutboxORM).where(
                EventOutboxORM.event_id == resolution_id
            )
        ) == 0
        assert await session.scalar(
            select(func.count()).select_from(RelationshipChangeORM).where(
                RelationshipChangeORM.sect_id == sect.id
            )
        ) == 0
        assert await session.scalar(
            select(func.count()).select_from(MemoryORM).where(
                MemoryORM.agent_id.in_((agent.id, companion.id))
            )
        ) == 0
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
    assert site.lifecycle_state == "recovered"
    assert site.version == 2
    assert site.last_transition_event_id == uuid.uuid5(
        submission.resolution_event_id,
        f"historical-site-evolution-v1:{site.id}:recovered",
    )
    assert submission.outcome["site_source_event_id"] == str(site.source_event_id)
    assert submission.outcome["request_hash"] == "b" * 64
    assert submission.outcome["site_source_event_id"] == str(site.source_event_id)
    assert submission.outcome["artifacts_acquired"]
    assert "story_issue" not in submission.outcome
    resolution_event = await session.get(EventORM, submission.resolution_event_id)
    assert resolution_event is not None
    assert resolution_event.simulation_date == simulation_date
    assert resolution_event.context["relationship_impact"] == submission.outcome[
        "relationship_impact"
    ]
    canonical_resolution = await session.scalar(
        select(WorldEventORM).where(WorldEventORM.event_id == submission.resolution_event_id)
    )
    assert canonical_resolution.payload["relationship_impact"] == submission.outcome[
        "relationship_impact"
    ]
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
