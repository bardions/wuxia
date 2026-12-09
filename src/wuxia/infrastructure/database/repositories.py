"""SQLAlchemy repository implementations for FastAPI use cases."""

import uuid
from collections.abc import Callable, Sequence
from datetime import UTC, date, datetime

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from wuxia.core.exceptions import DomainError
from wuxia.domain.activity.models import ActivityType
from wuxia.domain.agents.research_focus import parse_research_focus
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.infrastructure.database.orm.activities import ActivityORM
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.qi_allocations import QiAllocationORM
from wuxia.infrastructure.database.orm.sect_action_idempotency import SectActionIdempotencyORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.stories import StoryORM


class SQLAlchemyPlayerRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, *, player_id: uuid.UUID | None, username: str | None) -> PlayerORM | None:
        stmt: Select[tuple[PlayerORM]] = select(PlayerORM).options(selectinload(PlayerORM.sects))
        if player_id is not None:
            stmt = stmt.where(PlayerORM.id == player_id)
        if username is not None:
            stmt = stmt.where(PlayerORM.username == username)
        return (await self._session.execute(stmt)).scalar_one_or_none()


class SQLAlchemyAgentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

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
