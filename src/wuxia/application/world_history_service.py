"""Explicit canonical history commands; no scheduler or simulation invokes these yet."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.domain.event_sourcing.events import (
    ArchiveDestroyedEvent,
    EventMetadata,
    WorldDisasterOccurredEvent,
)
from wuxia.domain.event_sourcing.store import IEventStore
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.domain.sites.source_predicates import (
    DestructionLevel,
    DisasterType,
    ImpactState,
    KnowledgeLossProfile,
    SiteResolutionProfile,
    VisibilityScope,
)
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.world_events import WorldEventORM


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
        simulation_date: date,
        destruction_level: DestructionLevel,
        records_lost: int,
        records_recovered: int,
        knowledge_loss_profile: KnowledgeLossProfile,
        record_source_event_id: uuid.UUID,
        historical_generation_id: uuid.UUID | None = None,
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
            latest_simulation_date = await session.scalar(
                select(DailySimulationRunORM.simulation_date)
                .where(
                    DailySimulationRunORM.sect_id == sect_id,
                    DailySimulationRunORM.committed_at.is_not(None),
                )
                .order_by(DailySimulationRunORM.simulation_date.desc())
                .limit(1)
            )
            if latest_simulation_date != simulation_date:
                raise ValueError("archive fire date must match the latest committed simulation run")
            record_source = await session.scalar(
                select(WorldEventORM).where(
                    WorldEventORM.event_id == record_source_event_id,
                    WorldEventORM.sect_id == sect_id,
                )
            )
            record_projection = await session.get(EventORM, record_source_event_id)
            if (
                record_source is None
                or record_projection is None
                or record_source.kind != EventType.DISCOVERY.value
                or record_projection.event_type != EventType.DISCOVERY
                or record_source.simulation_date is None
                or record_source.simulation_date > simulation_date
                or record_projection.simulation_date != record_source.simulation_date
            ):
                raise ValueError(
                    "archive loss requires a prior same-sect canonical record discovery"
                )
            archive_record = record_source.payload.get("archive_record")
            if (
                not isinstance(archive_record, dict)
                or archive_record.get("archive_id") != str(archive_id)
            ):
                raise ValueError("record discovery must identify the affected archive")
            try:
                record_id = uuid.UUID(str(archive_record["record_id"]))
            except (KeyError, TypeError, ValueError) as error:
                raise ValueError("record discovery must identify the affected record") from error
            if record_id not in knowledge_loss_profile.discoveries_lost:
                raise ValueError("archive loss must cite the previously discovered record")
            initiator_id = await session.scalar(
                select(EventParticipantORM.agent_id)
                .join(AgentORM, AgentORM.id == EventParticipantORM.agent_id)
                .where(
                    EventParticipantORM.event_id == record_source_event_id,
                    EventParticipantORM.agent_id == record_source.actor_id,
                    EventParticipantORM.role == EventParticipantRole.INITIATOR,
                    AgentORM.sect_id == sect_id,
                )
            )
            if initiator_id is None:
                raise ValueError(
                    "record discovery requires a persisted same-sect initiating person"
                )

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
            "record_source_event_id": str(record_source_event_id),
            "record_person_id": str(record_source.actor_id),
            "record_id": str(record_id),
            "site_origin_facts": {
                "family": "disaster",
                "subject_id": str(archive_id),
                "region_id": str(region_id),
                "origin_sect_id": str(sect_id),
                "visibility_scope": visibility_scope.value,
                "public_exposure": public_exposure,
                "impact_state": ImpactState.COMMITTED.value,
                "record_source_event_id": str(record_source_event_id),
                "site_impact": (
                    "damage" if destruction_level is DestructionLevel.PARTIAL else "destruction"
                ),
            },
        }
        archive_impact = {
            "archive_id": str(archive_id),
            "root_disaster_id": str(disaster_id),
            "record_source_event_id": str(record_source_event_id),
            "record_person_id": str(record_source.actor_id),
            "record_id": str(record_id),
            "destruction_level": destruction_level.value,
            "records_lost": records_lost,
            "records_recovered": records_recovered,
            "knowledge_loss_profile": {
                "discoveries_lost": [
                    str(value) for value in knowledge_loss_profile.discoveries_lost
                ],
                "fragments_survived": [
                    str(value) for value in knowledge_loss_profile.fragments_survived
                ],
                "certainty": knowledge_loss_profile.certainty,
            },
            "resolution_profile": (
                resolution_profile.to_payload() if resolution_profile is not None else None
            ),
        }
        legendary_evidence = []
        world_history_evidence = []
        if historical_generation_id is not None and (
            records_lost > 0 or knowledge_loss_profile.discoveries_lost
        ):
            legendary_evidence.append(
                {
                    "concept": "*",
                    "generation_id": str(historical_generation_id),
                    "evidence_kind": "historical_scar",
                    "polarity": "supports",
                    "weight": 1,
                }
            )
            world_history_evidence.append(
                {
                    "entity_id": str(archive_id),
                    "generation_id": str(historical_generation_id),
                    "evidence_kind": "scar",
                    "polarity": "supports",
                    "weight": 1,
                }
            )
        metadata = EventMetadata(
            event_id=disaster_id,
            stream_id=sect_id,
            actor_id=actor_id,
            sect_id=sect_id,
            occurred_at=occurred_at,
            simulation_date=simulation_date,
        )
        impact_metadata = EventMetadata(
            event_id=impact_id,
            stream_id=sect_id,
            actor_id=actor_id,
            sect_id=sect_id,
            occurred_at=occurred_at,
            simulation_date=simulation_date,
            correlation_id=disaster_id,
            causation_id=disaster_id,
        )
        await self._event_store.append_many(
            [
                WorldDisasterOccurredEvent(
                    meta=metadata,
                    payload={
                        "disaster": disaster,
                        "site_origin_facts": disaster["site_origin_facts"],
                    },
                ),
                ArchiveDestroyedEvent(
                    meta=impact_metadata,
                    payload={
                        "sect_id": str(sect_id),
                        "disaster": disaster,
                        "archive_impact": archive_impact,
                        "legendary_evidence": legendary_evidence,
                        "world_history_evidence": world_history_evidence,
                    },
                ),
            ]
        )
        return ArchiveFireRecorded(disaster_event_id=disaster_id, impact_event_id=impact_id)
