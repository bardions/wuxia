"""SQLAlchemy repository implementations for FastAPI use cases."""

import uuid
from collections.abc import Callable, Sequence
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy.sql.elements import ColumnElement

from wuxia.core.exceptions import DomainError
from wuxia.domain.activity.models import ActivityType
from wuxia.domain.agents.research_focus import parse_research_focus
from wuxia.domain.agents.research_timing import ResearchTimingEffect
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.infrastructure.database.orm.activities import ActivityORM
from wuxia.infrastructure.database.orm.agent_development import AgentAttributeStateORM
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.qi_allocations import QiAllocationORM
from wuxia.infrastructure.database.orm.sect_action_idempotency import SectActionIdempotencyORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.stories import StoryORM


def _founding_response_predicates() -> tuple[ColumnElement[bool], ...]:
    return (
        EventORM.context["system"].as_string() == "founding_era",
        EventORM.context["resolution_mode"].as_string() == "immediate",
    )


class SQLAlchemyPlayerRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, *, player_id: uuid.UUID | None, username: str | None) -> PlayerORM | None:
        founding_count = (
            select(func.count(EventORM.id))
            .where(
                EventORM.sect_id == SectORM.id,
                *_founding_response_predicates(),
            )
            .correlate(SectORM)
            .scalar_subquery()
        )
        stmt: Select[tuple[PlayerORM]] = (
            select(PlayerORM)
            .options(
                selectinload(PlayerORM.sects).with_expression(
                    SectORM.founding_responses_completed, founding_count
                )
            )
            .execution_options(populate_existing=True)
        )
        if player_id is not None:
            stmt = stmt.where(PlayerORM.id == player_id)
        if username is not None:
            stmt = stmt.where(PlayerORM.username == username)
        return (await self._session.execute(stmt)).scalar_one_or_none()


class SQLAlchemyAgentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def research_wisdom_snapshot(
        self, *, agent_id: uuid.UUID, sect_id: uuid.UUID
    ) -> tuple[AgentORM | None, int | None]:
        actor = await self._session.scalar(
            select(AgentORM)
            .where(AgentORM.id == agent_id, AgentORM.sect_id == sect_id)
            .with_for_update()
        )
        if actor is None:
            return None, None
        # The actor lock serializes creation of an absent state with the growth writer.
        state = await self._session.scalar(
            select(AgentAttributeStateORM)
            .where(
                AgentAttributeStateORM.agent_id == agent_id,
                AgentAttributeStateORM.attribute_key == "wisdom",
            )
            .with_for_update()
        )
        return actor, state.current_value if state is not None else None

    async def get_in_sect(self, *, agent_id: uuid.UUID, sect_id: uuid.UUID) -> AgentORM | None:
        stmt = select(AgentORM).where(AgentORM.id == agent_id, AgentORM.sect_id == sect_id)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def get_first_elder_in_sect(self, *, sect_id: uuid.UUID) -> AgentORM | None:
        stmt = (
            select(AgentORM)
            .where(AgentORM.sect_id == sect_id)
            .order_by(AgentORM.created_at.asc(), AgentORM.id.asc())
            .limit(50)
        )
        rows = (await self._session.execute(stmt)).scalars().all()

        def marked(row: AgentORM, test: Callable[[dict[str, object]], bool]) -> bool:
            return any(isinstance(trait, dict) and test(trait) for trait in row.traits or [])

        # Founders share a creation time, so row order says nothing about who the elder is.
        by_role = next(
            (r for r in rows if marked(r, lambda t: t.get("role") == "founding_elder")), None
        )
        return by_role or next(
            (r for r in rows if marked(r, lambda t: t.get("founding_order") == 1)), None
        )

    async def list(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID | None,
        limit: int,
        offset: int,
    ) -> Sequence[AgentORM]:
        stmt: Select[tuple[AgentORM]] = (
            select(AgentORM)
            .join(SectORM, SectORM.id == AgentORM.sect_id)
            .where(SectORM.player_id == player_id)
            .order_by(AgentORM.created_at.asc(), AgentORM.id.asc())
        )
        if sect_id is not None:
            stmt = stmt.where(AgentORM.sect_id == sect_id)
        stmt = stmt.offset(offset).limit(limit)
        return (await self._session.execute(stmt)).scalars().all()


class SQLAlchemyEventRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def founding_simulation_date(self, *, sect_id: uuid.UUID) -> date | None:
        latest_date = await self._session.scalar(
            select(DailySimulationRunORM.simulation_date)
            .where(
                DailySimulationRunORM.sect_id == sect_id,
                DailySimulationRunORM.committed_at.is_not(None),
            )
            .order_by(DailySimulationRunORM.simulation_date.desc())
            .limit(1)
        )
        if latest_date is not None:
            return latest_date
        roots = (
            await self._session.scalars(
                select(EventORM)
                .where(
                    EventORM.sect_id == sect_id,
                    EventORM.event_type == EventType.RITUAL,
                    EventORM.context["system"].as_string() == "founding_era",
                    EventORM.context["resolution_mode"].as_string() == "founding_scene",
                    EventORM.context["chapter"].as_string().is_(None),
                )
                .limit(2)
            )
        ).all()
        if len(roots) > 1:
            raise DomainError("Founding response has ambiguous opening-event provenance.")
        return roots[0].simulation_date if roots else None

    async def create_training_event(
        self,
        *,
        sect_id: uuid.UUID,
        agent_id: uuid.UUID,
        context: dict[str, object],
        severity: float,
        occurred_at: datetime,
        simulation_date: date,
    ) -> EventORM:
        occurred_at_utc = (
            occurred_at.astimezone(UTC).replace(tzinfo=None)
            if occurred_at.tzinfo is not None
            else occurred_at
        )
        event = EventORM(
            sect_id=sect_id,
            event_type=EventType.TRAINING,
            severity=severity,
            context=context,
            occurred_at=occurred_at_utc,
            simulation_date=simulation_date,
        )
        self._session.add(event)
        await self._session.flush()
        self._session.add(
            EventParticipantORM(
                event_id=event.id, agent_id=agent_id, role=EventParticipantRole.TARGET
            )
        )
        await self._session.flush()
        return event

    async def create_founding_scene(
        self,
        *,
        sect_id: uuid.UUID,
        participants: list[tuple[uuid.UUID, EventParticipantRole]],
        context: dict[str, object],
        severity: float,
        occurred_at: datetime,
        simulation_date: date,
    ) -> EventORM:
        occurred_at_utc = (
            occurred_at.astimezone(UTC).replace(tzinfo=None)
            if occurred_at.tzinfo is not None
            else occurred_at
        )
        event = EventORM(
            sect_id=sect_id,
            event_type=EventType.RITUAL,
            severity=severity,
            context=context,
            occurred_at=occurred_at_utc,
            simulation_date=simulation_date,
        )
        self._session.add(event)
        await self._session.flush()
        for agent_id, role in participants:
            self._session.add(EventParticipantORM(event_id=event.id, agent_id=agent_id, role=role))
        await self._session.flush()
        return event

    async def completed_founding_response_count(
        self, *, player_id: uuid.UUID, sect_id: uuid.UUID
    ) -> int:
        count = await self._session.scalar(
            select(func.count(EventORM.id))
            .join(SectORM, SectORM.id == EventORM.sect_id)
            .where(
                SectORM.player_id == player_id,
                EventORM.sect_id == sect_id,
                *_founding_response_predicates(),
            )
        )
        return int(count or 0)

    async def list(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID | None,
        limit: int,
        offset: int,
    ) -> Sequence[EventORM]:
        stmt: Select[tuple[EventORM]] = (
            select(EventORM)
            .join(SectORM, SectORM.id == EventORM.sect_id)
            .where(SectORM.player_id == player_id)
            .options(selectinload(EventORM.participants))
            .order_by(
                EventORM.simulation_date.desc().nulls_last(),
                EventORM.stream_version.desc().nulls_last(),
                EventORM.id.desc(),
            )
        )
        if sect_id is not None:
            stmt = stmt.where(EventORM.sect_id == sect_id)
        stmt = stmt.offset(offset).limit(limit)
        return (await self._session.execute(stmt)).scalars().unique().all()


class SQLAlchemyChronicleRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID | None,
        limit: int,
        offset: int,
    ) -> Sequence[StoryORM]:
        stmt: Select[tuple[StoryORM]] = (
            select(StoryORM)
            .join(SectORM, SectORM.id == StoryORM.sect_id)
            .where(SectORM.player_id == player_id)
            .order_by(StoryORM.generated_at.desc(), StoryORM.id.desc())
        )
        if sect_id is not None:
            stmt = stmt.where(StoryORM.sect_id == sect_id)
        stmt = stmt.offset(offset).limit(limit)
        return (await self._session.execute(stmt)).scalars().unique().all()


class SQLAlchemyActivityRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create_steps(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID,
        magnitude: float,
        raw_qi: float,
        recorded_at: datetime,
    ) -> ActivityORM:
        activity = ActivityORM(
            player_id=player_id,
            sect_id=sect_id,
            activity_type=ActivityType.STEPS,
            magnitude=magnitude,
            raw_qi=raw_qi,
            recorded_at=recorded_at,
        )
        self._session.add(activity)
        await self._session.flush()
        return activity


class SQLAlchemySectRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, sect_id: uuid.UUID, *, for_update: bool = False) -> SectORM | None:
        stmt: Select[tuple[SectORM]] = select(SectORM).where(SectORM.id == sect_id)
        if for_update:
            stmt = stmt.with_for_update()
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def flush(self) -> None:
        await self._session.flush()


class SQLAlchemyQiAllocationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        *,
        sect_id: uuid.UUID,
        qi_before: float,
        qi_after: float,
        reserve_qi: float,
        operations_qi: float,
        development_qi: float,
        agent_pool_qi: float,
        emergency_qi: float,
        note: str | None,
        allocated_at: datetime,
    ) -> QiAllocationORM:
        allocation = QiAllocationORM(
            sect_id=sect_id,
            qi_before=qi_before,
            qi_after=qi_after,
            reserve_qi=reserve_qi,
            operations_qi=operations_qi,
            development_qi=development_qi,
            agent_pool_qi=agent_pool_qi,
            emergency_qi=emergency_qi,
            note=note,
            allocated_at=allocated_at,
        )
        self._session.add(allocation)
        await self._session.flush()
        return allocation


class SQLAlchemySectActionIdempotencyRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def lock_player_scope(self, *, player_id: uuid.UUID) -> None:
        await self._session.execute(
            select(PlayerORM.id).where(PlayerORM.id == player_id).with_for_update()
        )

    async def list_active(
        self, *, player_id: uuid.UUID, sect_id: uuid.UUID
    ) -> Sequence[SectActionIdempotencyORM]:
        stmt = (
            select(SectActionIdempotencyORM)
            .where(
                SectActionIdempotencyORM.player_id == player_id,
                SectActionIdempotencyORM.sect_id == sect_id,
                SectActionIdempotencyORM.completed_at.is_(None),
            )
            .order_by(SectActionIdempotencyORM.expected_return_at.asc())
        )
        return (await self._session.execute(stmt)).scalars().all()

    async def complete_due(self, *, now: datetime, limit: int) -> int:
        due_rows = (
            (
                await self._session.execute(
                    select(SectActionIdempotencyORM)
                    .where(
                        SectActionIdempotencyORM.status == "committed",
                        SectActionIdempotencyORM.expected_return_at <= now,
                    )
                    .order_by(
                        SectActionIdempotencyORM.expected_return_at.asc(),
                        SectActionIdempotencyORM.id.asc(),
                    )
                    .with_for_update(skip_locked=True)
                    .limit(limit)
                )
            )
            .scalars()
            .all()
        )
        if not due_rows:
            return 0
        for player_id in sorted({row.player_id for row in due_rows}, key=str):
            await self.lock_player_scope(player_id=player_id)
        owned_sects = {}
        for sect_id in sorted({row.sect_id for row in due_rows}, key=str):
            owned_sects[sect_id] = await self._session.scalar(
                select(SectORM).where(SectORM.id == sect_id).with_for_update()
            )
        event_type_by_action = {
            "train_disciple": EventType.TRAINING,
            "expedition": EventType.DISCOVERY,
            "split_expedition": EventType.DISCOVERY,
            "grouped_expedition": EventType.DISCOVERY,
            "research": EventType.DISCOVERY,
            "prestige_contest": EventType.COMPETITION,
        }
        for row in due_rows:
            payload = dict(row.response_payload or {})
            sect = owned_sects[row.sect_id]
            if sect is None or sect.player_id != row.player_id:
                raise ValueError("Scheduled action no longer belongs to its player.")
            event_id = row.resolution_event_id or payload.get("event_id")
            if not event_id:
                event_id = uuid.uuid4()
                row.resolution_event_id = event_id
            event_uuid = uuid.UUID(str(event_id))
            action = str(payload.get("action", "train_disciple"))
            raw_research_focus = payload.get("research_focus")
            research_focus = parse_research_focus(raw_research_focus)
            if research_focus is not None and action != "research":
                raise ValueError("A persisted research focus belongs only to research actions.")
            context = {
                "system": "sect_action_lifecycle",
                "action": action,
                "resolution_mode": "scheduled",
                "target_agent_id": payload.get("target_agent_id"),
                "consequence": payload.get("consequence")
                or "The sect's work has reached its next turning point.",
            }
            acting_agent_id = payload.get("acting_agent_id")
            audit = None
            if "research_timing_effect" in payload:
                audit = ResearchTimingEffect.model_validate(payload["research_timing_effect"])
                if action != "research" or audit.researcher_id != (
                    uuid.UUID(str(acting_agent_id)) if acting_agent_id else None
                ):
                    raise ValueError("Scheduled research timing and actor do not match.")
                submitted_at = datetime.fromisoformat(str(payload["occurred_at"]))
                if row.expected_return_at - submitted_at != timedelta(
                    seconds=audit.effective_duration_seconds
                ):
                    raise ValueError("Scheduled research timing does not match its deadline.")
                context["research_timing_effect"] = audit.model_dump(mode="json")
            if action == "research" and acting_agent_id:
                actor = await self._session.scalar(
                    select(AgentORM)
                    .where(
                        AgentORM.id == uuid.UUID(str(acting_agent_id)),
                        AgentORM.sect_id == row.sect_id,
                    )
                    .with_for_update()
                )
                if actor is None:
                    raise ValueError("Scheduled research actor no longer belongs to its sect.")
            if action == "research" and acting_agent_id:
                context["evidence_types"] = ["knowledge"]
                context["evidence_qualifier"] = "research"
            if research_focus is not None:
                context["research_focus"] = research_focus.value
            event = EventORM(
                id=event_uuid,
                sect_id=row.sect_id,
                event_type=event_type_by_action.get(action, EventType.TRAINING),
                severity=0.35,
                context=context,
                occurred_at=row.expected_return_at,
            )
            self._session.add(event)
            await self._session.flush()
            target_agent_id = payload.get("target_agent_id")
            if target_agent_id:
                self._session.add(
                    EventParticipantORM(
                        event_id=event_uuid,
                        agent_id=uuid.UUID(str(target_agent_id)),
                        role=EventParticipantRole.TARGET,
                    )
                )
            if action == "research" and acting_agent_id:
                self._session.add(
                    EventParticipantORM(
                        event_id=event_uuid,
                        agent_id=uuid.UUID(str(acting_agent_id)),
                        role=EventParticipantRole.INITIATOR,
                    )
                )
            payload["event_id"] = str(event_uuid)
            payload["completed_at"] = now.isoformat()
            payload["status"] = "resolved"
            row.response_payload = payload
            row.status = "resolved"
            row.completed_at = now
        await self._session.flush()
        return len(due_rows)

    async def get(
        self,
        *,
        player_id: uuid.UUID,
        idempotency_key: str,
    ) -> SectActionIdempotencyORM | None:
        stmt: Select[tuple[SectActionIdempotencyORM]] = select(SectActionIdempotencyORM).where(
            SectActionIdempotencyORM.player_id == player_id,
            SectActionIdempotencyORM.idempotency_key == idempotency_key,
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def create(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID,
        idempotency_key: str,
        request_hash: str,
        response_payload: dict[str, object],
        status: str = "committed",
        timing_era: str = "developing_sect",
        expected_return_at: datetime | None = None,
        completed_at: datetime | None = None,
        resolution_event_id: uuid.UUID | None = None,
    ) -> SectActionIdempotencyORM:
        record = SectActionIdempotencyORM(
            player_id=player_id,
            sect_id=sect_id,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
            response_payload=response_payload,
            status=status,
            timing_era=timing_era,
            expected_return_at=expected_return_at or datetime.now(tz=UTC),
            completed_at=completed_at,
            resolution_event_id=resolution_event_id,
        )
        self._session.add(record)
        await self._session.flush()
        return record
