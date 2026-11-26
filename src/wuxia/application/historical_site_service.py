"""Canonical, idempotent Historical Site creation and evolution materialization."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.domain.event_sourcing.events import (
    EventMetadata,
    SiteCreatedEvent,
    SiteEvolutionEvent,
    WorldEvent,
)
from wuxia.domain.events.models import EventType
from wuxia.domain.sites.lifecycle import (
    SiteEvolution,
    SiteLifecycle,
    SiteLifecycleRejection,
    SiteLifecycleState,
    SiteOriginFacts,
    SiteOriginFamily,
)
from wuxia.domain.sites.source_predicates import SiteResolutionProfile, VisibilityScope
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.historical_sites import HistoricalSiteORM
from wuxia.infrastructure.database.orm.site_evolutions import SiteEvolutionORM
from wuxia.infrastructure.database.orm.world_events import WorldEventORM
from wuxia.infrastructure.event_sourcing.outbox import EventOutbox
from wuxia.infrastructure.event_sourcing.postgres_event_store import PostgresEventStore

_ORIGIN_KIND = {
    SiteOriginFamily.DISASTER: "world.disaster.occurred",
    SiteOriginFamily.DISCOVERY: "historical_site.origin.discovery",
    SiteOriginFamily.COLLAPSE: "historical_site.origin.collapse",
    SiteOriginFamily.WAR: "historical_site.origin.war",
    SiteOriginFamily.MIGRATION: "historical_site.origin.migration",
}


class HistoricalSiteService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._event_store = PostgresEventStore(
            lambda: session,
            outbox=EventOutbox(lambda: session),
        )

    async def materialize_origin(
        self,
        *,
        source_event_id: uuid.UUID,
        family: SiteOriginFamily,
        resolution_profile: SiteResolutionProfile | None = None,
    ) -> HistoricalSiteORM | None:
        source = await self._session.scalar(
            select(WorldEventORM).where(WorldEventORM.event_id == source_event_id)
        )
        if source is None or source.kind != _ORIGIN_KIND[family]:
            return None
        payload_facts = source.payload.get("site_origin_facts")
        if not isinstance(payload_facts, dict) or payload_facts.get("family") != family.value:
            return None
        try:
            facts = SiteOriginFacts(
                source_event_id=source.event_id,
                source_event_kind=source.kind,
                family=family,
                subject_id=uuid.UUID(str(payload_facts["subject_id"])),
                region_id=uuid.UUID(str(payload_facts["region_id"])),
                origin_sect_id=uuid.UUID(str(source.sect_id)),
                visibility_scope=VisibilityScope(str(payload_facts["visibility_scope"])),
                source_facts=payload_facts,
                public_exposure=bool(payload_facts.get("public_exposure", False)),
            )
        except (KeyError, TypeError, ValueError):
            return None
        if (
            payload_facts.get("origin_sect_id") != str(source.sect_id)
            or payload_facts.get("region_id") != str(facts.region_id)
            or payload_facts.get("subject_id") != str(facts.subject_id)
        ):
            return None
        decision = SiteLifecycle.evaluate_origin(facts)
        if not decision.qualifies or decision.site_kind is None or decision.initial_state is None:
            return None

        site_id = uuid.uuid5(
            source.event_id,
            f"historical-site-v1:{decision.site_kind}:{facts.subject_id}",
        )
        now = source.occurred_at
        await self._session.execute(
            insert(HistoricalSiteORM)
            .values(
                id=site_id,
                source_event_id=source.event_id,
                site_kind=decision.site_kind,
                origin_family=family.value,
                source_subject_id=facts.subject_id,
                region_id=facts.region_id,
                origin_sect_id=facts.origin_sect_id,
                visibility_scope=facts.visibility_scope.value,
                lifecycle_state=decision.initial_state.value,
                version=1,
                resolution_profile=(
                    resolution_profile.to_payload() if resolution_profile is not None else None
                ),
                last_transition_event_id=uuid.uuid5(
                    source.event_id,
                    f"historical-site-evolution-v1:{site_id}:{decision.initial_state.value}",
                ),
                created_at=now,
            )
            .on_conflict_do_nothing(constraint="uq_historical_sites_replay_key")
        )
        site = await self._session.scalar(
            select(HistoricalSiteORM)
            .where(
                HistoricalSiteORM.source_event_id == source.event_id,
                HistoricalSiteORM.site_kind == decision.site_kind,
                HistoricalSiteORM.source_subject_id == facts.subject_id,
            )
            .with_for_update()
        )
        if site is None:
            return None

        evolution = SiteLifecycle.evolve(
            site_id=site.id,
            source_event_id=source.event_id,
            source_family=family,
            from_state=None,
            to_state=decision.initial_state,
            reason=f"Qualified {family.value} source event {source.event_id}.",
        )
        if isinstance(evolution, SiteLifecycleRejection):
            raise ValueError(f"site origin transition rejected: {evolution.value}")
        await self._persist_evolution(
            site=site,
            evolution=evolution,
            source=source,
            created=True,
        )
        return site

    async def evolve(
        self,
        *,
        site_id: uuid.UUID,
        source_event_id: uuid.UUID,
        family: SiteOriginFamily,
        target_state: SiteLifecycleState,
        reason: str,
    ) -> SiteEvolution | SiteLifecycleRejection:
        source = await self._session.scalar(
            select(WorldEventORM).where(WorldEventORM.event_id == source_event_id)
        )
        if source is None:
            return SiteLifecycleRejection.SOURCE_EVENT_REQUIRED
        site = await self._session.scalar(
            select(HistoricalSiteORM).where(HistoricalSiteORM.id == site_id).with_for_update()
        )
        if site is None:
            return SiteLifecycleRejection.INVALID_TRANSITION
        transition_facts = source.payload.get("site_evolution")
        if (
            not isinstance(transition_facts, dict)
            or transition_facts.get("site_id") != str(site_id)
            or transition_facts.get("to_state") != target_state.value
        ):
            return SiteLifecycleRejection.SOURCE_EVENT_REQUIRED
        if site.origin_family != family.value:
            return SiteLifecycleRejection.INVALID_TRANSITION
        try:
            current = SiteLifecycleState(site.lifecycle_state)
        except ValueError:
            return SiteLifecycleRejection.INVALID_TRANSITION
        evolution = SiteLifecycle.evolve(
            site_id=site.id,
            source_event_id=source.event_id,
            source_family=family,
            from_state=current,
            to_state=target_state,
            reason=reason,
        )
        if isinstance(evolution, SiteLifecycleRejection):
            return evolution
        await self._persist_evolution(site=site, evolution=evolution, source=source, created=False)
        return evolution

    async def _persist_evolution(
        self,
        *,
        site: HistoricalSiteORM,
        evolution: SiteEvolution,
        source: WorldEventORM,
        created: bool,
    ) -> None:
        existing = await self._session.get(SiteEvolutionORM, evolution.id)
        if existing is not None:
            return
        version = 1 if created else site.version + 1
        site.lifecycle_state = evolution.to_state.value
        site.version = version
        site.last_transition_event_id = evolution.id
        self._session.add(
            SiteEvolutionORM(
                id=evolution.id,
                site_id=site.id,
                source_event_id=evolution.source_event_id,
                event_id=evolution.id,
                from_state=evolution.from_state.value if evolution.from_state else None,
                to_state=evolution.to_state.value,
                source_family=evolution.source_family.value,
                reason=evolution.reason,
                site_version=version,
                occurred_at=source.occurred_at,
                simulation_date=source.simulation_date,
            )
        )
        payload = {
            "site_id": str(site.id),
            "site_kind": site.site_kind,
            "source_family": evolution.source_family.value,
            "source_event_id": str(source.event_id),
            "source_subject_id": str(site.source_subject_id),
            "region_id": str(site.region_id),
            "visibility_scope": site.visibility_scope,
            "from_state": evolution.from_state.value if evolution.from_state else None,
            "to_state": evolution.to_state.value,
            "site_version": version,
            "reason": evolution.reason,
        }
        events: list[WorldEvent] = []
        if created:
            created_event_id = uuid.uuid5(source.event_id, f"historical-site-created-v1:{site.id}")
            self._session.add(
                EventORM(
                    id=created_event_id,
                    sect_id=source.sect_id,
                    event_type=EventType.SITE_CREATION,
                    severity=0.5,
                    context={"source": "historical_site_lifecycle", **payload},
                    occurred_at=source.occurred_at,
                    simulation_date=source.simulation_date,
                )
            )
            events.append(
                SiteCreatedEvent(
                    meta=EventMetadata(
                        event_id=created_event_id,
                        stream_id=source.stream_id,
                        actor_id=source.actor_id,
                        sect_id=source.sect_id,
                        occurred_at=source.occurred_at,
                        simulation_date=source.simulation_date,
                        causation_id=source.event_id,
                    ),
                    payload=payload,
                )
            )
        self._session.add(
            EventORM(
                id=evolution.id,
                sect_id=source.sect_id,
                event_type=EventType.SITE_EVOLUTION,
                severity=0.5,
                context={"source": "historical_site_lifecycle", **payload},
                occurred_at=source.occurred_at,
                simulation_date=source.simulation_date,
            )
        )
        events.append(
            SiteEvolutionEvent(
                meta=EventMetadata(
                    event_id=evolution.id,
                    stream_id=source.stream_id,
                    actor_id=source.actor_id,
                    sect_id=source.sect_id,
                    occurred_at=source.occurred_at,
                    simulation_date=source.simulation_date,
                    causation_id=source.event_id,
                ),
                payload=payload,
            )
        )
        await self._event_store.append_many_in_session(self._session, events)
        await self._session.flush()
