"""Repository ports for FastAPI application services."""
import uuid
from collections.abc import Sequence
from datetime import datetime
from typing import Protocol

from wuxia.infrastructure.database.orm.activities import ActivityORM
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.qi_allocations import QiAllocationORM
from wuxia.infrastructure.database.orm.sect_action_idempotency import SectActionIdempotencyORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.stories import StoryORM


class PlayerRepository(Protocol):
    async def get(self, *, player_id: uuid.UUID | None, username: str | None) -> PlayerORM | None: ...


class AgentRepository(Protocol):
    async def list(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID | None,
        limit: int,
        offset: int,
    ) -> Sequence[AgentORM]: ...


class EventRepository(Protocol):
    async def list(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID | None,
        limit: int,
        offset: int,
    ) -> Sequence[EventORM]: ...


class ChronicleRepository(Protocol):
    async def list(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID | None,
        limit: int,
        offset: int,
    ) -> Sequence[StoryORM]: ...


class ActivityRepository(Protocol):
    async def create_steps(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID,
        magnitude: float,
        raw_qi: float,
        recorded_at: datetime,
    ) -> ActivityORM: ...


class SectRepository(Protocol):
    async def get(self, sect_id: uuid.UUID, *, for_update: bool = False) -> SectORM | None: ...
    async def flush(self) -> None: ...


class QiAllocationRepository(Protocol):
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
    ) -> QiAllocationORM: ...


class SectActionIdempotencyRepository(Protocol):
    async def get(
        self,
        *,
        player_id: uuid.UUID,
        idempotency_key: str,
    ) -> SectActionIdempotencyORM | None: ...

    async def create(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID,
        idempotency_key: str,
        request_hash: str,
        response_payload: dict,
    ) -> SectActionIdempotencyORM: ...