"""PostgreSQL replay coverage for deterministic contested discoveries."""

from __future__ import annotations

import os
import uuid
from datetime import UTC, datetime

import pytest
import pytest_asyncio
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import wuxia.infrastructure.database.orm  # noqa: F401
from wuxia.application.discovery_contest_service import DiscoveryContestService
from wuxia.domain.discoveries.contests import ContestOutcome
from wuxia.domain.discoveries.lifecycle import DiscoveryLifecycleState
from wuxia.domain.event_sourcing.events import (
    CanonicalDiscoveryEvent,
    EventMetadata,
)
from wuxia.domain.sect.models import SectTier
from wuxia.infrastructure.database.base import Base
from wuxia.infrastructure.database.orm.discovery_contests import (
    DiscoveryContestORM,
    DiscoveryContestResolutionORM,
    InterpretationCandidateORM,
    InterpretationEvidenceORM,
)
from wuxia.infrastructure.database.orm.lost_discoveries import LostDiscoveryORM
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


@pytest_asyncio.fixture
async def session():
    assert POSTGRES_INTEGRATION_URL is not None
    engine = create_async_engine(POSTGRES_INTEGRATION_URL, echo=False)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as db:
        yield db
        await db.rollback()
    await engine.dispose()


async def _sect(session: AsyncSession) -> SectORM:
    suffix = uuid.uuid4().hex[:10]
    now = datetime.now(UTC)
    player = PlayerORM(
        id=uuid.uuid4(),
        username=f"contest{suffix}",
        email=f"contest{suffix}@example.com",
        created_at=now,
        last_active_at=now,
    )
    session.add(player)
    await session.flush()
    sect = SectORM(
        id=uuid.uuid4(),
        player_id=player.id,
        name=f"Contested Discovery Sect {suffix}",
        tier=SectTier.MORTAL,
        qi_last_updated=now,
        created_at=now,
    )
    session.add(sect)
    await session.flush()
    return sect


async def _append_event(factory, *, event_class, sect, payload, event_id=None):
    event_id = event_id or uuid.uuid4()
    store = PostgresEventStore(factory, outbox=EventOutbox(factory))
    await store.append(
        event_class(
            meta=EventMetadata(
                event_id=event_id,
                stream_id=sect.id,
                actor_id=sect.player_id,
                sect_id=sect.id,
                occurred_at=datetime.now(UTC),
            ),
            payload=payload,
        )
    )
    return event_id


@pytest.mark.asyncio
async def test_candidates_and_permanent_dispute_replay_with_canonical_citations(session):
    sect = await _sect(session)
    discovery_id = uuid.uuid4()
    now = datetime.now(UTC)
    session.add(
        LostDiscoveryORM(
            id=discovery_id,
            sect_id=sect.id,
            discovery_key="origin-of-the-spring",
            discovery_kind="historical_account",
            source_event_id=uuid.uuid4(),
            lifecycle_state=DiscoveryLifecycleState.DISCOVERY.value,
            version=2,
            created_at=now,
            updated_at=now,
        )
    )
    await session.commit()

    factory = async_sessionmaker(session.bind, expire_on_commit=False)
    source_ids: dict[str, list[uuid.UUID]] = {"reading_a": [], "reading_b": []}
    for candidate_key in source_ids:
        for _ in range(2):
            source_ids[candidate_key].append(
                await _append_event(
                    factory,
                    event_class=CanonicalDiscoveryEvent,
                    sect=sect,
                    payload={
                        "interpretation_evidence": [
                            {
                                "discovery_id": str(discovery_id),
                                "candidate_key": candidate_key,
                                "evidence_kind": "primary_record",
                                "polarity": "supports",
                            }
                        ]
                    },
                )
            )

    service = DiscoveryContestService(session)
    candidate_a = await service.record_candidate(
        discovery_id=discovery_id,
        candidate_key="reading_a",
        evidence_event_ids=tuple(source_ids["reading_a"]),
    )
    candidate_b = await service.record_candidate(
        discovery_id=discovery_id,
        candidate_key="reading_b",
        evidence_event_ids=tuple(source_ids["reading_b"]),
    )
    await session.commit()

    replay_a = await service.record_candidate(
        discovery_id=discovery_id,
        candidate_key="reading_a",
        evidence_event_ids=tuple(source_ids["reading_a"]),
    )
    assert replay_a.id == candidate_a.id
    assert candidate_b.id != candidate_a.id

    contest_id = uuid.uuid5(discovery_id, "discovery-contest-v1")
    resolution_args = dict(
        contest_id=contest_id,
        actor_id=sect.player_id,
        idempotency_key="resolve-origin-dispute-v1",
        outcome=ContestOutcome.PERMANENT_DISPUTE,
        candidate_keys=("reading_b", "reading_a"),
        evidence_event_ids=tuple(
            event_id for key in ("reading_a", "reading_b") for event_id in source_ids[key]
        ),
        occurred_at=datetime.now(UTC),
    )
    resolution_source_id = await service.record_resolution_evidence(**resolution_args)
    resolution = await service.resolve(
        contest_id=contest_id,
        source_event_id=resolution_source_id,
    )
    await session.commit()
    assert await service.record_resolution_evidence(**resolution_args) == resolution_source_id
    replay = await service.resolve(contest_id=contest_id, source_event_id=resolution_source_id)

    assert replay == resolution
    assert resolution.outcome is ContestOutcome.PERMANENT_DISPUTE
    assert resolution.candidate_keys == ("reading_a", "reading_b")
    assert len(resolution.evidence_event_ids) == 4
    assert (
        await session.scalar(
            select(func.count())
            .select_from(InterpretationCandidateORM)
            .where(InterpretationCandidateORM.contest_id == contest_id)
        )
        == 2
    )
    assert (
        await session.scalar(
            select(func.count())
            .select_from(InterpretationEvidenceORM)
            .where(InterpretationEvidenceORM.candidate_id.in_((candidate_a.id, candidate_b.id)))
        )
        == 4
    )
    assert (
        await session.scalar(
            select(func.count())
            .select_from(DiscoveryContestResolutionORM)
            .where(DiscoveryContestResolutionORM.event_id == resolution.id)
        )
        == 1
    )
    assert (
        await session.scalar(
            select(func.count())
            .select_from(WorldEventORM)
            .where(
                WorldEventORM.event_id == resolution.id,
                WorldEventORM.kind == "discovery.contest.resolved",
            )
        )
        == 1
    )
    assert (
        await session.scalar(
            select(func.count())
            .select_from(EventOutboxORM)
            .where(EventOutboxORM.event_id == resolution.id)
        )
        == 1
    )
    contest_row = await session.get(DiscoveryContestORM, contest_id)
    assert contest_row.status == "resolved"
    assert contest_row.outcome == ContestOutcome.PERMANENT_DISPUTE.value
