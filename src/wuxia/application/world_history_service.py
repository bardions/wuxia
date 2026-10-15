"""Explicit canonical history commands; no scheduler or simulation invokes these yet."""
from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.domain.event_sourcing.events import (
    ArchiveDestroyedEvent,
    EventMetadata,
    WorldDisasterOccurredEvent,
)
from wuxia.domain.event_sourcing.store import IEventStore
from wuxia.domain.sites.source_predicates import (
    DestructionLevel,
    DisasterType,
    ImpactState,
    KnowledgeLossProfile,
    SiteResolutionProfile,
    VisibilityScope,
)
from wuxia.infrastructure.database.orm.sects import SectORM


@dataclass(frozen=True)
class ArchiveFireRecorded:
    disaster_event_id: uuid.UUID
    impact_event_id: uuid.UUID


class WorldHistoryService:
    def __init__(
        self,
        session_factory: Callable[[], AsyncSession],
        event_store: IEventStore,
    ) -> None:
        self._session_factory = session_factory
        self._event_store = event_store

    async def record_archive_fire(
        self,
        *,
        actor_id: uuid.UUID,
        sect_id: uuid.UUID,
        idempotency_key: str,
        archive_id: uuid.UUID,
        region_id: uuid.UUID,
        site_id: uuid.UUID | None,
        occurred_at: datetime,
        destruction_level: DestructionLevel,
        records_lost: int,
        records_recovered: int,
        knowledge_loss_profile: KnowledgeLossProfile,
        resolution_profile: SiteResolutionProfile | None = None,
        visibility_scope: VisibilityScope = VisibilityScope.PRIVATE,
        public_exposure: bool = False,
    ) -> ArchiveFireRecorded:
        if not idempotency_key.strip() or len(idempotency_key) > 120:
            raise ValueError("idempotency_key must contain 1-120 characters")
        if occurred_at.tzinfo is None:
            raise ValueError("occurred_at must be timezone-aware")
        if destruction_level is DestructionLevel.NONE:
            raise ValueError("archive fire must have a non-zero destruction level")
        if records_lost < 0 or records_recovered < 0:
            raise ValueError("record counts cannot be negative")
        if not 0 <= knowledge_loss_profile.certainty <= 1:
            raise ValueError("knowledge certainty must be between 0 and 1")
        if visibility_scope is not VisibilityScope.PRIVATE and not public_exposure:
            raise ValueError("regional/world visibility requires explicit public exposure")

        async with self._session_factory() as session:
            sect = await session.get(SectORM, sect_id)
            if sect is None or sect.player_id != actor_id:
                raise PermissionError("actor does not own the affected sect")

        disaster_id = uuid.uuid5(
            uuid.NAMESPACE_URL,
            f"wuxia:archive-fire:{sect_id}:{idempotency_key.strip()}",
        )
        impact_id = uuid.uuid5(disaster_id, "archive-destroyed")
        disaster = {
            "id": str(disaster_id),
            "disaster_type": DisasterType.ARCHIVE_FIRE.value,
            "region_id": str(region_id),
            "site_id": str(site_id) if site_id else None,
            "impact_state": ImpactState.COMMITTED.value,
            "visibility_scope": visibility_scope.value,
            "public_exposure": public_exposure,
            "root_event_id": str(disaster_id),
        }
        archive_impact = {
            "archive_id": str(archive_id),
            "root_disaster_id": str(disaster_id),
            "destruction_level": destruction_level.value,
            "records_lost": records_lost,
            "records_recovered": records_recovered,
            "knowledge_loss_profile": {
                "discoveries_lost": [str(value) for value in knowledge_loss_profile.discoveries_lost],
                "fragments_survived": [str(value) for value in knowledge_loss_profile.fragments_survived],
                "certainty": knowledge_loss_profile.certainty,
            },
            "resolution_profile": (
                resolution_profile.to_payload() if resolution_profile is not None else None
            ),
        }
        metadata = EventMetadata(
            event_id=disaster_id,
            stream_id=sect_id,
            actor_id=actor_id,
            sect_id=sect_id,
            occurred_at=occurred_at,
        )
        impact_metadata = EventMetadata(
            event_id=impact_id,
            stream_id=sect_id,
            actor_id=actor_id,
            sect_id=sect_id,
            occurred_at=occurred_at,
            correlation_id=disaster_id,
            causation_id=disaster_id,
        )
        await self._event_store.append_many(
            [
                WorldDisasterOccurredEvent(meta=metadata, payload={"disaster": disaster}),
                ArchiveDestroyedEvent(
                    meta=impact_metadata,
                    payload={"sect_id": str(sect_id), "disaster": disaster, "archive_impact": archive_impact},
                ),
            ]
        )
        return ArchiveFireRecorded(disaster_event_id=disaster_id, impact_event_id=impact_id)