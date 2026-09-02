"""Deterministic daily simulation pipeline services."""
from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import Select, and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from wuxia.application.chronicle_pipeline import MemorySignal, RelationshipSignal
from wuxia.application.chronicle_service import ChronicleService
from wuxia.core.api_errors import ApiError
from wuxia.domain.agents.memory_hooks import MemoryHook, build_relationship_memory_hooks
from wuxia.domain.events.models import Event, EventParticipant, EventParticipantRole
from wuxia.domain.events.story_chain_rules import build_story_chain_steps
from wuxia.infrastructure.ai.storyteller import ChronicleStyle
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.chronicles import AgentJournalORM, DailyChronicleORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.memories import MemoryORM
from wuxia.infrastructure.database.orm.relationships import RelationshipORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.stories import StoryORM
from wuxia.infrastructure.database.orm.story_event_chains import StoryEventChainORM
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM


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


class DailySimulationWorker:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._chronicle_service = ChronicleService()

    async def claim_next(
        self,
        *,
        lease_owner: str,
        lease_seconds: int = 60,
    ) -> DailySimulationRunORM | None:
        now = datetime.now(tz=UTC)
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
                )
            )
            .order_by(DailySimulationRunORM.created_at.asc())
            .with_for_update(skip_locked=True)
            .limit(1)
        )
        run = (await self._session.execute(stmt)).scalar_one_or_none()
        if run is None:
            return None

        run.status = "running"
        run.attempts += 1
        run.lease_owner = lease_owner
        run.lease_expires_at = now + timedelta(seconds=lease_seconds)
        run.started_at = now
        run.updated_at = now
        await self._session.flush()
        return run

    async def get_run(self, *, run_id: uuid.UUID) -> DailySimulationRunORM | None:
        return await self._session.get(DailySimulationRunORM, run_id)

    async def get_journal_count(self, *, chronicle_id: uuid.UUID) -> int:
        count = await self._session.scalar(
            select(func.count())
            .select_from(AgentJournalORM)
            .where(AgentJournalORM.chronicle_id == chronicle_id)
        )
        return int(count or 0)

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
        await self.commit_deterministic_result(run=run)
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
            await self._session.execute(
                select(EventORM)
                .where(
                    EventORM.sect_id == run.sect_id,
                    EventORM.occurred_at >= start_dt,
                    EventORM.occurred_at < end_dt,
                )
                .options(selectinload(EventORM.participants))
                .order_by(EventORM.occurred_at.asc(), EventORM.id.asc())
            )
        ).scalars().unique().all()

        events: list[Event] = [
            Event(
                id=row.id,
                sect_id=row.sect_id,
                event_type=row.event_type,
                severity=row.severity,
                context=row.context,
                occurred_at=row.occurred_at,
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

        memories_orm = (
            await self._session.execute(
                select(MemoryORM)
                .join(AgentORM, AgentORM.id == MemoryORM.agent_id)
                .where(
                    AgentORM.sect_id == run.sect_id,
                    MemoryORM.created_at < end_dt,
                )
            )
        ).scalars().all()
        memory_signals = [
            MemorySignal(
                agent_id=row.agent_id,
                event_id=row.source_event_id or row.event_id,
                summary=row.summary,
                importance=row.importance,
                emotional_weight=row.emotional_weight,
                memory_type=str(row.memory_type),
            )
            for row in memories_orm
        ]

        relationships_orm = (
            await self._session.execute(
                select(RelationshipORM).where(
                    RelationshipORM.sect_id == run.sect_id,
                    RelationshipORM.updated_at < end_dt,
                )
            )
        ).scalars().all()
        relationship_signals = [
            RelationshipSignal(
                agent_id=row.source_agent_id,
                target_agent_id=row.target_agent_id,
                score=row.score,
                relationship_type=str(row.relationship_type),
                previous_type=str(row.previous_type) if row.previous_type is not None else None,
                last_event_id=row.last_event_id,
            )
            for row in relationships_orm
        ]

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

        pipeline_result = await self._chronicle_service.generate_with_context(
            events=events,
            memories=memory_signals,
            relationships=relationship_signals,
            agent_names=agent_names,
            participant_names_by_event=participant_names_by_event,
            style=style,
            locale=locale,
            allow_llm=True,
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
        rows = (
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
        ).scalars().all()

        processed = 0
        for row in rows:
            row.status = "processing"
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
                processed += 1
            except Exception as exc:  # noqa: BLE001
                row.retry_count += 1
                row.last_error = str(exc)[:500]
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

        now = datetime.now(tz=UTC)
        rows = (
            await self._session.execute(
                select(EventOutboxORM)
                .where(
                    EventOutboxORM.kind == "story.opportunity.relationship",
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
        ).scalars().all()

        processed = 0
        for row in rows:
            try:
                event_id_raw = row.payload.get("event_id")
                event_id = uuid.UUID(str(event_id_raw))
                event = await self._session.get(EventORM, event_id)
                if event is None:
                    row.retry_count += 1
                    row.status = "dead_letter" if row.retry_count >= row.max_retries else "failed"
                    row.last_error = "relationship event not found"
                    if row.status == "failed":
                        row.next_retry_at = now + timedelta(minutes=5)
                    continue

                if sect_id is not None and event.sect_id != sect_id:
                    continue
                if start_dt is not None and event.occurred_at < start_dt:
                    continue
                if end_dt is not None and event.occurred_at >= end_dt:
                    continue

                if event.story_id is None:
                    hooks = self._extract_hooks(row.payload)
                    narrative = self._render_relationship_beat_narrative(
                        interaction_kind=str(row.payload.get("interaction_kind", "unknown")),
                        hooks=hooks,
                    )
                    story = StoryORM(
                        event_id=event.id,
                        sect_id=event.sect_id,
                        narrative=narrative,
                        prompt_tokens=0,
                        completion_tokens=0,
                        model_deployment="relationship-rule-engine",
                        generated_at=datetime.now(tz=UTC),
                    )
                    self._session.add(story)
                    await self._session.flush()
                    event.story_id = story.id

                memory_hooks = build_relationship_memory_hooks(
                    event_id=event.id,
                    interaction_kind=str(row.payload.get("interaction_kind", "unknown")),
                    opportunities=self._extract_opportunities(row.payload),
                    occurred_at=event.occurred_at,
                )
                await self._upsert_memories_from_hooks(memory_hooks)
                await self._upsert_story_chain_steps(
                    event_id=event.id,
                    sect_id=event.sect_id,
                    interaction_kind=str(row.payload.get("interaction_kind", "unknown")),
                    opportunities=self._extract_opportunities(row.payload),
                    occurred_at=event.occurred_at,
                )

                row.status = "published"
                row.published_at = datetime.now(tz=UTC)
                row.last_error = None
                row.next_retry_at = None
                processed += 1
            except Exception as exc:  # noqa: BLE001
                row.retry_count += 1
                row.last_error = str(exc)[:500]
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
            query = query.where(StoryEventChainORM.scheduled_for >= start_dt)
        if end_dt is not None:
            query = query.where(StoryEventChainORM.scheduled_for < end_dt)

        rows = (
            await self._session.execute(
                query.order_by(StoryEventChainORM.scheduled_for.asc())
                .with_for_update(skip_locked=True)
                .limit(limit)
            )
        ).scalars().all()

        processed = 0
        for row in rows:
            try:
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

    def _extract_hooks(self, payload: dict) -> list[str]:
        hooks: list[str] = []
        for item in payload.get("opportunities", []):
            if not isinstance(item, dict):
                continue
            hook = item.get("story_hook")
            if isinstance(hook, str) and hook:
                hooks.append(hook)
        return hooks[:4]

    def _extract_opportunities(self, payload: dict) -> list[dict]:
        opportunities = payload.get("opportunities", [])
        if not isinstance(opportunities, list):
            return []
        return [item for item in opportunities if isinstance(item, dict)]

    async def _upsert_memories_from_hooks(self, hooks: list[MemoryHook]) -> None:
        for hook in hooks:
            memory_id = _memory_row_id(
                source_event_id=hook.source_event_id,
                agent_id=hook.agent_id,
                summary=hook.summary,
            )
            existing = await self._session.get(MemoryORM, memory_id)
            if existing is not None:
                continue
            self._session.add(
                MemoryORM(
                    id=memory_id,
                    agent_id=hook.agent_id,
                    event_id=hook.source_event_id,
                    source_event_id=hook.source_event_id,
                    memory_type=hook.memory_type,
                    summary=hook.summary,
                    importance=hook.importance,
                    emotional_weight=hook.emotional_weight,
                    replay_count=0,
                    timestamp=hook.timestamp,
                    created_at=hook.timestamp,
                    expires_at=None,
                    last_recalled_at=None,
                )
            )

    async def _upsert_story_chain_steps(
        self,
        *,
        event_id: uuid.UUID,
        sect_id: uuid.UUID,
        interaction_kind: str,
        opportunities: list[dict],
        occurred_at: datetime,
    ) -> None:
        steps = build_story_chain_steps(
            root_event_id=event_id,
            sect_id=sect_id,
            interaction_kind=interaction_kind,
            opportunities=opportunities,
            occurred_at=occurred_at,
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
                    scheduled_for=step.scheduled_for,
                    status="pending",
                    produced_event_id=None,
                    payload={
                        **step.payload,
                        "summary": step.summary,
                        "severity": step.severity,
                    },
                    retry_count=0,
                    max_retries=5,
                    created_at=datetime.now(tz=UTC),
                    processed_at=None,
                    last_error=None,
                )
            )

    def _render_relationship_beat_narrative(
        self,
        *,
        interaction_kind: str,
        hooks: list[str],
    ) -> str:
        if not hooks:
            return f"Relationship beat emerged from {interaction_kind}."
        joined = " ".join(f"- {hook}" for hook in hooks)
        return f"Relationship beat from {interaction_kind}: {joined}"


def _day_bounds_utc(simulation_day: date) -> tuple[datetime, datetime]:
    start = datetime.combine(simulation_day, time.min, tzinfo=UTC)
    end = start + timedelta(days=1)
    return start, end


def _deterministic_seed(*, sect_id: uuid.UUID, simulation_date: date, ruleset_version: str) -> int:
    raw = f"{sect_id}:{simulation_date.isoformat()}:{ruleset_version}".encode()
    digest = hashlib.sha256(raw).digest()
    return int.from_bytes(digest[:8], byteorder="big", signed=False)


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
