"""Emit site-origin events only from committed, typed canonical source outcomes."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.domain.event_sourcing.events import (
    EventKind,
    EventMetadata,
    MigrationSettledEvent,
    MigrationSiteOriginEvent,
    SectCollapseEvent,
    SectCollapseSiteOriginEvent,
    VerifiedDiscoveryEvent,
    VerifiedDiscoverySiteOriginEvent,
    WarResolvedEvent,
    WarSiteOriginEvent,
    WorldEvent,
)
from wuxia.domain.sites.lifecycle import (
    SiteLifecycle,
    SiteOriginFacts,
    SiteOriginFamily,
)
from wuxia.domain.sites.source_predicates import VisibilityScope
from wuxia.infrastructure.database.orm.agents import AgentORM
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
