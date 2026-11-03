"""PostgreSQL replay tests for evidence-backed lost discovery lifecycle."""

from __future__ import annotations

import os
import uuid
from datetime import UTC, datetime

import pytest
import pytest_asyncio
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import wuxia.infrastructure.database.orm  # noqa: F401
from wuxia.application.lost_discovery_service import LostDiscoveryService
from wuxia.domain.discoveries.lifecycle import (
    DiscoveryLifecycleState,
    RecoveryEvidenceKind,
)
from wuxia.domain.event_sourcing.events import (
    DiscoveryForgottenEvent,
    DiscoveryFragmentRecordedEvent,
    DiscoveryHypothesisEvent,
    DiscoveryMilestoneEvent,
    DiscoveryRecoveryEvidenceEvent,
    DiscoveryRediscoveredEvent,
    EventMetadata,
)
from wuxia.domain.sect.models import SectTier
from wuxia.infrastructure.database.base import Base
from wuxia.infrastructure.database.orm.lost_discoveries import (
    DiscoveryFragmentORM,
    DiscoveryTransitionORM,
    RecoveryEvidenceORM,
)
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.sects import SectORM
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
        username=f"lost{suffix}",
        email=f"lost{suffix}@example.com",
        created_at=now,
        last_active_at=now,
    )
    session.add(player)
    await session.flush()
    sect = SectORM(
        id=uuid.uuid4(),
        player_id=player.id,
        name=f"Lost Discovery Sect {suffix}",
        tier=SectTier.MORTAL,
        qi_last_updated=now,
        created_at=now,
    )
    session.add(sect)
    await session.flush()
    return sect


async def _append_source(
    factory,
    *,
    event_class,
    sect: SectORM,
    payload: dict,
    event_id: uuid.UUID | None = None,
) -> uuid.UUID:
    source_id = event_id or uuid.uuid4()
    store = PostgresEventStore(factory, outbox=EventOutbox(factory))
    await store.append(
        event_class(
            meta=EventMetadata(
                event_id=source_id,
                stream_id=sect.id,
                actor_id=sect.player_id,
                sect_id=sect.id,
                occurred_at=datetime.now(UTC),
            ),
            payload=payload,
        )
    )
    return source_id


@pytest.mark.asyncio
async def test_discovery_can_be_forgotten_fragmented_and_rediscovered_with_evidence(session):
    sect = await _sect(session)
    await session.commit()
    factory = async_sessionmaker(session.bind, expire_on_commit=False)
    service = LostDiscoveryService(session)

    original_event_id = await _append_source(
        factory,
        event_class=DiscoveryHypothesisEvent,
        sect=sect,
        payload={
            "discovery_candidate": {
                "discovery_key": "solar-scripture",
                "discovery_kind": "cultivation_text",
            }
        },
    )
    discovery, hypothesis = await service.open_hypothesis(
        source_event_id=original_event_id,
        discovery_key="solar-scripture",
    )
    discovery_id = discovery.id
    await session.commit()
    replay_discovery, replay_hypothesis = await service.open_hypothesis(
        source_event_id=original_event_id,
        discovery_key="solar-scripture",
    )
    assert replay_discovery.id == discovery.id
    assert replay_hypothesis.id == hypothesis.id

    states = (
        DiscoveryLifecycleState.DISCOVERY,
        DiscoveryLifecycleState.TRADITION,
        DiscoveryLifecycleState.LEGACY,
    )
    current_source_id = original_event_id
    for state in states:
        lifecycle_source = await _append_source(
            factory,
            event_class=DiscoveryMilestoneEvent,
            sect=sect,
            payload={
                "discovery_lifecycle": {
                    "discovery_id": str(discovery_id),
                    "to_state": state.value,
                }
            },
        )
        await service.transition(
            discovery_id=discovery_id,
            source_event_id=lifecycle_source,
            to_state=state,
        )
        await session.commit()
        current_source_id = lifecycle_source

    forgotten_source = await _append_source(
        factory,
        event_class=DiscoveryForgottenEvent,
        sect=sect,
        payload={
            "discovery_lifecycle": {
                "discovery_id": str(discovery_id),
                "to_state": DiscoveryLifecycleState.LOST.value,
                "forgetting_basis": "source_transmission_lapsed",
            }
        },
    )
    lost = await service.transition(
        discovery_id=discovery_id,
        source_event_id=forgotten_source,
        to_state=DiscoveryLifecycleState.LOST,
    )
    await session.commit()
    assert lost.to_state is DiscoveryLifecycleState.LOST

    fragment_source = await _append_source(
        factory,
        event_class=DiscoveryFragmentRecordedEvent,
        sect=sect,
        payload={
            "discovery_lifecycle": {
                "discovery_id": str(discovery_id),
                "to_state": DiscoveryLifecycleState.FRAGMENTED.value,
                "fragments": [
                    {
                        "fragment_key": "tablet-17",
                        "fragment_kind": "inscription",
                        "structured_content": {
                            "inscription_id": "tablet-17",
                            "scripture_key": "solar-scripture",
                            "verified": True,
                        },
                    }
                ],
            }
        },
    )
    fragmented = await service.transition(
        discovery_id=discovery_id,
        source_event_id=fragment_source,
        to_state=DiscoveryLifecycleState.FRAGMENTED,
    )
    await session.commit()
    fragment = await session.scalar(
        select(DiscoveryFragmentORM).where(DiscoveryFragmentORM.discovery_id == discovery.id)
    )
    assert fragment is not None
    assert len(fragment.content_digest) == 64
    assert fragmented.fragment_ids == (fragment.id,)

    evidence_source = await _append_source(
        factory,
        event_class=DiscoveryRecoveryEvidenceEvent,
        sect=sect,
        payload={
            "recovery_evidence": {
                "discovery_id": str(discovery_id),
                "fragment_id": str(fragment.id),
                "evidence_kind": RecoveryEvidenceKind.INDEPENDENT_RECORD.value,
            }
        },
    )
    rediscovery_source = await _append_source(
        factory,
        event_class=DiscoveryRediscoveredEvent,
        sect=sect,
        payload={
            "discovery_lifecycle": {
                "discovery_id": str(discovery_id),
                "to_state": DiscoveryLifecycleState.REDISCOVERED.value,
                "recovery_evidence": [
                    {
                        "source_event_id": str(evidence_source),
                        "fragment_id": str(fragment.id),
                        "evidence_kind": RecoveryEvidenceKind.INDEPENDENT_RECORD.value,
                    }
                ],
            }
        },
    )
    rediscovered = await service.transition(
        discovery_id=discovery_id,
        source_event_id=rediscovery_source,
        to_state=DiscoveryLifecycleState.REDISCOVERED,
    )
    await session.commit()

    assert rediscovered.to_state is DiscoveryLifecycleState.REDISCOVERED
    assert len(rediscovered.recovery_evidence_ids) == 1
    assert (
        await service.transition(
            discovery_id=discovery_id,
            source_event_id=rediscovery_source,
            to_state=DiscoveryLifecycleState.REDISCOVERED,
        )
        == rediscovered
    )
    await session.commit()

    await session.refresh(discovery)
    assert discovery.lifecycle_state == DiscoveryLifecycleState.REDISCOVERED.value
    assert discovery.version == 7
    assert (
        await session.scalar(
            select(func.count())
            .select_from(DiscoveryTransitionORM)
            .where(DiscoveryTransitionORM.discovery_id == discovery.id)
        )
        == 7
    )
    assert (
        await session.scalar(
            select(func.count())
            .select_from(RecoveryEvidenceORM)
            .where(RecoveryEvidenceORM.discovery_id == discovery.id)
        )
        == 1
    )
    assert (
        await session.scalar(
            select(func.count())
            .select_from(EventOutboxORM)
            .where(EventOutboxORM.event_id == rediscovered.id)
        )
        == 1
    )
    assert current_source_id != original_event_id


@pytest.mark.asyncio
async def test_rediscovery_without_evidence_is_rejected_and_not_persisted(session):
    sect = await _sect(session)
    await session.commit()
    factory = async_sessionmaker(session.bind, expire_on_commit=False)
    service = LostDiscoveryService(session)
    original_event_id = await _append_source(
        factory,
        event_class=DiscoveryHypothesisEvent,
        sect=sect,
        payload={
            "discovery_candidate": {
                "discovery_key": "lost-map",
                "discovery_kind": "map",
            }
        },
    )
    discovery, _ = await service.open_hypothesis(
        source_event_id=original_event_id,
        discovery_key="lost-map",
    )
    discovery_id = discovery.id
    await session.commit()
    for state in (
        DiscoveryLifecycleState.DISCOVERY,
        DiscoveryLifecycleState.LOST,
        DiscoveryLifecycleState.FRAGMENTED,
    ):
        event_class = (
            DiscoveryForgottenEvent
            if state is DiscoveryLifecycleState.LOST
            else DiscoveryFragmentRecordedEvent
            if state is DiscoveryLifecycleState.FRAGMENTED
            else DiscoveryMilestoneEvent
        )
        facts = {"discovery_id": str(discovery_id), "to_state": state.value}
        if state is DiscoveryLifecycleState.FRAGMENTED:
            facts["fragments"] = [
                {
                    "fragment_key": "map-piece",
                    "fragment_kind": "chart",
                    "structured_content": {"map_id": "map-9", "verified": True},
                }
            ]
        event_id = await _append_source(
            factory,
            event_class=event_class,
            sect=sect,
            payload={"discovery_lifecycle": facts},
        )
        await service.transition(
            discovery_id=discovery_id,
            source_event_id=event_id,
            to_state=state,
        )
        await session.commit()

    rediscovery_source = await _append_source(
        factory,
        event_class=DiscoveryRediscoveredEvent,
        sect=sect,
        payload={
            "discovery_lifecycle": {
                "discovery_id": str(discovery_id),
                "to_state": DiscoveryLifecycleState.REDISCOVERED.value,
                "recovery_evidence": [],
            }
        },
    )
    with pytest.raises(ValueError, match="requires recovery_evidence"):
        await service.transition(
            discovery_id=discovery_id,
            source_event_id=rediscovery_source,
            to_state=DiscoveryLifecycleState.REDISCOVERED,
        )
    await session.rollback()
    assert (
        await session.scalar(
            select(func.count())
            .select_from(DiscoveryTransitionORM)
            .where(
                DiscoveryTransitionORM.discovery_id == discovery_id,
                DiscoveryTransitionORM.to_state == DiscoveryLifecycleState.REDISCOVERED.value,
            )
        )
        == 0
    )
