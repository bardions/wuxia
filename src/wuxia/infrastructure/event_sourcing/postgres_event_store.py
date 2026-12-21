"""PostgreSQL-backed event store implementation."""

import uuid
from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import replace
from datetime import date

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
    PhysicalChallengeResolvedEvent,
    PromotionEvent,
    RecordReviewAbandonedEvent,
    RecordReviewBlockedEvent,
    RecordReviewCompletedEvent,
    RecordReviewRequestedEvent,
    SectCollapseEvent,
    SectCollapseSiteOriginEvent,
    SiteCreatedEvent,
    SiteEvolutionEvent,
    SiteHazardRecordedEvent,
    StoryThreadResolvedEvent,
    StoryThreadSupersededEvent,
    SurvivalRetreatResolvedEvent,
    TrainingEvent,
    TreatyFulfilledEvent,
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
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.world_events import WorldEventORM
from wuxia.infrastructure.event_sourcing.outbox import EventOutbox

_EVENT_CLASS = {
    EventKind.SITE_HAZARD_RECORDED: SiteHazardRecordedEvent,
    EventKind.SURVIVAL_RETREAT_RESOLVED: SurvivalRetreatResolvedEvent,
    EventKind.PHYSICAL_CHALLENGE_RESOLVED: PhysicalChallengeResolvedEvent,
    EventKind.STORY_THREAD_RESOLVED: StoryThreadResolvedEvent,
    EventKind.STORY_THREAD_SUPERSEDED: StoryThreadSupersededEvent,
    EventKind.TREATY_FULFILLED: TreatyFulfilledEvent,
    EventKind.DAILY_AGENT_ACTION: DailyAgentActionEvent,
    EventKind.RECORD_REVIEW_REQUESTED: RecordReviewRequestedEvent,
    EventKind.RECORD_REVIEW_COMPLETED: RecordReviewCompletedEvent,
    EventKind.RECORD_REVIEW_BLOCKED: RecordReviewBlockedEvent,
    EventKind.RECORD_REVIEW_ABANDONED: RecordReviewAbandonedEvent,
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
        events: Sequence[WorldEvent],
        *,
        expected_version: int | None = None,
        outbox_idempotency_keys: dict[uuid.UUID, str] | None = None,
    ) -> None:
        """Append without committing; the caller owns the effects/outbox transaction."""
        stream_groups: dict[uuid.UUID, list[WorldEvent]] = defaultdict(list)
        for event in events:
            stream_groups[event.meta.stream_id].append(event)
        if expected_version is not None and len(stream_groups) != 1:
            raise ValueError("expected_version is only supported for a single stream append.")
        staged_dates = {
            event.meta.event_id: event.meta.simulation_date
            for event in events
            if event.meta.simulation_date is not None
        }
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
                        await self._sync_narrative_projection(
                            session,
                            event_id=event.meta.event_id,
                            sect_id=existing.sect_id,
                            stream_id=existing.stream_id,
                            stream_version=existing.stream_version,
                            simulation_date=existing.simulation_date,
                        )
                        continue
                    raise IdempotencyConflictError(
                        f"Event id {event.meta.event_id} already exists with different content."
                    )
                if event.meta.simulation_date is None:
                    simulation_date = await self._resolve_simulation_date(
                        session,
                        event,
                        staged_dates=staged_dates,
                    )
                    event = replace(
                        event,
                        meta=replace(event.meta, simulation_date=simulation_date),
                    )
                    staged_dates[event.meta.event_id] = simulation_date
                else:
                    await self._validate_causal_chronology(
                        session,
                        event,
                        staged_dates=staged_dates,
                    )
                current_version += 1
                event = replace(
                    event,
                    meta=replace(event.meta, stream_version=current_version),
                )
                await self._sync_narrative_projection(
                    session,
                    event_id=event.meta.event_id,
                    sect_id=event.meta.sect_id,
                    stream_id=stream_id,
                    stream_version=current_version,
                    simulation_date=event.meta.simulation_date,
                )
                session.add(
                    WorldEventORM(
                        event_id=event.meta.event_id,
                        stream_id=stream_id,
                        stream_version=current_version,
                        kind=event.kind,
                        actor_id=event.meta.actor_id,
                        sect_id=event.meta.sect_id,
                        occurred_at=event.meta.occurred_at,
                        simulation_date=event.meta.simulation_date,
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
                    await self._outbox.enqueue(
                        event,
                        session=session,
                        idempotency_key=(outbox_idempotency_keys or {}).get(event.meta.event_id),
                    )
                await session.flush()

    async def _sync_narrative_projection(
        self,
        session: AsyncSession,
        *,
        event_id: uuid.UUID,
        sect_id: uuid.UUID,
        stream_id: uuid.UUID,
        stream_version: int,
        simulation_date: date | None,
    ) -> None:
        projection = await session.get(EventORM, event_id)
        if projection is None:
            return
        if projection.sect_id != sect_id:
            raise ValueError("event projection ownership differs from its canonical envelope")
        if projection.simulation_date not in (None, simulation_date):
            raise ValueError("event projection simulation_date differs from its canonical envelope")
        if projection.stream_id not in (None, stream_id):
            raise ValueError("event projection stream differs from its canonical envelope")
        if projection.stream_version not in (None, stream_version):
            raise ValueError("event projection stream_version differs from its canonical envelope")
        projection.simulation_date = simulation_date
        projection.stream_id = stream_id
        projection.stream_version = stream_version

    async def read_stream(self, stream_id: str) -> list[WorldEvent]:
        async with self._session_factory() as session:
            stmt: Select[tuple[WorldEventORM]] = (
                select(WorldEventORM)
                .where(WorldEventORM.stream_id == uuid.UUID(stream_id))
                .order_by(WorldEventORM.stream_version.asc())
            )
            rows = (await session.execute(stmt)).scalars().all()
            return [self._to_event(row) for row in rows]

    async def read_since_global_position(self, after_position: int) -> list[WorldEvent]:
        async with self._session_factory() as session:
            stmt: Select[tuple[WorldEventORM]] = (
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
        matches = (
            existing.stream_id == event.meta.stream_id
            and existing.kind == event.kind
            and existing.actor_id == event.meta.actor_id
            and existing.sect_id == event.meta.sect_id
            and existing.payload == event.payload
        )
        return (
            matches
            and (
                event.meta.simulation_date is None
                or existing.simulation_date == event.meta.simulation_date
            )
            and (
                event.meta.stream_version is None
                or existing.stream_version == event.meta.stream_version
            )
        )

    async def _resolve_simulation_date(
        self,
        session: AsyncSession,
        event: WorldEvent,
        *,
        staged_dates: dict[uuid.UUID, date],
    ) -> date:
        parent_ids = self._parent_event_ids(event)
        if parent_ids:
            dates = []
            for parent_id in parent_ids:
                staged_date = staged_dates.get(parent_id)
                if staged_date is not None:
                    dates.append(staged_date)
                    continue
                parent_world = await session.scalar(
                    select(WorldEventORM).where(
                        WorldEventORM.event_id == parent_id,
                        WorldEventORM.sect_id == event.meta.sect_id,
                    )
                )
                parent_date: date | None
                if parent_world is not None and parent_world.simulation_date is not None:
                    parent_date = parent_world.simulation_date
                else:
                    parent_narrative = await session.get(EventORM, parent_id)
                    if parent_world is None and (
                        parent_narrative is None or parent_narrative.sect_id != event.meta.sect_id
                    ):
                        raise ValueError(
                            "causal source event is missing or belongs to another sect"
                        )
                    if parent_world is not None and parent_world.sect_id != event.meta.sect_id:
                        raise ValueError("causal source event belongs to another sect")
                    parent_date = (
                        parent_narrative.simulation_date if parent_narrative is not None else None
                    )
                if parent_date is None:
                    raise ValueError("causal source event has no canonical simulation_date")
                dates.append(parent_date)
            return max(dates)

        active_date = await session.scalar(
            select(DailySimulationRunORM.simulation_date)
            .where(
                DailySimulationRunORM.sect_id == event.meta.sect_id,
                DailySimulationRunORM.status == "running",
                DailySimulationRunORM.committed_at.is_(None),
            )
            .order_by(DailySimulationRunORM.simulation_date.desc())
            .limit(1)
        )
        if active_date is not None:
            return active_date
        latest_date = await session.scalar(
            select(DailySimulationRunORM.simulation_date)
            .where(
                DailySimulationRunORM.sect_id == event.meta.sect_id,
                DailySimulationRunORM.committed_at.is_not(None),
            )
            .order_by(DailySimulationRunORM.simulation_date.desc())
            .limit(1)
        )
        if latest_date is None:
            raise ValueError("canonical event append requires simulation_date or a causal source")
        return latest_date

    async def _validate_causal_chronology(
        self,
        session: AsyncSession,
        event: WorldEvent,
        *,
        staged_dates: dict[uuid.UUID, date],
    ) -> None:
        for parent_id in self._parent_event_ids(event):
            parent_date = staged_dates.get(parent_id)
            if parent_date is None:
                parent_world = await session.scalar(
                    select(WorldEventORM).where(
                        WorldEventORM.event_id == parent_id,
                        WorldEventORM.sect_id == event.meta.sect_id,
                    )
                )
                parent_date = parent_world.simulation_date if parent_world is not None else None
                if parent_date is None:
                    parent_narrative = await session.get(EventORM, parent_id)
                    if (
                        parent_narrative is not None
                        and parent_narrative.sect_id == event.meta.sect_id
                    ):
                        parent_date = parent_narrative.simulation_date
            if parent_date is None:
                raise ValueError("causal source event has no canonical simulation_date")
            if event.meta.simulation_date is not None and event.meta.simulation_date < parent_date:
                raise ValueError("event simulation_date cannot precede its causal source")

    @staticmethod
    def _parent_event_ids(event: WorldEvent) -> tuple[uuid.UUID, ...]:
        parent_ids: set[uuid.UUID] = set()
        if event.meta.causation_id is not None:
            parent_ids.add(event.meta.causation_id)
        for key in (
            "source_event_id",
            "root_event_id",
            "deferred_response_event_id",
            "request_event_id",
        ):
            value = event.payload.get(key)
            if value is None:
                continue
            try:
                parent_ids.add(uuid.UUID(str(value)))
            except (TypeError, ValueError):
                continue
        raw_sources = event.payload.get("source_event_ids")
        if isinstance(raw_sources, (list, tuple)):
            for value in raw_sources:
                try:
                    parent_ids.add(uuid.UUID(str(value)))
                except (TypeError, ValueError):
                    continue
        return tuple(sorted(parent_ids, key=str))

    def _to_event(self, row: WorldEventORM) -> WorldEvent:
        kind = EventKind(row.kind)
        event_cls = _EVENT_CLASS[kind]
        meta = EventMetadata(
            event_id=row.event_id,
            stream_id=row.stream_id,
            actor_id=row.actor_id,
            sect_id=row.sect_id,
            occurred_at=row.occurred_at,
            simulation_date=row.simulation_date,
            stream_version=row.stream_version,
            correlation_id=uuid.UUID(row.metadata_json["correlation_id"])
            if row.metadata_json.get("correlation_id")
            else None,
            causation_id=uuid.UUID(row.metadata_json["causation_id"])
            if row.metadata_json.get("causation_id")
            else None,
            version=int(row.metadata_json.get("version") or 1),
        )
        return event_cls(meta=meta, payload=row.payload)
