"""Emit site-origin events only from committed, typed canonical source outcomes."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.domain.agents.route_detection import active_site_hazard_fact, source_detection_threshold
from wuxia.domain.agents.survival_retreat import bounded_value
from wuxia.domain.event_sourcing.events import (
    EventKind,
    EventMetadata,
    MigrationSettledEvent,
    MigrationSiteOriginEvent,
    SectCollapseEvent,
    SectCollapseSiteOriginEvent,
    SiteHazardRecordedEvent,
    VerifiedDiscoveryEvent,
    VerifiedDiscoverySiteOriginEvent,
    WarResolvedEvent,
    WarSiteOriginEvent,
    WorldEvent,
)
from wuxia.domain.event_sourcing.store import IdempotencyConflictError
from wuxia.domain.sites.lifecycle import (
    SiteLifecycle,
    SiteOriginFacts,
    SiteOriginFamily,
)
from wuxia.domain.sites.source_predicates import VisibilityScope
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.historical_sites import HistoricalSiteORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.world_events import WorldEventORM
from wuxia.infrastructure.event_sourcing.outbox import EventOutbox
from wuxia.infrastructure.event_sourcing.postgres_event_store import PostgresEventStore

_SOURCE_FAMILIES = {
    "discovery.verified": SiteOriginFamily.DISCOVERY,
    "sect.collapse": SiteOriginFamily.COLLAPSE,
    "war.resolved": SiteOriginFamily.WAR,
    "migration.settled": SiteOriginFamily.MIGRATION,
}
_ORIGIN_EVENT_CLASSES = {
    SiteOriginFamily.DISCOVERY: VerifiedDiscoverySiteOriginEvent,
    SiteOriginFamily.COLLAPSE: SectCollapseSiteOriginEvent,
    SiteOriginFamily.WAR: WarSiteOriginEvent,
    SiteOriginFamily.MIGRATION: MigrationSiteOriginEvent,
}
_ORIGIN_EVENT_KINDS = {
    SiteOriginFamily.DISCOVERY: EventKind.SITE_ORIGIN_DISCOVERY,
    SiteOriginFamily.COLLAPSE: EventKind.SITE_ORIGIN_COLLAPSE,
    SiteOriginFamily.WAR: EventKind.SITE_ORIGIN_WAR,
    SiteOriginFamily.MIGRATION: EventKind.SITE_ORIGIN_MIGRATION,
}
_SOURCE_EVENT_CLASSES = {
    SiteOriginFamily.DISCOVERY: VerifiedDiscoveryEvent,
    SiteOriginFamily.COLLAPSE: SectCollapseEvent,
    SiteOriginFamily.WAR: WarResolvedEvent,
    SiteOriginFamily.MIGRATION: MigrationSettledEvent,
}


class SiteOriginEventProducer:
    """Translate committed source outcomes into the site projector's narrow contract."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._event_store = PostgresEventStore(
            lambda: session,
            outbox=EventOutbox(lambda: session),
        )

    async def record_site_hazard(
        self,
        *,
        actor_id: uuid.UUID,
        sect_id: uuid.UUID,
        site_id: uuid.UUID,
        idempotency_key: str,
        active: bool,
        perception_difficulty: int,
        occurred_at: datetime,
        public_exposure: bool = False,
        retreat_difficulty: int | None = None,
    ) -> uuid.UUID:
        """Internal explicit command after the owning system commits a passage hazard."""
        from wuxia.core.config import settings

        if not settings.perception_detection_enabled:
            raise ValueError("Perception detection is disabled.")
        key = idempotency_key.strip()
        if not key or len(key) > 160 or occurred_at.tzinfo is None:
            raise ValueError("A bounded idempotency key and aware occurrence time are required.")
        if type(active) is not bool or type(public_exposure) is not bool:
            raise ValueError("Hazard state and public exposure must be explicit booleans.")
        source_detection_threshold({"perception_difficulty": perception_difficulty})
        if retreat_difficulty is not None:
            bounded_value(retreat_difficulty)
        site = await self._session.get(HistoricalSiteORM, site_id)
        sect = await self._session.get(SectORM, sect_id)
        if site is None or sect is None or site.origin_sect_id != sect_id:
            raise ValueError("Hazard requires an existing same-sect site.")
        source = await self._session.scalar(
            select(WorldEventORM).where(WorldEventORM.event_id == site.source_event_id)
        )
        if source is None or source.sect_id != sect_id:
            raise ValueError("Hazard requires a same-sect canonical site origin.")
        if actor_id != sect.player_id:
            member = await self._session.scalar(
                select(AgentORM.id).where(AgentORM.id == actor_id, AgentORM.sect_id == sect_id)
            )
            if member is None:
                raise PermissionError("Hazard source actor must belong to the sect.")
        raw = {
            "site_id": str(site.id),
            "subject_id": str(site.source_subject_id),
            "region_id": str(site.region_id),
            "origin_sect_id": str(sect_id),
            "visibility_scope": site.visibility_scope,
            "public_exposure": public_exposure,
            "hazard_type": "unstable_passage",
            "active": active,
            "perception_difficulty": perception_difficulty,
        }
        if retreat_difficulty is not None:
            raw["retreat_difficulty"] = retreat_difficulty
        event_id = uuid.uuid5(uuid.NAMESPACE_URL, f"wuxia:site-hazard-v1:{sect_id}:{key}")
        active_site_hazard_fact(
            source_event_id=event_id,
            source_event_kind=EventKind.SITE_HAZARD_RECORDED.value,
            source_sect_id=sect_id,
            source_payload={"site_hazard_facts": {**raw, "active": True}},
            sect_id=sect_id,
            site_id=site.id,
            subject_id=site.source_subject_id,
            region_id=site.region_id,
            visibility_scope=site.visibility_scope,
        )
        event = SiteHazardRecordedEvent(
            meta=EventMetadata(
                event_id=event_id, stream_id=sect_id, actor_id=actor_id, sect_id=sect_id,
                occurred_at=occurred_at, causation_id=site.source_event_id,
            ),
            payload={"site_hazard_facts": raw},
        )
        try:
            await self._event_store.append_many_in_session(self._session, [event])
        except IdempotencyConflictError as exc:
            raise ValueError(
                "Hazard idempotency key was reused with different source facts."
            ) from exc
        return event_id

    async def record_source_outcome(
        self,
        *,
        family: SiteOriginFamily,
        actor_id: uuid.UUID,
        sect_id: uuid.UUID,
        idempotency_key: str,
        subject_id: uuid.UUID,
        region_id: uuid.UUID,
        visibility_scope: VisibilityScope,
        public_exposure: bool,
        source_facts: dict[str, object],
        occurred_at: datetime,
    ) -> uuid.UUID:
        """Record an outcome already decided by its owning deterministic system."""
        key = idempotency_key.strip()
        if not key or len(key) > 160:
            raise ValueError("idempotency_key must contain 1-160 characters")
        if occurred_at.tzinfo is None:
            raise ValueError("occurred_at must be timezone-aware")
        if not isinstance(source_facts, dict):
            raise ValueError("source_facts must be a structured object")
        if "perception_difficulty" in source_facts:
            source_detection_threshold(source_facts)
        sect = await self._session.get(SectORM, sect_id)
        if sect is None:
            raise ValueError("source outcome requires an existing sect")
        if actor_id != sect.player_id:
            member_id = await self._session.scalar(
                select(AgentORM.id).where(
                    AgentORM.id == actor_id,
                    AgentORM.sect_id == sect_id,
                )
            )
            if member_id is None:
                raise PermissionError("source actor must belong to the originating sect")

        facts_payload = {
            **source_facts,
            "family": family.value,
            "subject_id": str(subject_id),
            "origin_sect_id": str(sect_id),
            "region_id": str(region_id),
            "visibility_scope": visibility_scope.value,
            "public_exposure": public_exposure,
        }
        decision = SiteLifecycle.evaluate_origin(
            SiteOriginFacts(
                source_event_id=uuid.UUID(int=0),
                source_event_kind=_ORIGIN_EVENT_KINDS[family].value,
                family=family,
                subject_id=subject_id,
                region_id=region_id,
                origin_sect_id=sect_id,
                visibility_scope=visibility_scope,
                source_facts=facts_payload,
                public_exposure=public_exposure,
            )
        )
        if not decision.qualifies:
            reason = decision.rejection.value if decision.rejection else "unknown"
            raise ValueError(f"source facts do not qualify for a site: {reason}")

        event_id = uuid.uuid5(
            uuid.NAMESPACE_URL,
            f"wuxia:site-origin-source-v1:{family.value}:{sect_id}:{key}",
        )
        event: WorldEvent = _SOURCE_EVENT_CLASSES[family](
            meta=EventMetadata(
                event_id=event_id,
                stream_id=sect_id,
                actor_id=actor_id,
                sect_id=sect_id,
                occurred_at=occurred_at,
            ),
            payload={"site_origin_facts": facts_payload},
        )
        await self._event_store.append_many_in_session(self._session, [event])
        return event_id

    async def emit_from_source(self, source: WorldEventORM) -> uuid.UUID | None:
        family = _SOURCE_FAMILIES.get(source.kind)
        if family is None:
            return None
        raw_facts = source.payload.get("site_origin_facts")
        if not isinstance(raw_facts, dict) or raw_facts.get("family") != family.value:
            return None
        try:
            subject_id = uuid.UUID(str(raw_facts["subject_id"]))
            region_id = uuid.UUID(str(raw_facts["region_id"]))
            origin_sect_id = uuid.UUID(str(raw_facts["origin_sect_id"]))
            visibility = VisibilityScope(str(raw_facts["visibility_scope"]))
        except (KeyError, TypeError, ValueError):
            return None
        if origin_sect_id != source.sect_id:
            return None

        origin_kind = _ORIGIN_EVENT_KINDS[family].value
        facts = SiteOriginFacts(
            source_event_id=source.event_id,
            source_event_kind=origin_kind,
            family=family,
            subject_id=subject_id,
            region_id=region_id,
            origin_sect_id=origin_sect_id,
            visibility_scope=visibility,
            source_facts=raw_facts,
            public_exposure=bool(raw_facts.get("public_exposure", False)),
        )
        decision = SiteLifecycle.evaluate_origin(facts)
        if not decision.qualifies:
            return None

        event_id = uuid.uuid5(source.event_id, f"historical-site-origin-v1:{family.value}")
        event_cls = _ORIGIN_EVENT_CLASSES[family]
        event: WorldEvent = event_cls(
            meta=EventMetadata(
                event_id=event_id,
                stream_id=source.stream_id,
                actor_id=source.actor_id,
                sect_id=source.sect_id,
                occurred_at=source.occurred_at,
                correlation_id=uuid.UUID(source.metadata_json["correlation_id"])
                if source.metadata_json.get("correlation_id")
                else None,
                causation_id=source.event_id,
            ),
            payload={
                "source_event_id": str(source.event_id),
                "site_origin_facts": raw_facts,
            },
        )
        await self._event_store.append_many_in_session(self._session, [event])
        return event_id
