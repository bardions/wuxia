"""Deterministic daily simulation pipeline services."""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Any

from sqlalchemy import Select, and_, case, false, func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from wuxia.application.backend_services import _apply_sect_to_orm, _sect_from_orm
from wuxia.application.chronicle_pipeline import MemorySignal, RelationshipSignal
from wuxia.application.chronicle_service import ChronicleService
from wuxia.application.daily_simulation_producer import DailySimulationProducer
from wuxia.application.expedition_resolution_service import ExpeditionResolutionService
from wuxia.application.memory_service import MemoryMaterializationService
from wuxia.application.sect_evolution_service import (
    SectEvolutionApplyResult,
    SectEvolutionDiscovery,
    SectEvolutionScoringService,
)
from wuxia.application.story_issue_projection import StoryIssueProjectionService
from wuxia.application.voice_service import resolve_sect_voice
from wuxia.core.api_errors import ApiError
from wuxia.core.config import SimulationSchedulerMode, settings
from wuxia.domain.agents.memory_hooks import MemoryHook, build_relationship_memory_hooks
from wuxia.domain.agents.relationship_interactions import (
    RelationshipInteractionKind,
    get_interaction_rule,
)
from wuxia.domain.events.models import Event, EventParticipant, EventParticipantRole, EventType
from wuxia.domain.events.story_chain_rules import (
    StoryChainStep,
    StoryChainStepKind,
    build_story_chain_steps,
)
from wuxia.domain.sect.models import SectEvolutionStage
from wuxia.domain.story_prioritization import StoryThreadTransition
from wuxia.infrastructure.ai.storyteller import ChronicleStyle
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.chronicles import AgentJournalORM, DailyChronicleORM
from wuxia.infrastructure.database.orm.culture_packs import CulturePackORM, SectCultureORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.memories import MemoryORM
from wuxia.infrastructure.database.orm.relationship_changes import RelationshipChangeORM
from wuxia.infrastructure.database.orm.relationships import RelationshipORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.stories import StoryORM
from wuxia.infrastructure.database.orm.story_event_chains import StoryEventChainORM
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM


def _int_or_zero(value: object) -> int:
    if not isinstance(value, (int, float, str)):
        return 0
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return 0


@dataclass(slots=True)
class EnqueuedRun:
    run_id: uuid.UUID
    sect_id: uuid.UUID
    simulation_date: date
    status: str


class DailySimulationScheduler:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def enqueue(self, *, sect_id: uuid.UUID, simulation_date: date) -> EnqueuedRun:
        run_key = f"{sect_id}:{simulation_date.isoformat()}"
        existing = await self._session.scalar(
            select(DailySimulationRunORM).where(DailySimulationRunORM.run_key == run_key)
        )
        if existing is not None:
            return EnqueuedRun(
                run_id=existing.id,
                sect_id=existing.sect_id,
                simulation_date=existing.simulation_date,
                status=existing.status,
            )

        now = datetime.now(tz=UTC)
        seed = _deterministic_seed(
            sect_id=sect_id,
            simulation_date=simulation_date,
            ruleset_version="v1",
        )
        run = DailySimulationRunORM(
            sect_id=sect_id,
            simulation_date=simulation_date,
            run_key=run_key,
            deterministic_seed=seed,
            status="queued",
            created_at=now,
            updated_at=now,
        )
        self._session.add(run)
        await self._session.flush()
        return EnqueuedRun(
            run_id=run.id,
            sect_id=sect_id,
            simulation_date=simulation_date,
            status=run.status,
        )


class LegacySimulationScheduler(DailySimulationScheduler):
    mode = SimulationSchedulerMode.LEGACY


class JobSimulationScheduler(DailySimulationScheduler):
    mode = SimulationSchedulerMode.JOB

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)
        self._worker = DailySimulationWorker(session)

    async def claim_next(
        self, *, lease_owner: str, lease_seconds: int = 60
    ) -> DailySimulationRunORM | None:
        return await self._worker.claim_next(lease_owner=lease_owner, lease_seconds=lease_seconds)


def build_simulation_scheduler(session: AsyncSession) -> DailySimulationScheduler:
    mode = getattr(settings, "simulation_scheduler_mode", SimulationSchedulerMode.LEGACY)
    if mode == SimulationSchedulerMode.JOB:
        return JobSimulationScheduler(session)
    return LegacySimulationScheduler(session)


class DailySimulationWorker:
    def __init__(self, session: AsyncSession, *, resolve_expeditions: bool = False) -> None:
        self._session = session
        self._resolve_expeditions = resolve_expeditions
        self._chronicle_service = ChronicleService()
        self._memory_service = MemoryMaterializationService(session)
        self._sect_evolution_service = SectEvolutionScoringService()

    @staticmethod
    def _advisory_lock_id(namespace: str, key: str) -> int:
        digest = hashlib.sha256(f"{namespace}:{key}".encode()).digest()
        return int.from_bytes(digest[:8], byteorder="big", signed=False) % ((1 << 63) - 1)

    async def _acquire_advisory_lock(self, *, namespace: str, key: str) -> int:
        lock_id = self._advisory_lock_id(namespace, key)
        await self._session.execute(
            text("SELECT pg_advisory_lock(:lock_id)"),
            {"lock_id": lock_id},
        )
        return lock_id

    async def _release_advisory_lock(self, *, lock_id: int) -> None:
        await self._session.execute(
            text("SELECT pg_advisory_unlock(:lock_id)"),
            {"lock_id": lock_id},
        )

    async def claim_next(
        self,
        *,
        lease_owner: str,
        lease_seconds: int = 60,
    ) -> DailySimulationRunORM | None:
        now = datetime.now(tz=UTC)
        candidate = None
        lock_id = None

        try:
            stmt: Select[tuple[DailySimulationRunORM]] = (
                select(DailySimulationRunORM)
                .where(
                    or_(
                        DailySimulationRunORM.status == "queued",
                        and_(
                            DailySimulationRunORM.status == "failed",
                            DailySimulationRunORM.next_retry_at.is_not(None),
                            DailySimulationRunORM.next_retry_at <= now,
                        ),
                        and_(
                            DailySimulationRunORM.status == "running",
                            DailySimulationRunORM.lease_expires_at.is_not(None),
                            DailySimulationRunORM.lease_expires_at <= now,
                        ),
                    )
                )
                .order_by(DailySimulationRunORM.created_at.asc())
                .with_for_update(skip_locked=True)
                .limit(1)
            )
            candidate = (await self._session.execute(stmt)).scalar_one_or_none()
            if candidate is None:
                return None

            lock_id = await self._acquire_advisory_lock(
                namespace="daily_simulation_runs",
                key=str(candidate.id),
            )

            current = await self._session.get(DailySimulationRunORM, candidate.id)
            if current is None:
                return None

            was_failed = current.status == "failed"
            current.status = "running"
            current.attempts += 1
            current.lease_owner = lease_owner
            current.lease_expires_at = now + timedelta(seconds=lease_seconds)
            current.started_at = now
            current.updated_at = now
            if was_failed:
                current.next_retry_at = None
            await self._session.flush()
            return current
        finally:
            if lock_id is not None:
                await self._release_advisory_lock(lock_id=lock_id)

    async def get_run(self, *, run_id: uuid.UUID) -> DailySimulationRunORM | None:
        return await self._session.get(DailySimulationRunORM, run_id)

    async def get_journal_count(self, *, chronicle_id: uuid.UUID) -> int:
        count = await self._session.scalar(
            select(func.count())
            .select_from(AgentJournalORM)
            .where(AgentJournalORM.chronicle_id == chronicle_id)
        )
        return int(count or 0)

    async def _relationship_signals_as_of(
        self,
        *,
        sect_id: uuid.UUID,
        simulation_date: date,
    ) -> list[RelationshipSignal]:
        signals: dict[tuple[uuid.UUID, uuid.UUID], RelationshipSignal] = {}
        baselines = (
            await self._session.scalars(
                select(RelationshipORM).where(
                    RelationshipORM.sect_id == sect_id,
                    RelationshipORM.last_event_id.is_(None),
                )
            )
        ).all()
        for row in baselines:
            signals[(row.source_agent_id, row.target_agent_id)] = RelationshipSignal(
                agent_id=row.source_agent_id,
                target_agent_id=row.target_agent_id,
                score=row.score,
                relationship_type=str(row.relationship_type),
                previous_type=str(row.previous_type) if row.previous_type is not None else None,
                last_event_id=None,
            )
        changes = (
            await self._session.scalars(
                select(RelationshipChangeORM)
                .where(
                    RelationshipChangeORM.sect_id == sect_id,
                    RelationshipChangeORM.simulation_date.is_not(None),
                    RelationshipChangeORM.simulation_date <= simulation_date,
                )
                .order_by(
                    RelationshipChangeORM.simulation_date,
                    RelationshipChangeORM.id,
                )
            )
        ).all()
        for change in changes:
            key = (change.source_agent_id, change.target_agent_id)
            previous = signals.get(key)
            signals[key] = RelationshipSignal(
                agent_id=change.source_agent_id,
                target_agent_id=change.target_agent_id,
                score=change.score_after,
                relationship_type=change.new_type,
                previous_type=(
                    change.old_type
                    if change.old_type != change.new_type
                    else previous.previous_type
                    if previous is not None
                    else None
                ),
                last_event_id=change.relationship_event_id,
            )
        return [signals[key] for key in sorted(signals)]

    async def commit_deterministic_result(self, *, run: DailySimulationRunORM) -> None:
        if run.status != "running":
            raise ApiError(
                code="SIM_INVALID_STATE",
                message="Run must be running before commit.",
                status=409,
            )

        now = datetime.now(tz=UTC)
        run.status = "chronicle_pending"
        run.committed_at = now
        run.updated_at = now

        outbox_key = f"chronicle:{run.sect_id}:{run.simulation_date.isoformat()}"
        existing_outbox = await self._session.scalar(
            select(EventOutboxORM).where(EventOutboxORM.idempotency_key == outbox_key)
        )
        if existing_outbox is None:
            self._session.add(
                EventOutboxORM(
                    event_id=uuid.uuid4(),
                    kind="chronicle.generate",
                    idempotency_key=outbox_key,
                    payload={
                        "run_id": str(run.id),
                        "sect_id": str(run.sect_id),
                        "simulation_date": run.simulation_date.isoformat(),
                    },
                    metadata_json={"outbox_key": outbox_key},
                    status="pending",
                    created_at=now,
                )
            )
        await self._session.flush()

    async def commit_and_finalize(
        self,
        *,
        run: DailySimulationRunORM,
        style: ChronicleStyle = ChronicleStyle.CLASSICAL,
        locale: str = "en-US",
    ) -> DailyChronicleORM:
        """
        One-call completion path used by workers:
        1) commit deterministic state
        2) commit transaction boundary
        3) generate chronicle + journals
        """
        if run.status in {"chronicle_pending", "completed"}:
            chronicle = await self.complete_run_outputs(run_id=run.id, style=style, locale=locale)
            await self._session.commit()
            return chronicle
        if run.status != "running":
            raise ApiError(
                code="SIM_INVALID_STATE",
                message="Run must be running before commit.",
                status=409,
            )
        async with self._session.begin_nested():
            await DailySimulationProducer(self._session).produce(
                sect_id=run.sect_id,
                simulation_date=run.simulation_date,
                deterministic_seed=run.deterministic_seed,
            )
            if self._resolve_expeditions:
                await ExpeditionResolutionService(self._session).resolve_pending(
                    limit=20,
                    sect_id=run.sect_id,
                    simulation_date=run.simulation_date,
                )
            await self.commit_deterministic_result(run=run)
            await StoryIssueProjectionService(self._session).mark_dormant(
                sect_id=run.sect_id,
                as_of_simulation_date=run.simulation_date,
            )
        await self._session.commit()
        chronicle = await self.complete_run_outputs(run_id=run.id, style=style, locale=locale)
        await self._session.commit()
        return chronicle

    async def mark_failed(
        self,
        *,
        run: DailySimulationRunORM,
        error_code: str,
        error_message: str,
    ) -> None:
        now = datetime.now(tz=UTC)
        run.status = "dead_letter" if run.attempts >= run.max_attempts else "failed"
        run.error_code = error_code
        run.error_message = error_message[:500]
        if run.status == "failed":
            # Exponential backoff in minutes: 1,2,4,8...
            delay_minutes = min(2 ** max(run.attempts - 1, 0), 60)
            run.next_retry_at = now + timedelta(minutes=delay_minutes)
        run.updated_at = now
        await self._session.flush()

    async def complete_run_outputs(
        self,
        *,
        run_id: uuid.UUID,
        style: ChronicleStyle = ChronicleStyle.CLASSICAL,
        locale: str = "en-US",
    ) -> DailyChronicleORM:
        """Generate and persist daily chronicle + journals after deterministic commit."""
        run = await self._session.get(DailySimulationRunORM, run_id)
        if run is None:
            raise ApiError(
                code="SIM_RUN_NOT_FOUND",
                message="Simulation run not found.",
                status=404,
            )

        if run.status not in {"chronicle_pending", "completed"}:
            raise ApiError(
                code="SIM_INVALID_STATE",
                message="Simulation run is not ready for chronicle completion.",
                status=409,
            )

        existing = await self._session.scalar(
            select(DailyChronicleORM).where(DailyChronicleORM.run_id == run.id)
        )
        if existing is not None:
            if run.status != "completed":
                now = datetime.now(tz=UTC)
                run.status = "completed"
                run.completed_at = now
                run.updated_at = now
                await self._session.flush()
            return existing

        start_dt, end_dt = _day_bounds_utc(run.simulation_date)
        await self.process_pending_relationship_story_opportunities(
            limit=200,
            sect_id=run.sect_id,
            start_dt=start_dt,
            end_dt=end_dt,
        )
        await self.process_due_story_chain_events(
            limit=500,
            sect_id=run.sect_id,
            start_dt=start_dt,
            end_dt=end_dt,
        )

        events_orm = (
            (
                await self._session.execute(
                    select(EventORM)
                    .where(
                        EventORM.sect_id == run.sect_id,
                        EventORM.simulation_date == run.simulation_date,
                    )
                    .options(selectinload(EventORM.participants))
                    .order_by(
                        EventORM.stream_version.asc().nulls_last(),
                        EventORM.id.asc(),
                    )
                )
            )
            .scalars()
            .unique()
            .all()
        )

        events: list[Event] = [
            Event(
                id=row.id,
                sect_id=row.sect_id,
                event_type=row.event_type,
                severity=row.severity,
                context=row.context,
                occurred_at=row.occurred_at,
                simulation_date=row.simulation_date,
                stream_version=row.stream_version,
                participants=[
                    EventParticipant(
                        event_id=participant.event_id,
                        agent_id=participant.agent_id,
                        role=EventParticipantRole(participant.role),
                    )
                    for participant in row.participants
                ],
                story_id=row.story_id,
            )
            for row in events_orm
        ]

        event_ids_for_memory = [event.id for event in events]
        memory_source_event_id = func.coalesce(MemoryORM.source_event_id, MemoryORM.event_id)
        event_linked_memory = (
            memory_source_event_id.in_(event_ids_for_memory) if event_ids_for_memory else false()
        )
        memories_orm = list(
            (
                await self._session.scalars(
                    select(MemoryORM)
                    .join(AgentORM, AgentORM.id == MemoryORM.agent_id)
                    .join(
                        EventORM,
                        and_(
                            EventORM.id == memory_source_event_id,
                            EventORM.sect_id == run.sect_id,
                            EventORM.simulation_date <= run.simulation_date,
                        ),
                    )
                    .where(
                        AgentORM.sect_id == run.sect_id,
                    )
                    .order_by(
                        case((event_linked_memory, 0), else_=1),
                        MemoryORM.importance.desc(),
                        func.abs(MemoryORM.emotional_weight).desc(),
                        MemoryORM.timestamp.desc(),
                        MemoryORM.id.asc(),
                    )
                    .limit(500)
                )
            ).all()
        )
        memory_signals = [
            MemorySignal(
                agent_id=row.agent_id,
                event_id=row.source_event_id or row.event_id,
                summary=row.summary,
                importance=row.importance,
                emotional_weight=row.emotional_weight,
                memory_type=str(row.memory_type),
                memory_id=row.id,
                created_at=row.created_at,
            )
            for row in memories_orm
        ]

        relationship_signals = await self._relationship_signals_as_of(
            sect_id=run.sect_id,
            simulation_date=run.simulation_date,
        )

        agents = (
            await self._session.execute(
                select(AgentORM.id, AgentORM.name).where(AgentORM.sect_id == run.sect_id)
            )
        ).all()
        agent_names: dict[uuid.UUID, str] = {agent_id: name for agent_id, name in agents}
        participant_names_by_event: dict[str, list[str]] = {
            str(event.id): [
                agent_names.get(part.agent_id, str(part.agent_id)[:8])
                for part in event.participants
            ]
            for event in events
        }
        sect_culture = await self._session.scalar(
            select(SectCultureORM).where(SectCultureORM.sect_id == run.sect_id)
        )
        sect_row = await self._session.get(SectORM, run.sect_id)
        sect_model = _sect_from_orm(sect_row) if sect_row is not None else None
        if sect_model is not None and sect_row is not None:
            memory_sources_by_event: dict[uuid.UUID, list[tuple[uuid.UUID, str, float]]] = {}
            for memory in memory_signals:
                if memory.event_id is None:
                    continue
                memory_sources_by_event.setdefault(memory.event_id, []).append(
                    (memory.agent_id, memory.memory_type, memory.importance)
                )
            evidence_changed = False
            for event_row in events_orm:
                context = event_row.context if isinstance(event_row.context, dict) else {}
                has_explicit_tags = isinstance(context.get("evidence_types"), (list, tuple))
                if event_row.event_type is not EventType.DEATH and not has_explicit_tags:
                    continue
                participant_ids = [
                    (participant.agent_id, EventParticipantRole(participant.role).value)
                    for participant in event_row.participants
                ]
                evidence_changed |= self._sect_evolution_service.record_event_evidence(
                    sect_model,
                    event_id=event_row.id,
                    event_type=event_row.event_type.value,
                    context=context,
                    participant_ids=participant_ids,
                    memory_sources=memory_sources_by_event.get(event_row.id, ()),
                    occurred_at=event_row.occurred_at,
                    simulation_date=event_row.simulation_date,
                )
            if evidence_changed:
                _apply_sect_to_orm(sect_model, sect_row)
        selected_culture_slug = None
        selected_locale = locale
        if sect_culture is not None:
            culture_pack = await self._session.get(CulturePackORM, sect_culture.culture_pack_id)
            if culture_pack is not None:
                selected_culture_slug = culture_pack.slug
            selected_locale = sect_culture.locale_code or locale

        voice = (
            await resolve_sect_voice(self._session, run.sect_id)
            if settings.voice_cards_enabled
            else None
        )
        pipeline_result = await self._chronicle_service.generate_with_context(
            events=events,
            memories=memory_signals,
            relationships=relationship_signals,
            agent_names=agent_names,
            participant_names_by_event=participant_names_by_event,
            style=style,
            locale=selected_locale,
            allow_llm=True,
            culture_slug=selected_culture_slug,
            sect_specialization=sect_model.specialization if sect_model is not None else None,
            sect_evolution=sect_model.identity_summary if sect_model is not None else None,
            voice=voice,
        )

        now = datetime.now(tz=UTC)
        chronicle = DailyChronicleORM(
            run_id=run.id,
            sect_id=run.sect_id,
            simulation_date=run.simulation_date,
            narrative=pipeline_result.daily_chronicle,
            style=pipeline_result.style.value,
            locale=pipeline_result.locale,
            used_fallback=pipeline_result.used_fallback,
            word_count=len(pipeline_result.daily_chronicle.split()),
            prompt_tokens=pipeline_result.prompt_tokens,
            completion_tokens=pipeline_result.completion_tokens,
            model_deployment=pipeline_result.model_deployment,
            generation_mode=pipeline_result.generation_mode,
            generated_at=now,
        )
        self._session.add(chronicle)
        await self._session.flush()

        for entry in pipeline_result.journal_entries:
            self._session.add(
                AgentJournalORM(
                    chronicle_id=chronicle.id,
                    run_id=run.id,
                    sect_id=run.sect_id,
                    agent_id=entry.agent_id,
                    linked_event_id=entry.linked_event_id,
                    entry_text=entry.text,
                    word_count=len(entry.text.split()),
                    created_at=now,
                )
            )

        run.status = "completed"
        run.completed_at = now
        run.updated_at = now
        await self._session.flush()
        return chronicle

    async def process_pending_chronicle_completions(self, *, limit: int = 10) -> int:
        """Process post-commit chronicle jobs from outbox and finalize runs idempotently."""
        if limit <= 0:
            return 0

        now = datetime.now(tz=UTC)
        lease_seconds = max(1, int(getattr(settings, "worker_lease_seconds", 60)))
        lease_expires_at = now + timedelta(seconds=lease_seconds)
        rows = (
            (
                await self._session.execute(
                    select(EventOutboxORM)
                    .where(
                        EventOutboxORM.kind == "chronicle.generate",
                        or_(
                            EventOutboxORM.status == "pending",
                            and_(
                                EventOutboxORM.status == "failed",
                                EventOutboxORM.next_retry_at.is_not(None),
                                EventOutboxORM.next_retry_at <= now,
                            ),
                        ),
                    )
                    .order_by(EventOutboxORM.created_at.asc())
                    .with_for_update(skip_locked=True)
                    .limit(limit)
                )
            )
            .scalars()
            .all()
        )

        processed = 0
        for row in rows:
            row.status = "processing"
            row.leased_by = "chronicle-worker"
            row.processing_started_at = now
            row.lease_expires_at = lease_expires_at
        await self._session.flush()

        for row in rows:
            try:
                run_id_raw = row.payload.get("run_id")
                run_id = uuid.UUID(str(run_id_raw))
                await self.complete_run_outputs(run_id=run_id)
                row.status = "published"
                row.published_at = datetime.now(tz=UTC)
                row.last_error = None
                row.next_retry_at = None
                row.leased_by = None
                row.processing_started_at = None
                row.lease_expires_at = None
                processed += 1
            except Exception as exc:  # noqa: BLE001
                row.retry_count += 1
                row.last_error = str(exc)[:500]
                row.leased_by = None
                row.processing_started_at = None
                row.lease_expires_at = None
                if row.retry_count >= row.max_retries:
                    row.status = "dead_letter"
                    row.dead_lettered_at = datetime.now(tz=UTC)
                else:
                    row.status = "failed"
                    backoff_minutes = min(2 ** max(row.retry_count - 1, 0), 60)
                    row.next_retry_at = datetime.now(tz=UTC) + timedelta(minutes=backoff_minutes)

        await self._session.flush()
        relationship_processed = await self.process_pending_relationship_story_opportunities(
            limit=max(10, limit * 4),
        )
        processed += relationship_processed
        return processed

    async def process_pending_relationship_story_opportunities(
        self,
        *,
        limit: int = 100,
        sect_id: uuid.UUID | None = None,
        start_dt: datetime | None = None,
        end_dt: datetime | None = None,
    ) -> int:
        if limit <= 0:
            return 0
        start_dt = _naive_utc(start_dt) if start_dt is not None else None
        end_dt = _naive_utc(end_dt) if end_dt is not None else None

        now = datetime.now(tz=UTC)
        lease_seconds = max(1, int(getattr(settings, "worker_lease_seconds", 60)))
        lease_expires_at = now + timedelta(seconds=lease_seconds)
        scope = []
        if sect_id is not None:
            scope.append(EventORM.sect_id == sect_id)
        if start_dt is not None:
            scope.append(EventORM.occurred_at >= start_dt)
        if end_dt is not None:
            scope.append(EventORM.occurred_at < end_dt)
        rows = (
            (
                await self._session.execute(
                    select(EventOutboxORM)
                    .outerjoin(EventORM, EventORM.id == EventOutboxORM.event_id)
                    .where(
                        EventOutboxORM.kind == "story.opportunity.relationship",
                        *scope,
                        or_(
                            EventOutboxORM.status == "pending",
                            and_(
                                EventOutboxORM.status == "processing",
                                EventOutboxORM.lease_expires_at <= now,
                            ),
                            and_(
                                EventOutboxORM.status == "failed",
                                EventOutboxORM.next_retry_at.is_not(None),
                                EventOutboxORM.next_retry_at <= now,
                            ),
                        ),
                    )
                    .order_by(EventOutboxORM.created_at.asc())
                    .with_for_update(skip_locked=True, of=EventOutboxORM)
                    .limit(limit)
                )
            )
            .scalars()
            .all()
        )

        processed = 0
        for row in rows:
            row.status = "processing"
            row.leased_by = "relationship-worker"
            row.processing_started_at = now
            row.lease_expires_at = lease_expires_at
        await self._session.flush()

        for row in rows:
            try:
                event_id_raw = row.payload.get("event_id")
                event_id = uuid.UUID(str(event_id_raw))
                event = await self._session.get(EventORM, event_id)
                if event is None:
                    row.retry_count += 1
                    row.status = "dead_letter" if row.retry_count >= row.max_retries else "failed"
                    row.last_error = "relationship event not found"
                    row.leased_by = None
                    row.processing_started_at = None
                    row.lease_expires_at = None
                    if row.status == "failed":
                        row.next_retry_at = now + timedelta(minutes=5)
                    continue

                if sect_id is not None and event.sect_id != sect_id:
                    continue
                event_time = _naive_utc(event.occurred_at)
                if start_dt is not None and event_time < start_dt:
                    continue
                if end_dt is not None and event_time >= end_dt:
                    continue

                opportunities = self._extract_opportunities(row.payload)
                pair_names = await self._pair_names(opportunities)
                if event.story_id is None:
                    hooks = self._extract_hooks(row.payload)
                    narrative = self._render_relationship_beat_narrative(
                        interaction_kind=str(row.payload.get("interaction_kind", "unknown")),
                        hooks=hooks,
                        pair_names=pair_names,
                    )
                    story = StoryORM(
                        event_id=event.id,
                        sect_id=event.sect_id,
                        narrative=narrative,
                        prompt_tokens=0,
                        completion_tokens=0,
                        model_deployment="relationship-rule-engine",
                        generated_at=_naive_utc(datetime.now(tz=UTC)),
                    )
                    self._session.add(story)
                    await self._session.flush()
                    event.story_id = story.id

                memory_hooks = build_relationship_memory_hooks(
                    event_id=event.id,
                    interaction_kind=str(row.payload.get("interaction_kind", "unknown")),
                    opportunities=opportunities,
                    occurred_at=event.occurred_at,
                    agent_names=pair_names or {},
                )
                await self._upsert_memories_from_hooks(memory_hooks)
                story_chain_steps = await self._upsert_story_chain_steps(
                    event_id=event.id,
                    sect_id=event.sect_id,
                    interaction_kind=str(row.payload.get("interaction_kind", "unknown")),
                    opportunities=opportunities,
                    occurred_at=event.occurred_at,
                    event_severity=event.severity,
                )
                evolution_result = await self._apply_sect_evolution_from_signals(
                    sect_id=event.sect_id,
                    event=event,
                    memory_hooks=memory_hooks,
                    story_chain_steps=story_chain_steps,
                    occurred_at=event.occurred_at,
                )
                await self._materialize_sect_evolution_discoveries(
                    sect_id=event.sect_id,
                    source_event_id=event.id,
                    discoveries=evolution_result.discoveries,
                    occurred_at=event.occurred_at,
                    simulation_date=event.simulation_date,
                )

                row.status = "published"
                row.published_at = datetime.now(tz=UTC)
                row.last_error = None
                row.next_retry_at = None
                row.leased_by = None
                row.processing_started_at = None
                row.lease_expires_at = None
                processed += 1
            except Exception as exc:  # noqa: BLE001
                row.retry_count += 1
                row.last_error = str(exc)[:500]
                row.leased_by = None
                row.processing_started_at = None
                row.lease_expires_at = None
                if row.retry_count >= row.max_retries:
                    row.status = "dead_letter"
                    row.dead_lettered_at = datetime.now(tz=UTC)
                else:
                    row.status = "failed"
                    row.next_retry_at = datetime.now(tz=UTC) + timedelta(minutes=5)

        await self._session.flush()
        return processed

    async def process_due_story_chain_events(
        self,
        *,
        limit: int = 500,
        sect_id: uuid.UUID | None = None,
        start_dt: datetime | None = None,
        end_dt: datetime | None = None,
    ) -> int:
        if limit <= 0:
            return 0

        query = select(StoryEventChainORM).where(StoryEventChainORM.status == "pending")
        if sect_id is not None:
            query = query.where(StoryEventChainORM.sect_id == sect_id)
        if start_dt is not None:
            query = query.where(StoryEventChainORM.scheduled_for >= _naive_utc(start_dt))
        if end_dt is not None:
            query = query.where(StoryEventChainORM.scheduled_for < _naive_utc(end_dt))

        rows = (
            (
                await self._session.execute(
                    query.order_by(StoryEventChainORM.scheduled_for.asc())
                    .with_for_update(skip_locked=True)
                    .limit(limit)
                )
            )
            .scalars()
            .all()
        )

        processed = 0
        for row in rows:
            try:
                simulation_date = await self._session.scalar(
                    select(func.max(DailySimulationRunORM.simulation_date)).where(
                        DailySimulationRunORM.sect_id == row.sect_id,
                        DailySimulationRunORM.committed_at.is_not(None),
                    )
                )
                if simulation_date is None:
                    simulation_date = await self._session.scalar(
                        select(EventORM.simulation_date).where(
                            EventORM.id == row.root_event_id,
                            EventORM.sect_id == row.sect_id,
                        )
                    )
                if simulation_date is None:
                    raise ValueError("story-chain event requires canonical simulation_date")
                event = EventORM(
                    sect_id=row.sect_id,
                    event_type=row.event_type,
                    severity=float(row.payload.get("severity", 0.5)),
                    context={
                        "system": "story_chain_engine",
                        "chain_id": str(row.chain_id),
                        "root_event_id": str(row.root_event_id),
                        "step_kind": row.step_kind,
                        "summary": str(row.payload.get("summary", "")),
                        "interaction_kind": row.payload.get("interaction_kind"),
                        "days_after": row.payload.get("days_after"),
                    },
                    occurred_at=row.scheduled_for,
                    simulation_date=simulation_date,
                )
                self._session.add(event)
                await self._session.flush()

                self._session.add(
                    EventParticipantORM(
                        event_id=event.id,
                        agent_id=row.initiator_agent_id,
                        role=EventParticipantRole.INITIATOR,
                    )
                )
                self._session.add(
                    EventParticipantORM(
                        event_id=event.id,
                        agent_id=row.target_agent_id,
                        role=EventParticipantRole.TARGET,
                    )
                )

                transition = (
                    StoryThreadTransition.ADVANCE
                    if row.step_kind == StoryChainStepKind.RESENTMENT.value
                    else StoryThreadTransition.ESCALATE
                )
                await StoryIssueProjectionService(self._session).apply_chain_event(
                    root_event_id=row.root_event_id,
                    event_id=event.id,
                    sect_id=row.sect_id,
                    occurred_at=event.occurred_at,
                    transition=transition,
                    participant_ids=(row.initiator_agent_id, row.target_agent_id),
                    event_severity=event.severity,
                    relationship_impact=abs(_int_or_zero(row.payload.get("delta"))),
                )

                row.produced_event_id = event.id
                row.status = "published"
                row.processed_at = datetime.now(tz=UTC)
                row.last_error = None
                processed += 1
            except Exception as exc:  # noqa: BLE001
                row.retry_count += 1
                row.last_error = str(exc)[:500]
                row.status = "dead_letter" if row.retry_count >= row.max_retries else "failed"
                row.processed_at = datetime.now(tz=UTC)

        await self._session.flush()
        return processed

    def _extract_hooks(self, payload: dict[str, Any]) -> list[str]:
        hooks: list[str] = []
        for item in payload.get("opportunities", []):
            if not isinstance(item, dict):
                continue
            hook = item.get("story_hook")
            if isinstance(hook, str) and hook:
                hooks.append(hook)
        return hooks[:4]

    def _extract_opportunities(self, payload: dict[str, Any]) -> list[dict[str, Any]]:
        opportunities = payload.get("opportunities", [])
        if not isinstance(opportunities, list):
            return []
        return [item for item in opportunities if isinstance(item, dict)]

    async def _upsert_memories_from_hooks(self, hooks: list[MemoryHook]) -> None:
        await self._memory_service.upsert_hooks(hooks)

    async def _upsert_story_chain_steps(
        self,
        *,
        event_id: uuid.UUID,
        sect_id: uuid.UUID,
        interaction_kind: str,
        opportunities: list[dict[str, Any]],
        occurred_at: datetime,
        event_severity: float,
    ) -> list[StoryChainStep]:
        steps = build_story_chain_steps(
            root_event_id=event_id,
            sect_id=sect_id,
            interaction_kind=interaction_kind,
            opportunities=opportunities,
            occurred_at=occurred_at,
        )
        await StoryIssueProjectionService(self._session).open_relationship_tensions(
            sect_id=sect_id,
            root_event_id=event_id,
            occurred_at=occurred_at,
            event_severity=event_severity,
            steps=steps,
        )

        for step in steps:
            step_id = _story_chain_step_id(
                root_event_id=step.root_event_id,
                initiator_agent_id=step.initiator_agent_id,
                target_agent_id=step.target_agent_id,
                step_kind=step.step_kind.value,
            )
            existing = await self._session.get(StoryEventChainORM, step_id)
            if existing is not None:
                continue

            scheduled_for = _naive_utc(step.scheduled_for)
            created_at = _naive_utc(datetime.now(tz=UTC))

            self._session.add(
                StoryEventChainORM(
                    id=step_id,
                    chain_id=step.chain_id,
                    root_event_id=step.root_event_id,
                    sect_id=step.sect_id,
                    initiator_agent_id=step.initiator_agent_id,
                    target_agent_id=step.target_agent_id,
                    step_kind=step.step_kind.value,
                    event_type=step.event_type,
                    scheduled_for=scheduled_for,
                    status="pending",
                    produced_event_id=None,
                    payload={
                        **step.payload,
                        "summary": step.summary,
                        "severity": step.severity,
                    },
                    retry_count=0,
                    max_retries=5,
                    created_at=created_at,
                    processed_at=None,
                    last_error=None,
                )
            )

        return steps

    async def _apply_sect_evolution_from_signals(
        self,
        *,
        sect_id: uuid.UUID,
        event: EventORM,
        memory_hooks: list[MemoryHook],
        story_chain_steps: list[StoryChainStep],
        occurred_at: datetime,
    ) -> SectEvolutionApplyResult:
        sect_row = await self._session.get(SectORM, sect_id, with_for_update=True)
        if sect_row is None:
            return SectEvolutionApplyResult(updated_states={}, discoveries=())

        goal_rows = await self._load_sect_goal_rows(sect_id)
        raw_event_type = getattr(event, "event_type", None)
        agent_rows = await self._load_sect_agent_rows(sect_id) if raw_event_type is not None else []
        participant_rows = (
            await self._session.execute(
                select(EventParticipantORM.agent_id, EventParticipantORM.role)
                .where(EventParticipantORM.event_id == event.id)
                .order_by(EventParticipantORM.agent_id.asc())
            )
        ).all()
        participant_ids = [
            (agent_id, role.value if isinstance(role, EventParticipantRole) else str(role))
            for agent_id, role in participant_rows
        ]
        sect = _sect_from_orm(sect_row)
        result = self._sect_evolution_service.apply_signals(
            sect,
            memory_hooks=memory_hooks,
            story_chain_steps=story_chain_steps,
            goal_rows=goal_rows,
            agent_rows=agent_rows,
            event_type=getattr(raw_event_type, "value", None),
            event_context=getattr(event, "context", None),
            event_severity=float(getattr(event, "severity", 0.0) or 0.0),
            source_event_id=event.id,
            participant_ids=participant_ids,
            now=occurred_at,
            simulation_date=event.simulation_date,
        )
        _apply_sect_to_orm(sect, sect_row)
        return result

    async def _load_sect_goal_rows(self, sect_id: uuid.UUID) -> list[dict[str, object]]:
        rows = (
            (
                await self._session.execute(
                    select(AgentORM.goals)
                    .where(AgentORM.sect_id == sect_id)
                    .order_by(AgentORM.created_at.asc(), AgentORM.id.asc())
                )
            )
            .scalars()
            .all()
        )
        goal_rows: list[dict[str, object]] = []
        for row in rows:
            if not isinstance(row, list):
                continue
            for goal in row:
                if isinstance(goal, dict):
                    goal_rows.append(goal)
        return goal_rows

    async def _load_sect_agent_rows(self, sect_id: uuid.UUID) -> list[dict[str, object]]:
        rows = (
            (
                await self._session.execute(
                    select(AgentORM.traits)
                    .where(AgentORM.sect_id == sect_id)
                    .order_by(AgentORM.created_at.asc(), AgentORM.id.asc())
                )
            )
            .scalars()
            .all()
        )
        return [{"traits": traits} for traits in rows if isinstance(traits, list)]

    async def _materialize_sect_evolution_discoveries(
        self,
        *,
        sect_id: uuid.UUID,
        source_event_id: uuid.UUID,
        discoveries: tuple[SectEvolutionDiscovery, ...],
        occurred_at: datetime,
        simulation_date: date | None = None,
    ) -> None:
        if not discoveries:
            return
        simulation_date = simulation_date or await self._session.scalar(
            select(EventORM.simulation_date).where(
                EventORM.id == source_event_id,
                EventORM.sect_id == sect_id,
            )
        )
        if simulation_date is None:
            raise ValueError("sect evolution discovery requires a dated canonical source event")
        queued_event_ids: set[uuid.UUID] = set()
        for discovery in discoveries:
            event_id = _sect_evolution_discovery_event_id(
                sect_id=sect_id,
                source_event_id=source_event_id,
                discovery=discovery,
            )
            if event_id in queued_event_ids:
                continue
            queued_event_ids.add(event_id)
            existing = await self._session.get(EventORM, event_id)
            if existing is not None:
                continue

            event = EventORM(
                id=event_id,
                sect_id=sect_id,
                event_type=EventType.DISCOVERY,
                severity=0.72 if discovery.stage == SectEvolutionStage.DISCOVERED else 0.88,
                context={
                    "system": "sect_evolution",
                    "source_event_id": str(source_event_id),
                    "discovery_type": discovery.discovery_type,
                    "stage": discovery.stage.value,
                    "prior_stage": discovery.prior_stage.value
                    if discovery.prior_stage is not None
                    else None,
                    "is_drift": discovery.discovery_type.endswith("_drift"),
                    "mastery": discovery.mastery.value if discovery.mastery is not None else None,
                    "mastery_tier": discovery.mastery_tier.value,
                    "prior_mastery_tier": (
                        discovery.prior_mastery_tier.value
                        if discovery.prior_mastery_tier is not None
                        else None
                    ),
                    "composite_identity": discovery.composite_identity,
                    "dominant_masteries": [
                        mastery.value for mastery in discovery.dominant_masteries
                    ],
                    "identity_key": discovery.identity_key,
                    "identity_kind": discovery.identity_kind,
                    "identity_name": discovery.identity_name,
                    "tradition_score": discovery.tradition_score,
                    "support_masteries": [mastery.value for mastery in discovery.support_masteries],
                    "hall_key": discovery.hall_key,
                    "hall_name": discovery.hall_name,
                    "milestone_event": discovery.milestone_event,
                    "school_key": discovery.school_key,
                    "school_name": discovery.school_name,
                    "tradition_key": discovery.tradition_key,
                    "tradition_name": discovery.tradition_name,
                    "summary": self._sect_evolution_discovery_summary(discovery),
                },
                occurred_at=occurred_at,
                simulation_date=simulation_date,
                story_id=None,
            )
            self._session.add(event)

    def _sect_evolution_discovery_summary(self, discovery: SectEvolutionDiscovery) -> str:
        if discovery.discovery_type == "tradition" and discovery.tradition_name is not None:
            return f"{discovery.tradition_name} crystallized from sustained school history."
        if discovery.discovery_type == "school" and discovery.school_name is not None:
            hall_name = discovery.hall_name or discovery.hall_key or "hall"
            return f"{discovery.school_name} emerged from sustained {hall_name} history."
        if discovery.discovery_type == "hall" and discovery.hall_name is not None:
            milestone = discovery.milestone_event or "recorded achievement"
            return f"{discovery.hall_name} discovered through {milestone}."
        if discovery.discovery_type == "mastery_path_drift" and discovery.mastery is not None:
            if discovery.prior_mastery_tier is None:
                raise ValueError("A mastery path drift requires a prior mastery tier.")
            return (
                f"Sect {discovery.mastery.value} mastery recedes from "
                f"{discovery.prior_mastery_tier.value.replace('_', ' ')} "
                f"toward {discovery.mastery_tier.value.replace('_', ' ')}."
            )
        if discovery.discovery_type == "mastery_path" and discovery.mastery is not None:
            return (
                f"Sect {discovery.mastery.value} mastery deepens into "
                f"{discovery.mastery_tier.value.replace('_', ' ')}."
            )
        if discovery.discovery_type == "identity_drift" and discovery.identity_name is not None:
            return f"Sect identity drifts away from {discovery.identity_name}."
        if discovery.discovery_type == "identity" and discovery.identity_name is not None:
            return f"Sect identity recognized as {discovery.identity_name}."
        if (
            discovery.discovery_type == "composite_drift"
            and discovery.composite_identity is not None
        ):
            return f"Sect identity drifts away from {discovery.composite_identity}."
        if discovery.discovery_type == "mastery_drift" and discovery.mastery is not None:
            return f"Sect mastery in {discovery.mastery.value} recedes from public recognition."
        if discovery.discovery_type == "composite" and discovery.composite_identity is not None:
            return f"Sect identity recognized as {discovery.composite_identity}."
        if discovery.mastery is not None:
            return f"Sect mastery recognized in {discovery.mastery.value}."
        return "Sect evolution discovery recorded."

    async def _pair_names(
        self, opportunities: list[dict[str, Any]]
    ) -> dict[uuid.UUID, str] | None:
        for item in opportunities:
            try:
                ids = (
                    uuid.UUID(str(item["source_agent_id"])),
                    uuid.UUID(str(item["target_agent_id"])),
                )
            except (KeyError, ValueError):
                continue
            people = [await self._session.get(AgentORM, agent_id) for agent_id in ids]
            if all(person is not None for person in people):
                return {
                    ids[index]: person.name
                    for index, person in enumerate(people)
                    if person is not None
                }
        return None

    def _render_relationship_beat_narrative(
        self,
        *,
        interaction_kind: str,
        hooks: list[str],
        pair_names: dict[uuid.UUID, str] | None = None,
    ) -> str:
        try:
            frame = get_interaction_rule(
                RelationshipInteractionKind(interaction_kind)
            ).narrative_frame
        except ValueError:
            frame = interaction_kind.replace("_", " ")
        names = list(pair_names.values()) if pair_names else []
        opening = (
            f"{names[0]} and {names[1]}: {frame}."
            if len(names) == 2
            else f"{frame[:1].upper()}{frame[1:]}."
        )
        unique = [
            hook
            for i, hook in enumerate(hooks)
            if hook not in hooks[:i] and hook.rstrip(".").casefold() != frame.casefold()
        ]
        return " ".join([opening, *unique])


def _day_bounds_utc(simulation_day: date) -> tuple[datetime, datetime]:
    start = datetime.combine(simulation_day, time.min, tzinfo=UTC)
    end = start + timedelta(days=1)
    return start, end


def _naive_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value
    return value.astimezone(UTC).replace(tzinfo=None)


def _deterministic_seed(*, sect_id: uuid.UUID, simulation_date: date, ruleset_version: str) -> int:
    raw = f"{sect_id}:{simulation_date.isoformat()}:{ruleset_version}".encode()
    digest = hashlib.sha256(raw).digest()
    return int.from_bytes(digest[:8], byteorder="big", signed=False) % ((1 << 63) - 1)


def _memory_row_id(*, source_event_id: uuid.UUID, agent_id: uuid.UUID, summary: str) -> uuid.UUID:
    key = f"{source_event_id}:{agent_id}:{summary}".encode()
    digest = hashlib.sha256(key).hexdigest()
    return uuid.uuid5(uuid.NAMESPACE_URL, digest)


def _story_chain_step_id(
    *,
    root_event_id: uuid.UUID,
    initiator_agent_id: uuid.UUID,
    target_agent_id: uuid.UUID,
    step_kind: str,
) -> uuid.UUID:
    key = f"{root_event_id}:{initiator_agent_id}:{target_agent_id}:{step_kind}".encode()
    digest = hashlib.sha256(key).hexdigest()
    return uuid.uuid5(uuid.NAMESPACE_URL, digest)


def _sect_evolution_discovery_event_id(
    *,
    sect_id: uuid.UUID,
    source_event_id: uuid.UUID,
    discovery: SectEvolutionDiscovery,
) -> uuid.UUID:
    key = ":".join(
        [
            str(sect_id),
            str(source_event_id),
            discovery.discovery_type,
            discovery.stage.value,
            discovery.mastery.value if discovery.mastery is not None else "",
            discovery.composite_identity or "",
            discovery.identity_key or "",
            discovery.identity_name or "",
            ",".join(mastery.value for mastery in discovery.dominant_masteries),
        ]
    ).encode()
    digest = hashlib.sha256(key).hexdigest()
    return uuid.uuid5(uuid.NAMESPACE_URL, digest)
