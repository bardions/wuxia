"""PostgreSQL lifecycle test for canonical evidence to future-generation history."""

from __future__ import annotations

import os
import uuid
from datetime import UTC, datetime

import pytest
import pytest_asyncio
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import wuxia.infrastructure.database.orm  # noqa: F401
from wuxia.application.world_history_engine import WorldHistoryEngine
from wuxia.application.world_history_service import WorldHistoryService
from wuxia.domain.discoveries.legendary import LegendaryStatus
from wuxia.domain.event_sourcing.events import (
    DiscoveryFragmentRecordedEvent,
    EventMetadata,
    LegendaryDiscoveryEvaluatedEvent,
    LostDiscoveryTransitionEvent,
    SiteCreatedEvent,
)
from wuxia.domain.events.models import EventType
from wuxia.domain.history.engine import (
    HistoryEvidenceKind,
    HistoryPolarity,
    tradition_history_entity_id,
)
from wuxia.domain.sect.models import SectTier
from wuxia.domain.sites.source_predicates import DestructionLevel, KnowledgeLossProfile
from wuxia.infrastructure.database.base import Base
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.historical_sites import HistoricalSiteORM
from wuxia.infrastructure.database.orm.legendary_discoveries import LegendaryDiscoveryORM
from wuxia.infrastructure.database.orm.lost_discoveries import (
    DiscoveryFragmentORM,
    DiscoveryTransitionORM,
    LostDiscoveryORM,
)
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.sects import SectORM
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


@pytest.mark.asyncio
async def test_world_history_reduces_assets_and_projects_future_generation_with_replay(
    session: AsyncSession,
):
    sect = await _sect(session)
    now = datetime.now(UTC)
    generations = (uuid.uuid4(), uuid.uuid4(), uuid.uuid4())
    future_generation = uuid.uuid4()
    site_id, archive_id = uuid.uuid4(), uuid.uuid4()
    discovery_id, fragment_id, legendary_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    source_ids: dict[str, uuid.UUID] = {}
    factory = async_sessionmaker(session.bind, expire_on_commit=False)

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
        destruction_level=DestructionLevel.PARTIAL,
        records_lost=4,
        records_recovered=0,
        knowledge_loss_profile=KnowledgeLossProfile(),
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

    assert legacy == replay_legacy
    assert impact == replay_impact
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
