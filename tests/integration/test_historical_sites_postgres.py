"""Real Postgres checks for historical site idempotency, visibility, and owner scope."""

from __future__ import annotations

import os
import uuid
from dataclasses import replace
from datetime import UTC, datetime

import pytest
import pytest_asyncio
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import wuxia.infrastructure.database.orm  # noqa: F401
from wuxia.application.world_history_service import WorldHistoryService
from wuxia.application.historical_site_projection import process_pending_archive_fire_projections
from wuxia.infrastructure.database.expedition_submissions_repository import record_expedition_submission
from wuxia.domain.event_sourcing.events import (
    ArchiveDestroyedEvent,
    EventKind,
    WorldDisasterOccurredEvent,
)
from wuxia.domain.sect.models import SectTier
from wuxia.domain.sites.source_predicates import (
    DestructionLevel,
    KnowledgeLossProfile,
    SiteArtifactProfile,
    SiteDangerTier,
    SiteCandidate,
    SiteKind,
    SiteResolutionProfile,
    VisibilityScope,
)
from wuxia.infrastructure.database.base import Base
from wuxia.infrastructure.database.historical_sites_repository import (
    list_sites_for_sect,
    record_site_candidate,
)
from wuxia.infrastructure.database.orm.historical_sites import HistoricalSiteORM
from wuxia.infrastructure.database.orm.expedition_submissions import ExpeditionSubmissionORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.sects import SectORM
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
    player = PlayerORM(id=uuid.uuid4(), username=f"p{suffix}", email=f"{suffix}@example.com", created_at=datetime.now(UTC), last_active_at=datetime.now(UTC))
    db.add(player)
    await db.flush()
    sect = SectORM(id=uuid.uuid4(), player_id=player.id, name=f"Sect {suffix}", tier=SectTier.MORTAL, qi_last_updated=datetime.now(UTC), created_at=datetime.now(UTC))
    db.add(sect)
    await db.flush()
    return sect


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
    public = await record_site_candidate(session, _candidate(VisibilityScope.REGIONAL), origin_sect_id=owner.id)

    assert {s.id for s in await list_sites_for_sect(session, owner.id)} >= {private.id, public.id}
    other_ids = {s.id for s in await list_sites_for_sect(session, other.id)}
    assert public.id in other_ids
    assert private.id not in other_ids
    assert isinstance(private, HistoricalSiteORM)


@pytest.mark.asyncio
async def test_archive_fire_producer_appends_two_events_and_outbox_rows_idempotently(session: AsyncSession):
    sect = await _sect(session)
    await session.commit()
    factory = async_sessionmaker(session.bind, expire_on_commit=False)
    event_store = PostgresEventStore(factory, outbox=EventOutbox(factory))
    service = WorldHistoryService(factory, event_store)
    args = dict(
        actor_id=sect.player_id,
        sect_id=sect.id,
        idempotency_key="integration-fire-001",
        archive_id=uuid.uuid4(),
        region_id=uuid.uuid4(),
        site_id=None,
        occurred_at=datetime.now(UTC),
        destruction_level=DestructionLevel.PARTIAL,
        records_lost=3,
        records_recovered=1,
        knowledge_loss_profile=KnowledgeLossProfile(fragments_survived=(uuid.uuid4(),)),
    )

    first = await service.record_archive_fire(**args)
    replay = await service.record_archive_fire(**args)
    assert first == replay
    assert await session.scalar(
        select(func.count()).select_from(WorldEventORM).where(
            WorldEventORM.event_id.in_((first.disaster_event_id, first.impact_event_id))
        )
    ) == 2
    outbox_rows = (
        await session.execute(
            select(EventOutboxORM).where(EventOutboxORM.event_id.in_((first.disaster_event_id, first.impact_event_id)))
        )
    ).scalars().all()
    assert len(outbox_rows) == 2
    assert {row.kind for row in outbox_rows} == {
        EventKind.WORLD_DISASTER_OCCURRED.value,
        EventKind.ARCHIVE_DESTROYED.value,
    }
    stream = await event_store.read_stream(str(sect.id))
    assert isinstance(stream[-2], WorldDisasterOccurredEvent)
    assert isinstance(stream[-1], ArchiveDestroyedEvent)

    with pytest.raises(PermissionError):
        await service.record_archive_fire(**{**args, "actor_id": uuid.uuid4(), "idempotency_key": "foreign"})


@pytest.mark.asyncio
async def test_archive_projection_site_write_rolls_back_with_outbox_and_replays_once(session: AsyncSession):
    await session.execute(
        delete(EventOutboxORM).where(EventOutboxORM.kind == EventKind.ARCHIVE_DESTROYED.value)
    )
    await session.commit()
    sect = await _sect(session)
    await session.commit()
    factory = async_sessionmaker(session.bind, expire_on_commit=False)
    service = WorldHistoryService(factory, PostgresEventStore(factory, outbox=EventOutbox(factory)))
    produced = await service.record_archive_fire(
        actor_id=sect.player_id,
        sect_id=sect.id,
        idempotency_key="projection-rollback-001",
        archive_id=uuid.uuid4(),
        region_id=uuid.uuid4(),
        site_id=None,
        occurred_at=datetime.now(UTC),
        destruction_level=DestructionLevel.PARTIAL,
        records_lost=5,
        records_recovered=1,
        knowledge_loss_profile=KnowledgeLossProfile(fragments_survived=(uuid.uuid4(),)),
    )

    assert await process_pending_archive_fire_projections(session) == 1
    pending_row = await session.scalar(
        select(EventOutboxORM).where(EventOutboxORM.event_id == produced.impact_event_id)
    )
    projected_site = await session.scalar(
        select(HistoricalSiteORM).where(HistoricalSiteORM.source_event_id == produced.disaster_event_id)
    )
    assert pending_row.status == "published"
    assert projected_site is not None

    await session.rollback()
    async with factory() as replay_session:
        rolled_back_row = await replay_session.scalar(
            select(EventOutboxORM).where(EventOutboxORM.event_id == produced.impact_event_id)
        )
        rolled_back_site = await replay_session.scalar(
            select(HistoricalSiteORM).where(HistoricalSiteORM.source_event_id == produced.disaster_event_id)
        )
        assert rolled_back_row.status == "pending"
        assert rolled_back_site is None

        assert await process_pending_archive_fire_projections(replay_session) == 1
        await replay_session.commit()
        assert await process_pending_archive_fire_projections(replay_session) == 0
        replayed_site = await replay_session.scalar(
            select(HistoricalSiteORM).where(HistoricalSiteORM.source_event_id == produced.disaster_event_id)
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
    assert await session.scalar(
        select(func.count()).select_from(ExpeditionSubmissionORM).where(
            ExpeditionSubmissionORM.player_id == sect.player_id,
            ExpeditionSubmissionORM.idempotency_key == "expedition-inputs-once",
        )
    ) == 1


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
