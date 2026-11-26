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
from wuxia.domain.agents.models import CultivationStage
from wuxia.domain.discoveries.lifecycle import (
    DiscoveryLifecycleState,
    RecoveryEvidenceKind,
    fragment_digest,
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
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.domain.sect.models import SectTier
from wuxia.infrastructure.database.base import Base
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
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
    actor_id: uuid.UUID | None = None,
) -> uuid.UUID:
    source_id = event_id or uuid.uuid4()
    store = PostgresEventStore(factory, outbox=EventOutbox(factory))
    occurred_at = datetime.now(UTC)
    async with factory() as session:
        actor_query = select(AgentORM).where(AgentORM.sect_id == sect.id)
        if actor_id is not None:
            actor_query = actor_query.where(AgentORM.id == actor_id)
        actor = await session.scalar(actor_query.limit(1))
        if actor_id is not None and actor is None:
            raise ValueError("source actor must belong to the source sect")
        if actor is None:
            actor = AgentORM(
                id=uuid.uuid4(),
                sect_id=sect.id,
                name="Record Keeper",
                cultivation_stage=CultivationStage.FOUNDATION,
                qi_affinity=0.8,
                loyalty=0.8,
                traits=[],
                goals=[],
                created_at=occurred_at,
            )
            session.add(actor)
        session.add(
            EventORM(
                id=source_id,
                sect_id=sect.id,
                event_type=EventType.DISCOVERY,
                severity=0.5,
                context=payload,
                occurred_at=occurred_at,
                simulation_date=occurred_at.date(),
            )
        )
        session.add(
            EventParticipantORM(
                event_id=source_id,
                agent_id=actor.id,
                role=EventParticipantRole.INITIATOR,
            )
        )
        await session.flush()
        await store.append_many_in_session(
            session,
            [
                event_class(
                    meta=EventMetadata(
                        event_id=source_id,
                        stream_id=sect.id,
                        actor_id=actor.id,
                        sect_id=sect.id,
                        occurred_at=occurred_at,
                        simulation_date=occurred_at.date(),
                    ),
                    payload=payload,
                )
            ],
        )
        await session.commit()
    return source_id


@pytest.mark.asyncio
async def test_discovery_can_be_forgotten_fragmented_and_rediscovered_with_evidence(session):
    sect = await _sect(session)
    now = datetime.now(UTC)
    keeper_a = AgentORM(
        id=uuid.uuid4(),
        sect_id=sect.id,
        name="Record Keeper A",
        cultivation_stage=CultivationStage.FOUNDATION,
        qi_affinity=0.8,
        loyalty=0.8,
        traits=[],
        goals=[],
        created_at=now,
    )
    keeper_b = AgentORM(
        id=uuid.uuid4(),
        sect_id=sect.id,
        name="Record Keeper B",
        cultivation_stage=CultivationStage.QI_CONDENSATION,
        qi_affinity=0.7,
        loyalty=0.8,
        traits=[],
        goals=[],
        created_at=now,
    )
    session.add_all((keeper_a, keeper_b))
    await session.commit()
    factory = async_sessionmaker(session.bind, expire_on_commit=False)
    service = LostDiscoveryService(session)
    source_initiators: dict[uuid.UUID, uuid.UUID] = {}

    original_event_id = await _append_source(
        factory,
        event_class=DiscoveryHypothesisEvent,
        sect=sect,
        actor_id=keeper_a.id,
        payload={
            "discovery_candidate": {
                "discovery_key": "solar-scripture",
                "discovery_kind": "cultivation_text",
            }
        },
    )
    source_initiators[original_event_id] = keeper_a.id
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

    current_source_id = original_event_id
    for state, actor_id in (
        (DiscoveryLifecycleState.DISCOVERY, keeper_b.id),
        (DiscoveryLifecycleState.TRADITION, keeper_a.id),
        (DiscoveryLifecycleState.LEGACY, keeper_b.id),
    ):
        lifecycle_source = await _append_source(
            factory,
            event_class=DiscoveryMilestoneEvent,
            sect=sect,
            actor_id=actor_id,
            payload={
                "discovery_lifecycle": {
                    "discovery_id": str(discovery_id),
                    "to_state": state.value,
                }
            },
        )
        source_initiators[lifecycle_source] = actor_id
        transition = await service.transition(
            discovery_id=discovery_id,
            source_event_id=lifecycle_source,
            to_state=state,
        )
        await session.commit()
        assert (
            await service.transition(
                discovery_id=discovery_id,
                source_event_id=lifecycle_source,
                to_state=state,
            )
            == transition
        )
        await session.commit()
        current_source_id = lifecycle_source

    forgotten_source = await _append_source(
        factory,
        event_class=DiscoveryForgottenEvent,
        sect=sect,
        actor_id=keeper_b.id,
        payload={
            "discovery_lifecycle": {
                "discovery_id": str(discovery_id),
                "to_state": DiscoveryLifecycleState.LOST.value,
                "forgetting_basis": "source_transmission_lapsed",
            }
        },
    )
    source_initiators[forgotten_source] = keeper_b.id
    lost = await service.transition(
        discovery_id=discovery_id,
        source_event_id=forgotten_source,
        to_state=DiscoveryLifecycleState.LOST,
    )
    await session.commit()
    assert lost.to_state is DiscoveryLifecycleState.LOST
    assert (
        await service.transition(
            discovery_id=discovery_id,
            source_event_id=forgotten_source,
            to_state=DiscoveryLifecycleState.LOST,
        )
        == lost
    )
    await session.commit()

    fragment_content = {
        "inscription_id": "tablet-17",
        "scripture_key": "solar-scripture",
        "verified": True,
    }
    fragment_source = await _append_source(
        factory,
        event_class=DiscoveryFragmentRecordedEvent,
        sect=sect,
        actor_id=keeper_a.id,
        payload={
            "discovery_lifecycle": {
                "discovery_id": str(discovery_id),
                "to_state": DiscoveryLifecycleState.FRAGMENTED.value,
                "fragments": [
                    {
                        "fragment_key": "tablet-17",
                        "fragment_kind": "inscription",
                        "structured_content": fragment_content,
                    }
                ],
            }
        },
    )
    source_initiators[fragment_source] = keeper_a.id
    fragmented = await service.transition(
        discovery_id=discovery_id,
        source_event_id=fragment_source,
        to_state=DiscoveryLifecycleState.FRAGMENTED,
    )
    await session.commit()
    assert (
        await service.transition(
            discovery_id=discovery_id,
            source_event_id=fragment_source,
            to_state=DiscoveryLifecycleState.FRAGMENTED,
        )
        == fragmented
    )
    await session.commit()
    fragment = await session.scalar(
        select(DiscoveryFragmentORM).where(DiscoveryFragmentORM.discovery_id == discovery.id)
    )
    assert fragment is not None
    assert fragment.content_digest == fragment_digest(fragment_content)
    assert fragmented.fragment_ids == (fragment.id,)

    evidence_source = await _append_source(
        factory,
        event_class=DiscoveryRecoveryEvidenceEvent,
        sect=sect,
        actor_id=keeper_b.id,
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
        actor_id=keeper_a.id,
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
    source_initiators[rediscovery_source] = keeper_a.id
    rediscovered = await service.transition(
        discovery_id=discovery_id,
        source_event_id=rediscovery_source,
        to_state=DiscoveryLifecycleState.REDISCOVERED,
    )
    await session.commit()

    assert rediscovered.to_state is DiscoveryLifecycleState.REDISCOVERED
    assert len(rediscovered.recovery_evidence_ids) == 1
    assert evidence_source != rediscovery_source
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
    recovery_evidence = await session.scalar(
        select(RecoveryEvidenceORM).where(
            RecoveryEvidenceORM.discovery_id == discovery.id,
            RecoveryEvidenceORM.source_event_id == evidence_source,
            RecoveryEvidenceORM.fragment_id == fragment.id,
        )
    )
    assert recovery_evidence is not None
    transition_participants = (
        await session.execute(
            select(
                DiscoveryTransitionORM.source_event_id,
                EventParticipantORM.agent_id,
                EventParticipantORM.role,
            )
            .join(
                EventParticipantORM,
                EventParticipantORM.event_id == DiscoveryTransitionORM.id,
            )
            .where(DiscoveryTransitionORM.discovery_id == discovery.id)
        )
    ).all()
    assert len(transition_participants) == 7
    assert {
        source_event_id: (agent_id, role)
        for source_event_id, agent_id, role in transition_participants
    } == {
        source_event_id: (agent_id, EventParticipantRole.INITIATOR)
        for source_event_id, agent_id in source_initiators.items()
    }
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
async def test_discovery_source_without_person_initiator_is_rejected(session):
    sect = await _sect(session)
    await session.commit()
    factory = async_sessionmaker(session.bind, expire_on_commit=False)
    source_id = uuid.uuid4()
    occurred_at = datetime.now(UTC)
    store = PostgresEventStore(factory, outbox=EventOutbox(factory))
    await store.append(
        DiscoveryHypothesisEvent(
            meta=EventMetadata(
                event_id=source_id,
                stream_id=sect.id,
                actor_id=sect.player_id,
                sect_id=sect.id,
                occurred_at=occurred_at,
                simulation_date=occurred_at.date(),
            ),
            payload={
                "discovery_candidate": {
                    "discovery_key": "unattributed-record",
                    "discovery_kind": "historical_account",
                }
            },
        )
    )

    with pytest.raises(ValueError, match="persisted same-sect initiating person"):
        await LostDiscoveryService(session).open_hypothesis(
            source_event_id=source_id,
            discovery_key="unattributed-record",
        )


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
