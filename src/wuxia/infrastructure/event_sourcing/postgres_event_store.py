"""PostgreSQL-backed event store implementation."""

import uuid
from collections import defaultdict
from collections.abc import Callable

from sqlalchemy import Select, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.domain.event_sourcing.events import (
    ArchiveDestroyedEvent,
    BreakthroughEvent,
    CanonicalDiscoveryEvent,
    ConflictEvent,
    DailyAgentActionEvent,
    DiscoveryContestCandidateEvent,
    DiscoveryContestConsensusEvidenceEvent,
    DiscoveryContestDisputeEvidenceEvent,
    DiscoveryContestResolutionEvidenceEvent,
    DiscoveryContestResolvedEvent,
    DiscoveryContestSchismEvidenceEvent,
    DiscoveryContestSynthesisEvidenceEvent,
    DiscoveryForgottenEvent,
    DiscoveryFragmentRecordedEvent,
    DiscoveryHypothesisEvent,
    DiscoveryMilestoneEvent,
    DiscoveryRecoveryEvidenceEvent,
    DiscoveryRediscoveredEvent,
    EventKind,
    EventMetadata,
    ExpeditionResolvedEvent,
    ExplorationEvent,
    InvestigationEvent,
    LegendaryDiscoveryEvaluatedEvent,
    LostDiscoveryTransitionEvent,
    MigrationSettledEvent,
    MigrationSiteOriginEvent,
    PromotionEvent,
    SectCollapseEvent,
    SectCollapseSiteOriginEvent,
    SiteCreatedEvent,
    SiteEvolutionEvent,
    TrainingEvent,
    VerifiedDiscoveryEvent,
    VerifiedDiscoverySiteOriginEvent,
    WarResolvedEvent,
    WarSiteOriginEvent,
    WorldDisasterOccurredEvent,
    WorldEvent,
    WorldGenerationOpenedEvent,
    WorldHistoryEvidenceRecordedEvent,
    WorldHistoryImpactProjectedEvent,
    WorldHistoryLegacyProjectedEvent,
)
from wuxia.domain.event_sourcing.store import (
    IdempotencyConflictError,
    IEventStore,
    OptimisticConcurrencyError,
)
from wuxia.infrastructure.database.orm.world_events import WorldEventORM
from wuxia.infrastructure.event_sourcing.outbox import EventOutbox

_EVENT_CLASS = {
    EventKind.DAILY_AGENT_ACTION: DailyAgentActionEvent,
    EventKind.TRAINING: TrainingEvent,
    EventKind.EXPLORATION: ExplorationEvent,
    EventKind.CONFLICT: ConflictEvent,
    EventKind.PROMOTION: PromotionEvent,
    EventKind.BREAKTHROUGH: BreakthroughEvent,
    EventKind.INVESTIGATION: InvestigationEvent,
    EventKind.EXPEDITION: ExpeditionResolvedEvent,
    EventKind.DISCOVERY: CanonicalDiscoveryEvent,
    EventKind.SITE_CREATED: SiteCreatedEvent,
    EventKind.SITE_EVOLVED: SiteEvolutionEvent,
    EventKind.SITE_ORIGIN_DISCOVERY: VerifiedDiscoverySiteOriginEvent,
    EventKind.SITE_ORIGIN_COLLAPSE: SectCollapseSiteOriginEvent,
    EventKind.SITE_ORIGIN_WAR: WarSiteOriginEvent,
    EventKind.SITE_ORIGIN_MIGRATION: MigrationSiteOriginEvent,
    EventKind.VERIFIED_DISCOVERY: VerifiedDiscoveryEvent,
    EventKind.SECT_COLLAPSE: SectCollapseEvent,
    EventKind.WAR_RESOLVED: WarResolvedEvent,
    EventKind.MIGRATION_SETTLED: MigrationSettledEvent,
    EventKind.DISCOVERY_LIFECYCLE: LostDiscoveryTransitionEvent,
    EventKind.DISCOVERY_FORGOTTEN: DiscoveryForgottenEvent,
    EventKind.DISCOVERY_FRAGMENT_RECORDED: DiscoveryFragmentRecordedEvent,
    EventKind.DISCOVERY_RECOVERY_EVIDENCE: DiscoveryRecoveryEvidenceEvent,
    EventKind.DISCOVERY_CONTEST_CANDIDATE: DiscoveryContestCandidateEvent,
    EventKind.DISCOVERY_CONTEST_RESOLUTION_EVIDENCE: DiscoveryContestResolutionEvidenceEvent,
    EventKind.DISCOVERY_CONTEST_CONSENSUS_EVIDENCE: DiscoveryContestConsensusEvidenceEvent,
    EventKind.DISCOVERY_CONTEST_DISPUTE_EVIDENCE: DiscoveryContestDisputeEvidenceEvent,
    EventKind.DISCOVERY_CONTEST_SCHISM_EVIDENCE: DiscoveryContestSchismEvidenceEvent,
    EventKind.DISCOVERY_CONTEST_SYNTHESIS_EVIDENCE: DiscoveryContestSynthesisEvidenceEvent,
    EventKind.DISCOVERY_CONTEST_RESOLVED: DiscoveryContestResolvedEvent,
    EventKind.LEGENDARY_DISCOVERY_EVALUATED: LegendaryDiscoveryEvaluatedEvent,
    EventKind.WORLD_HISTORY_EVIDENCE_RECORDED: WorldHistoryEvidenceRecordedEvent,
    EventKind.WORLD_HISTORY_LEGACY_PROJECTED: WorldHistoryLegacyProjectedEvent,
    EventKind.WORLD_HISTORY_IMPACT_PROJECTED: WorldHistoryImpactProjectedEvent,
    EventKind.WORLD_GENERATION_OPENED: WorldGenerationOpenedEvent,
    EventKind.WORLD_HISTORY_EVIDENCE_RECORDED: WorldHistoryEvidenceRecordedEvent,
    EventKind.WORLD_HISTORY_LEGACY_PROJECTED: WorldHistoryLegacyProjectedEvent,
    EventKind.WORLD_HISTORY_IMPACT_PROJECTED: WorldHistoryImpactProjectedEvent,
    EventKind.LEGENDARY_DISCOVERY_EVALUATED: LegendaryDiscoveryEvaluatedEvent,
    EventKind.DISCOVERY_HYPOTHESIS: DiscoveryHypothesisEvent,
    EventKind.DISCOVERY_MILESTONE: DiscoveryMilestoneEvent,
    EventKind.DISCOVERY_REDISCOVERED: DiscoveryRediscoveredEvent,
    EventKind.WORLD_DISASTER_OCCURRED: WorldDisasterOccurredEvent,
    EventKind.ARCHIVE_DESTROYED: ArchiveDestroyedEvent,
}


class PostgresEventStore(IEventStore):
    """
    Durable append-only event store.

    Concurrency model:
      - per-stream optimistic versioning with unique(stream_id, stream_version)
      - global ordering via global_position (bigserial)
    """

    def __init__(
        self,
        session_factory: Callable[[], AsyncSession],
        *,
        outbox: EventOutbox | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._outbox = outbox

    async def append(self, event: WorldEvent, *, expected_version: int | None = None) -> None:
        await self.append_many([event], expected_version=expected_version)

    async def append_many(
        self,
        events: list[WorldEvent],
        *,
        expected_version: int | None = None,
    ) -> None:
        if not events:
            return

        stream_groups: dict[uuid.UUID, list[WorldEvent]] = defaultdict(list)
        for event in events:
            stream_groups[event.meta.stream_id].append(event)

        if expected_version is not None and len(stream_groups) != 1:
            raise ValueError("expected_version is only supported for a single stream append.")

        async with self._session_factory() as session:
            try:
                await self.append_many_in_session(
                    session, events, expected_version=expected_version
                )
                await session.commit()
            except IntegrityError as exc:
                await session.rollback()
                raise OptimisticConcurrencyError(
                    "Concurrent stream update detected while appending events."
                ) from exc

    async def append_many_in_session(
        self,
        session: AsyncSession,
        events: list[WorldEvent],
        *,
        expected_version: int | None = None,
    ) -> None:
        """Append without committing; the caller owns the effects/outbox transaction."""
        stream_groups: dict[uuid.UUID, list[WorldEvent]] = defaultdict(list)
        for event in events:
            stream_groups[event.meta.stream_id].append(event)
        if expected_version is not None and len(stream_groups) != 1:
            raise ValueError("expected_version is only supported for a single stream append.")
        for stream_id, stream_events in stream_groups.items():
            current_version = await self._current_stream_version_for_update(session, stream_id)
            if expected_version is not None and current_version != expected_version:
                raise OptimisticConcurrencyError(
                    f"Expected version {expected_version}, current version is {current_version}."
                )
            for event in stream_events:
                existing = await session.scalar(
                    select(WorldEventORM).where(WorldEventORM.event_id == event.meta.event_id)
                )
                if existing is not None:
                    if self._matches(existing, event):
                        continue
                    raise IdempotencyConflictError(
                        f"Event id {event.meta.event_id} already exists with different content."
                    )
                current_version += 1
                session.add(
                    WorldEventORM(
                        event_id=event.meta.event_id,
                        stream_id=stream_id,
                        stream_version=current_version,
                        kind=event.kind,
                        actor_id=event.meta.actor_id,
                        sect_id=event.meta.sect_id,
                        occurred_at=event.meta.occurred_at,
                        payload=event.payload,
                        metadata_json={
                            "correlation_id": str(event.meta.correlation_id)
                            if event.meta.correlation_id
                            else None,
                            "causation_id": str(event.meta.causation_id)
                            if event.meta.causation_id
                            else None,
                            "version": event.meta.version,
                        },
                    )
                )
                if self._outbox is not None:
                    await self._outbox.enqueue(event, session=session)
                await session.flush()

    async def read_stream(self, stream_id: str) -> list[WorldEvent]:
        async with self._session_factory() as session:
            stmt: Select = (
                select(WorldEventORM)
                .where(WorldEventORM.stream_id == uuid.UUID(stream_id))
                .order_by(WorldEventORM.stream_version.asc())
            )
            rows = (await session.execute(stmt)).scalars().all()
            return [self._to_event(row) for row in rows]

    async def read_since_global_position(self, after_position: int) -> list[WorldEvent]:
        async with self._session_factory() as session:
            stmt: Select = (
                select(WorldEventORM)
                .where(WorldEventORM.global_position > after_position)
                .order_by(WorldEventORM.global_position.asc())
            )
            rows = (await session.execute(stmt)).scalars().all()
            return [self._to_event(row) for row in rows]

    async def _current_stream_version_for_update(
        self, session: AsyncSession, stream_id: uuid.UUID
    ) -> int:
        stmt = (
            select(WorldEventORM.stream_version)
            .where(WorldEventORM.stream_id == stream_id)
            .order_by(WorldEventORM.stream_version.desc())
            .limit(1)
            .with_for_update()
        )
        current = await session.scalar(stmt)
        return int(current or 0)

    def _matches(self, existing: WorldEventORM, event: WorldEvent) -> bool:
        return (
            existing.stream_id == event.meta.stream_id
            and existing.kind == event.kind
            and existing.actor_id == event.meta.actor_id
            and existing.sect_id == event.meta.sect_id
            and existing.payload == event.payload
        )

    def _to_event(self, row: WorldEventORM) -> WorldEvent:
        kind = EventKind(row.kind)
        event_cls = _EVENT_CLASS[kind]
        meta = EventMetadata(
            event_id=row.event_id,
            stream_id=row.stream_id,
            actor_id=row.actor_id,
            sect_id=row.sect_id,
            occurred_at=row.occurred_at,
            correlation_id=uuid.UUID(row.metadata_json["correlation_id"])
            if row.metadata_json.get("correlation_id")
            else None,
            causation_id=uuid.UUID(row.metadata_json["causation_id"])
            if row.metadata_json.get("causation_id")
            else None,
            version=int(row.metadata_json.get("version") or 1),
        )
        return event_cls(meta=meta, payload=row.payload)
