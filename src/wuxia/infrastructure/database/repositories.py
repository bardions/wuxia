"""SQLAlchemy repository implementations for FastAPI use cases."""
import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from wuxia.domain.activity.models import ActivityType
from wuxia.infrastructure.database.orm.activities import ActivityORM
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.qi_allocations import QiAllocationORM
from wuxia.infrastructure.database.orm.sect_action_idempotency import SectActionIdempotencyORM
from wuxia.infrastructure.database.orm.sects import SectORM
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
            .order_by(EventORM.occurred_at.desc(), EventORM.id.desc())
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
            .options(selectinload(StoryORM.event))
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
        response_payload: dict,
    ) -> SectActionIdempotencyORM:
        record = SectActionIdempotencyORM(
            player_id=player_id,
            sect_id=sect_id,
            idempotency_key=idempotency_key,
            request_hash=request_hash,
            response_payload=response_payload,
        )
        self._session.add(record)
        await self._session.flush()
        return record