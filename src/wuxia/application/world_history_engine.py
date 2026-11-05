"""Canonical world-history evidence ingestion and generation-scoped projection."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.domain.event_sourcing.events import (
    EventMetadata,
    RECORD_REVIEW_EVENT_KINDS,
    WorldGenerationOpenedEvent,
    WorldHistoryEvidenceRecordedEvent,
    WorldHistoryImpactProjectedEvent,
    WorldHistoryLegacyProjectedEvent,
)
from wuxia.domain.events.models import RECORD_REVIEW_EVENT_TYPES, EventType
from wuxia.domain.history.engine import (
    FutureGenerationImpact,
    HistoricalImpactEngine,
    HistoryEvidence,
    HistoryEvidenceKind,
    HistoryPolarity,
    HistoryReducer,
    LegacyProjection,
    LegacyProjector,
    tradition_history_entity_id,
)
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.historical_sites import HistoricalSiteORM
from wuxia.infrastructure.database.orm.legendary_discoveries import LegendaryDiscoveryORM
from wuxia.infrastructure.database.orm.lost_discoveries import (
    DiscoveryFragmentORM,
    DiscoveryTransitionORM,
)
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.world_events import WorldEventORM
from wuxia.infrastructure.database.orm.world_history import (
    FutureGenerationImpactORM,
    WorldHistoryEvidenceORM,
    WorldHistoryLegacyORM,
)
from wuxia.infrastructure.event_sourcing.outbox import EventOutbox
from wuxia.infrastructure.event_sourcing.postgres_event_store import PostgresEventStore


class WorldHistoryEngine:
    """Project explicit history facts; output is future context, never direct gameplay state."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._reducer = HistoryReducer()
        self._legacy_projector = LegacyProjector()
        self._impact_engine = HistoricalImpactEngine()
        self._event_store = PostgresEventStore(
            lambda: session,
            outbox=EventOutbox(lambda: session),
        )

    async def open_generation(
        self,
        *,
        sect_id: uuid.UUID,
        actor_id: uuid.UUID,
        generation_id: uuid.UUID,
        source_generation_ids: tuple[uuid.UUID, ...],
        occurred_at: datetime,
    ) -> tuple[LegacyProjection, FutureGenerationImpact]:
        """Open a future cohort from explicit lineage and project history atomically."""
        if occurred_at.tzinfo is None:
            raise ValueError("generation opening timestamp must be timezone-aware")
        lineage = tuple(sorted(set(source_generation_ids), key=str))
        if not lineage:
            raise ValueError("generation opening requires explicit source-generation lineage")
        if generation_id in lineage:
            raise ValueError("new generation cannot cite itself as an ancestor")
        sect = await self._session.get(SectORM, sect_id)
        if sect is None or actor_id != sect.player_id:
            raise PermissionError("generation opening requires the sect owner")
        simulation_date = await self._session.scalar(
            select(WorldHistoryEvidenceORM.simulation_date)
            .where(
                WorldHistoryEvidenceORM.sect_id == sect_id,
                WorldHistoryEvidenceORM.generation_id.in_(lineage),
                WorldHistoryEvidenceORM.simulation_date.is_not(None),
            )
            .order_by(WorldHistoryEvidenceORM.simulation_date.desc())
            .limit(1)
        )
        if simulation_date is None:
            raise ValueError("generation lineage has no dated world-history evidence")
        event_id = uuid.uuid5(
            generation_id,
            f"world-generation-opened-v1:{sect_id}",
        )
        payload = {
            "generation_id": str(generation_id),
            "source_generation_ids": [str(value) for value in lineage],
            "authority": "history_context_only",
        }
        await self._event_store.append_many_in_session(
            self._session,
            [
                WorldGenerationOpenedEvent(
                    meta=EventMetadata(
                        event_id=event_id,
                        stream_id=sect_id,
                        actor_id=actor_id,
                        sect_id=sect_id,
                        occurred_at=occurred_at,
                        simulation_date=simulation_date,
                    ),
                    payload=payload,
                )
            ],
        )
        return await self.project_generation(
            sect_id=sect_id,
            generation_id=generation_id,
            source_generation_ids=lineage,
        )

    async def record_evidence(
        self,
        *,
        sect_id: uuid.UUID,
        source_event_id: uuid.UUID,
        entity_id: uuid.UUID,
        generation_id: uuid.UUID,
        evidence_kind: HistoryEvidenceKind,
        polarity: HistoryPolarity = HistoryPolarity.SUPPORTS,
        weight: int = 1,
        occurred_at: datetime | None = None,
    ) -> HistoryEvidence:
        sect = await self._session.get(SectORM, sect_id)
        if sect is None:
            raise ValueError("history evidence requires an existing sect")
        source, source_type = await self._get_source(source_event_id)
        if source.sect_id != sect_id:
            raise ValueError("history evidence source belongs to another sect")
        if source.simulation_date is None:
            raise ValueError("history evidence source requires canonical simulation_date")
        if not await self._source_qualifies(
            source=source,
            source_type=source_type,
            entity_id=entity_id,
            evidence_kind=evidence_kind,
            polarity=polarity,
            generation_id=generation_id,
            weight=weight,
        ):
            raise ValueError("canonical source does not qualify for the requested history evidence")

        evidence = HistoryEvidence(
            source_event_id=source_event_id,
            entity_id=entity_id,
            generation_id=generation_id,
            evidence_kind=evidence_kind,
            polarity=polarity,
            weight=weight,
        )
        event_id = uuid.uuid5(evidence.evidence_id, "world-history-evidence-recorded-v1")
        existing = await self._session.scalar(
            select(WorldHistoryEvidenceORM).where(
                WorldHistoryEvidenceORM.source_event_id == source_event_id,
                WorldHistoryEvidenceORM.evidence_id == evidence.evidence_id,
            )
        )
        if existing is not None:
            return evidence
        timestamp = occurred_at or self._aware_utc(source.occurred_at)
        await self._session.execute(
            insert(WorldHistoryEvidenceORM)
            .values(
                id=event_id,
                sect_id=sect_id,
                evidence_id=evidence.evidence_id,
                source_event_id=source_event_id,
                entity_id=entity_id,
                generation_id=generation_id,
                evidence_kind=evidence_kind.value,
                polarity=polarity.value,
                weight=weight,
                created_event_id=event_id,
                occurred_at=timestamp,
                simulation_date=source.simulation_date,
            )
            .on_conflict_do_nothing(constraint="uq_world_history_evidence_source_id")
        )
        payload = {
            "evidence_id": str(evidence.evidence_id),
            "source_event_id": str(source_event_id),
            "sect_id": str(sect_id),
            "entity_id": str(entity_id),
            "generation_id": str(generation_id),
            "evidence_kind": evidence_kind.value,
            "polarity": polarity.value,
            "weight": weight,
            "simulation_date": source.simulation_date.isoformat(),
        }
        source_actor_id = source.actor_id if source_type == "world" else sect.player_id
        self._session.add(
            EventORM(
                id=event_id,
                sect_id=sect_id,
                event_type=EventType.DISCOVERY,
                severity=0.35,
                context={"system": "world_history", "kind": "evidence_recorded", **payload},
                occurred_at=timestamp,
                simulation_date=source.simulation_date,
            )
        )
        await self._event_store.append_many_in_session(
            self._session,
            [
                WorldHistoryEvidenceRecordedEvent(
                    meta=EventMetadata(
                        event_id=event_id,
                        stream_id=sect_id,
                        actor_id=source_actor_id,
                        sect_id=sect_id,
                        occurred_at=timestamp,
                        simulation_date=source.simulation_date,
                        correlation_id=source_event_id,
                        causation_id=source_event_id,
                    ),
                    payload=payload,
                )
            ],
        )
        await self._session.flush()
        return evidence

    async def project_generation(
        self,
        *,
        sect_id: uuid.UUID,
        generation_id: uuid.UUID,
        source_generation_ids: tuple[uuid.UUID, ...],
    ) -> tuple[LegacyProjection, FutureGenerationImpact]:
        lineage = tuple(sorted(set(source_generation_ids), key=str))
        if not lineage:
            raise ValueError("future projection requires explicit source-generation lineage")
        sect = await self._session.get(SectORM, sect_id)
        if sect is None:
            raise ValueError("world history projection requires an existing sect")
        rows = (
            await self._session.scalars(
                select(WorldHistoryEvidenceORM)
                .where(
                    WorldHistoryEvidenceORM.sect_id == sect_id,
                    WorldHistoryEvidenceORM.generation_id.in_(lineage),
                    WorldHistoryEvidenceORM.simulation_date.is_not(None),
                )
                .order_by(
                    WorldHistoryEvidenceORM.simulation_date,
                    WorldHistoryEvidenceORM.source_event_id,
                    WorldHistoryEvidenceORM.evidence_id,
                )
            )
        ).all()
        evidence = tuple(
            HistoryEvidence(
                source_event_id=row.source_event_id,
                entity_id=row.entity_id,
                generation_id=row.generation_id,
                evidence_kind=HistoryEvidenceKind(row.evidence_kind),
                polarity=HistoryPolarity(row.polarity),
                weight=row.weight,
            )
            for row in rows
        )
        reduced = self._reducer.reduce(
            sect_id=sect_id,
            generation_id=generation_id,
            source_generation_ids=lineage,
            evidence=evidence,
        )
        legacy = self._legacy_projector.project(reduced)
        impact = self._impact_engine.project_for_generation(
            legacy=legacy,
            generation_id=generation_id,
        )
        simulation_date = max(row.simulation_date for row in rows if row.simulation_date is not None)
        await self._persist_projection(
            sect=sect,
            legacy=legacy,
            impact=impact,
            simulation_date=simulation_date,
        )
        await self._session.flush()
        return legacy, impact

    async def _persist_projection(
        self,
        *,
        sect: SectORM,
        legacy: LegacyProjection,
        impact: FutureGenerationImpact,
        simulation_date: date,
    ) -> None:
        legacy_row_id = uuid.uuid5(sect.id, f"world-history-legacy-v1:{legacy.generation_id}")
        legacy_event_id = uuid.uuid5(
            legacy_row_id,
            f"legacy-projected-v1:{legacy.history_digest}",
        )
        impact_row_id = uuid.uuid5(sect.id, f"future-generation-impact-v1:{impact.generation_id}")
        impact_event_id = uuid.uuid5(
            impact_row_id,
            f"impact-projected-v1:{impact.history_digest}",
        )
        now = datetime.now(UTC)
        legacy_payload = self._legacy_payload(legacy)
        impact_payload = {
            "sect_id": str(sect.id),
            "generation_id": str(impact.generation_id),
            "history_digest": impact.history_digest,
            "available_options": list(impact.available_options),
            "vulnerabilities": list(impact.vulnerabilities),
            "source_event_ids": [str(value) for value in impact.source_event_ids],
            "ruleset_version": impact.ruleset_version,
            "simulation_date": simulation_date.isoformat(),
            "authority": "context_only",
        }
        await self._session.execute(
            insert(WorldHistoryLegacyORM)
            .values(
                id=legacy_row_id,
                sect_id=sect.id,
                generation_id=legacy.generation_id,
                source_generation_ids=[str(value) for value in legacy.source_generation_ids],
                history_digest=legacy.history_digest,
                projection_event_id=legacy_event_id,
                projection=legacy_payload,
                updated_at=now,
                simulation_date=simulation_date,
            )
            .on_conflict_do_update(
                constraint="uq_world_history_legacy_generation",
                set_={
                    "source_generation_ids": [str(value) for value in legacy.source_generation_ids],
                    "history_digest": legacy.history_digest,
                    "projection_event_id": legacy_event_id,
                    "projection": legacy_payload,
                    "updated_at": now,
                    "simulation_date": simulation_date,
                },
            )
        )
        await self._session.execute(
            insert(FutureGenerationImpactORM)
            .values(
                id=impact_row_id,
                sect_id=sect.id,
                generation_id=impact.generation_id,
                legacy_projection_id=legacy_row_id,
                impact_event_id=impact_event_id,
                history_digest=impact.history_digest,
                available_options=impact_payload["available_options"],
                vulnerabilities=impact_payload["vulnerabilities"],
                source_event_ids=impact_payload["source_event_ids"],
                ruleset_version=impact.ruleset_version,
                updated_at=now,
                simulation_date=simulation_date,
            )
            .on_conflict_do_update(
                constraint="uq_future_generation_impact",
                set_={
                    "impact_event_id": impact_event_id,
                    "history_digest": impact.history_digest,
                    "available_options": impact_payload["available_options"],
                    "vulnerabilities": impact_payload["vulnerabilities"],
                    "source_event_ids": impact_payload["source_event_ids"],
                    "ruleset_version": impact.ruleset_version,
                    "updated_at": now,
                    "simulation_date": simulation_date,
                },
            )
        )
        events = (
            (legacy_event_id, WorldHistoryLegacyProjectedEvent, legacy_payload),
            (impact_event_id, WorldHistoryImpactProjectedEvent, impact_payload),
        )
        world_events = []
        for event_id, event_class, payload in events:
            if (
                await self._session.scalar(
                    select(WorldEventORM.event_id).where(WorldEventORM.event_id == event_id)
                )
                is not None
            ):
                continue
            if await self._session.get(EventORM, event_id) is None:
                self._session.add(
                    EventORM(
                        id=event_id,
                        sect_id=sect.id,
                        event_type=EventType.DISCOVERY,
                        severity=0.45,
                        context={"system": "world_history", **payload},
                        occurred_at=now,
                        simulation_date=simulation_date,
                    )
                )
            world_events.append(
                event_class(
                    meta=EventMetadata(
                        event_id=event_id,
                        stream_id=sect.id,
                        actor_id=sect.player_id,
                        sect_id=sect.id,
                        occurred_at=now,
                        simulation_date=simulation_date,
                        causation_id=(
                            impact.source_event_ids[0] if impact.source_event_ids else None
                        ),
                    ),
                    payload=payload,
                )
            )
        await self._event_store.append_many_in_session(self._session, world_events)

    async def _get_source(self, event_id: uuid.UUID):
        world = await self._session.scalar(
            select(WorldEventORM).where(WorldEventORM.event_id == event_id)
        )
        if world is not None:
            return world, "world"
        narrative = await self._session.get(EventORM, event_id)
        if narrative is not None:
            return narrative, "event"
        raise ValueError("history evidence must cite a persisted canonical event")

    async def _source_qualifies(
        self,
        *,
        source,
        source_type: str,
        entity_id: uuid.UUID,
        evidence_kind: HistoryEvidenceKind,
        polarity: HistoryPolarity,
        generation_id: uuid.UUID,
        weight: int,
    ) -> bool:
        if (
            source_type == "world"
            and source.kind in {kind.value for kind in RECORD_REVIEW_EVENT_KINDS}
        ) or (source_type == "event" and source.event_type in RECORD_REVIEW_EVENT_TYPES):
            return False
        source_payload = source.payload if source_type == "world" else source.context
        declared = (
            source_payload.get("world_history_evidence")
            if isinstance(source_payload, dict)
            else None
        )
        matching = (
            [
                item
                for item in declared
                if isinstance(item, dict)
                and item.get("entity_id") == str(entity_id)
                and item.get("generation_id") == str(generation_id)
                and item.get("evidence_kind") == evidence_kind.value
                and item.get("polarity") == polarity.value
                and item.get("weight", 1) == weight
            ]
            if isinstance(declared, list)
            else []
        )
        if len(matching) != 1:
            return False
        if evidence_kind is HistoryEvidenceKind.COUNTER_EVIDENCE:
            fact = (
                source_payload.get("history_counter_evidence")
                if isinstance(source_payload, dict)
                else None
            )
            return (
                polarity is HistoryPolarity.CONTRADICTS
                and isinstance(fact, dict)
                and fact.get("entity_id") == str(entity_id)
                and isinstance(fact.get("basis_key"), str)
                and bool(fact["basis_key"].strip())
            )
        if polarity is not HistoryPolarity.SUPPORTS:
            return False
        if evidence_kind is HistoryEvidenceKind.SITE:
            if (
                source_type != "world"
                or source.kind != "historical_site.created"
                or source.payload.get("site_id") != str(entity_id)
            ):
                return False
            return (
                await self._session.scalar(
                    select(HistoricalSiteORM.id).where(HistoricalSiteORM.id == entity_id)
                )
                is not None
            )
        if evidence_kind is HistoryEvidenceKind.SCAR:
            if source_type != "world" or source.kind != "world.disaster.archive_destroyed":
                return False
            payload = source.payload if isinstance(source.payload, dict) else {}
            impact = payload.get("archive_impact")
            try:
                return (
                    isinstance(impact, dict)
                    and int(impact.get("records_lost", 0)) > 0
                    and entity_id == uuid.UUID(str(impact["archive_id"]))
                )
            except (KeyError, TypeError, ValueError):
                return False
        if evidence_kind is HistoryEvidenceKind.FRAGMENT:
            fragment = await self._session.scalar(
                select(DiscoveryFragmentORM).where(
                    DiscoveryFragmentORM.id == entity_id,
                    DiscoveryFragmentORM.source_event_id == source.event_id,
                )
            )
            return fragment is not None
        if evidence_kind is HistoryEvidenceKind.LEGEND:
            if source_type != "world" or source.kind != "legendary_discovery.evaluated":
                return False
            return (
                await self._session.scalar(
                    select(LegendaryDiscoveryORM.id).where(
                        LegendaryDiscoveryORM.id == entity_id,
                        LegendaryDiscoveryORM.sect_id == source.sect_id,
                        LegendaryDiscoveryORM.status.in_(("emergent", "contested")),
                        LegendaryDiscoveryORM.evaluation_event_id == source.event_id,
                    )
                )
                is not None
            )
        if evidence_kind is HistoryEvidenceKind.REDISCOVERY:
            if (
                source_type != "world"
                or source.kind != "discovery.lifecycle.transition"
                or source.payload.get("to_state") != "rediscovered"
                or source.payload.get("discovery_id") != str(entity_id)
            ):
                return False
            return (
                await self._session.scalar(
                    select(DiscoveryTransitionORM.id).where(
                        DiscoveryTransitionORM.discovery_id == entity_id,
                        DiscoveryTransitionORM.source_event_id == source.event_id,
                        DiscoveryTransitionORM.to_state == "rediscovered",
                    )
                )
                is not None
            )
        if evidence_kind is HistoryEvidenceKind.TRADITION:
            context = (
                source.context
                if source_type == "event" and isinstance(source.context, dict)
                else {}
            )
            return (
                source_type == "event"
                and source.event_type.value == "discovery"
                and context.get("system") == "tradition"
                and context.get("stage") == "established"
                and isinstance(context.get("tradition_key"), str)
                and entity_id
                == tradition_history_entity_id(source.sect_id, context["tradition_key"])
            )
        return False

    @staticmethod
    def _legacy_payload(legacy: LegacyProjection) -> dict[str, object]:
        return {
            "sect_id": str(legacy.sect_id),
            "generation_id": str(legacy.generation_id),
            "source_generation_ids": [str(value) for value in legacy.source_generation_ids],
            "history_digest": legacy.history_digest,
            "sites": [str(value) for value in legacy.sites],
            "scars": [str(value) for value in legacy.scars],
            "fragments": [str(value) for value in legacy.fragments],
            "legends": [str(value) for value in legacy.legends],
            "rediscoveries": [str(value) for value in legacy.rediscoveries],
            "traditions": [str(value) for value in legacy.traditions],
            "counter_evidence": [str(value) for value in legacy.counter_evidence],
            "has_independent_counter_evidence": legacy.has_independent_counter_evidence,
            "evidence_event_ids": [str(value) for value in legacy.evidence_event_ids],
            "ruleset_version": legacy.ruleset_version,
        }

    @staticmethod
    def _aware_utc(value: datetime) -> datetime:
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
