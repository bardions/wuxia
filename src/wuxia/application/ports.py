"""Repository ports for FastAPI application services."""

import uuid
from collections.abc import Sequence
from datetime import date, datetime
from typing import Protocol

from wuxia.domain.events.models import EventParticipantRole
from wuxia.infrastructure.database.orm.activities import ActivityORM
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.qi_allocations import QiAllocationORM
from wuxia.infrastructure.database.orm.sect_action_idempotency import SectActionIdempotencyORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.stories import StoryORM


class PlayerRepository(Protocol):
    async def get(
        self, *, player_id: uuid.UUID | None, username: str | None
    ) -> PlayerORM | None: ...


class AgentRepository(Protocol):
    async def research_wisdom_snapshot(
        self, *, agent_id: uuid.UUID, sect_id: uuid.UUID
    ) -> tuple[AgentORM | None, int | None]: ...

    async def get_in_sect(self, *, agent_id: uuid.UUID, sect_id: uuid.UUID) -> AgentORM | None: ...
    async def get_first_elder_in_sect(self, *, sect_id: uuid.UUID) -> AgentORM | None: ...

    async def list(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID | None,
        limit: int,
        offset: int,
    ) -> Sequence[AgentORM]: ...


class EventRepository(Protocol):
    async def founding_simulation_date(self, *, sect_id: uuid.UUID) -> date | None: ...

    async def completed_founding_response_count(
        self, *, player_id: uuid.UUID, sect_id: uuid.UUID
    ) -> int: ...

    async def create_training_event(
        self,
        *,
        sect_id: uuid.UUID,
        agent_id: uuid.UUID,
        context: dict[str, object],
        severity: float,
        occurred_at: datetime,
        simulation_date: date,
    ) -> EventORM: ...

    async def create_founding_scene(
        self,
        *,
        sect_id: uuid.UUID,
        participants: list[tuple[uuid.UUID, EventParticipantRole]],
        context: dict[str, object],
        severity: float,
        occurred_at: datetime,
        simulation_date: date,
    ) -> EventORM: ...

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
    async def lock_player_scope(self, *, player_id: uuid.UUID) -> None: ...

    async def list_active(
        self, *, player_id: uuid.UUID, sect_id: uuid.UUID
    ) -> Sequence[SectActionIdempotencyORM]: ...

    async def complete_due(self, *, now: datetime, limit: int) -> int: ...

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
        response_payload: dict[str, object],
        status: str = "committed",
        timing_era: str = "developing_sect",
        expected_return_at: datetime | None = None,
        completed_at: datetime | None = None,
        resolution_event_id: uuid.UUID | None = None,
    ) -> SectActionIdempotencyORM: ...
