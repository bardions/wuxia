"""Application services powering the public FastAPI backend."""
import uuid
from collections.abc import Sequence
from datetime import datetime

from wuxia.application.ports import (
    ActivityRepository,
    AgentRepository,
    ChronicleRepository,
    EventRepository,
    PlayerRepository,
    QiAllocationRepository,
    SectRepository,
)
from wuxia.core.exceptions import (
    DomainError,
    InsufficientMomentumError,
    PlayerNotFoundError,
    SectNotFoundError,
)
from wuxia.domain.momentum.models import MomentumAction, calculate_daily_momentum, calculate_momentum_cost
from wuxia.domain.sect.models import Sect
from wuxia.infrastructure.database.orm.activities import ActivityORM
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.qi_allocations import QiAllocationORM
from wuxia.infrastructure.database.orm.stories import StoryORM


class PlayerQueryService:
    def __init__(self, repository: PlayerRepository) -> None:
        self._repository = repository

    async def get_player(
        self,
        *,
        player_id: uuid.UUID | None,
        username: str | None,
    ) -> PlayerORM:
        if player_id is None and username is None:
            raise DomainError("Provide either player_id or username.")
        player = await self._repository.get(player_id=player_id, username=username)
        if player is None:
            raise PlayerNotFoundError("Player not found.")
        return player


class AgentQueryService:
    def __init__(self, repository: AgentRepository) -> None:
        self._repository = repository

    async def list_agents(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID | None,
        limit: int,
        offset: int,
    ) -> Sequence[AgentORM]:
        return await self._repository.list(
            player_id=player_id,
            sect_id=sect_id,
            limit=limit,
            offset=offset,
        )


class EventQueryService:
    def __init__(self, repository: EventRepository) -> None:
        self._repository = repository

    async def list_events(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID | None,
        limit: int,
        offset: int,
    ) -> Sequence[EventORM]:
        return await self._repository.list(
            player_id=player_id,
            sect_id=sect_id,
            limit=limit,
            offset=offset,
        )


class ChronicleQueryService:
    def __init__(self, repository: ChronicleRepository) -> None:
        self._repository = repository

    async def list_chronicle(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID | None,
        limit: int,
        offset: int,
    ) -> Sequence[StoryORM]:
        return await self._repository.list(
            player_id=player_id,
            sect_id=sect_id,
            limit=limit,
            offset=offset,
        )


class StepsService:
    def __init__(
        self,
        *,
        player_repository: PlayerRepository,
        activity_repository: ActivityRepository,
        sect_repository: SectRepository,
        qi_per_thousand_steps: float,
    ) -> None:
        self._player_repository = player_repository
        self._activity_repository = activity_repository
        self._sect_repository = sect_repository
        self._qi_per_thousand_steps = qi_per_thousand_steps

    async def record_steps(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID,
        steps: int,
        recorded_at: datetime,
    ) -> tuple[ActivityORM, float, float, float, float]:
        if steps <= 0:
            raise DomainError("steps must be greater than zero.")

        player = await self._player_repository.get(player_id=player_id, username=None)
        if player is None:
            raise PlayerNotFoundError(f"Player {player_id} does not exist.")

        sect = await self._sect_repository.get(sect_id, for_update=True)
        if sect is None:
            raise SectNotFoundError(f"Sect {sect_id} does not exist.")
        if sect.player_id != player_id:
            raise DomainError("steps must be recorded against the player-owned sect.")

        raw_qi = round((steps / 1000.0) * self._qi_per_thousand_steps, 4)
        normalized_activity = min(float(steps) / 10.0, 100.0)
        momentum_gain = calculate_daily_momentum(
            activity_value=normalized_activity,
            activity_weight=1.0,
            sect_efficiency=0.0,
        )

        sect_model = _sect_from_orm(sect)
        sect_model.add_qi(raw_qi)
        sect_model.add_momentum(momentum_gain)
        _apply_sect_to_orm(sect_model, sect)

        activity = await self._activity_repository.create_steps(
            player_id=player_id,
            sect_id=sect_id,
            magnitude=float(steps),
            raw_qi=raw_qi,
            recorded_at=recorded_at,
        )
        await self._sect_repository.flush()
        return activity, raw_qi, sect.qi_current, sect.momentum_current, sect.momentum_cap


class SectActionService:
    def __init__(self, *, sect_repository: SectRepository) -> None:
        self._sect_repository = sect_repository

    async def execute_action(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID,
        action: MomentumAction | str,
        sect_size: int = 1,
        efficiency_bonus: float = 0.0,
        occurred_at: datetime | None = None,
    ) -> dict[str, float | uuid.UUID | str]:
        sect = await self._sect_repository.get(sect_id, for_update=True)
        if sect is None:
            raise SectNotFoundError(f"Sect {sect_id} does not exist.")
        if sect.player_id != player_id:
            raise DomainError("action must be executed against the player-owned sect.")

        cost = calculate_momentum_cost(
            action=action,
            sect_size=sect_size,
            efficiency_bonus=efficiency_bonus,
        )
        momentum_before = float(getattr(sect, "momentum_current", 0.0))
        if momentum_before < cost:
            raise InsufficientMomentumError(
                f"Sect '{sect.name}' has {momentum_before:.2f}% momentum but {cost:.2f}% is required for {action}."
            )

        sect_model = _sect_from_orm(sect)
        sect_model.spend_momentum(cost)
        _apply_sect_to_orm(sect_model, sect)
        await self._sect_repository.flush()

        return {
            "sect_id": sect_id,
            "player_id": player_id,
            "action": str(action.value if isinstance(action, MomentumAction) else action),
            "cost": round(cost, 4),
            "momentum_before": round(momentum_before, 4),
            "momentum_after": round(float(sect.momentum_current), 4),
            "qi_current": round(float(sect.qi_current), 4),
            "momentum_current": round(float(sect.momentum_current), 4),
            "occurred_at": occurred_at or datetime.utcnow(),
        }


class QiAllocationService:
    def __init__(
        self,
        *,
        sect_repository: SectRepository,
        allocation_repository: QiAllocationRepository,
    ) -> None:
        self._sect_repository = sect_repository
        self._allocation_repository = allocation_repository

    async def allocate(
        self,
        *,
        sect_id: uuid.UUID,
        reserve_qi: float,
        operations_qi: float,
        development_qi: float,
        agent_pool_qi: float,
        emergency_qi: float,
        note: str | None,
        allocated_at: datetime,
    ) -> QiAllocationORM:
        amounts = [reserve_qi, operations_qi, development_qi, agent_pool_qi, emergency_qi]
        if any(amount < 0 for amount in amounts):
            raise DomainError("Qi allocation amounts must be non-negative.")

        total = round(sum(amounts), 4)
        if total <= 0:
            raise DomainError("At least one Qi allocation bucket must be greater than zero.")

        sect = await self._sect_repository.get(sect_id, for_update=True)
        if sect is None:
            raise SectNotFoundError(f"Sect {sect_id} does not exist.")

        qi_before = sect.qi_current
        sect_model = _sect_from_orm(sect)
        sect_model.spend_qi(total)
        _apply_sect_to_orm(sect_model, sect)

        allocation = await self._allocation_repository.create(
            sect_id=sect_id,
            qi_before=qi_before,
            qi_after=sect.qi_current,
            reserve_qi=reserve_qi,
            operations_qi=operations_qi,
            development_qi=development_qi,
            agent_pool_qi=agent_pool_qi,
            emergency_qi=emergency_qi,
            note=note,
            allocated_at=allocated_at,
        )
        await self._sect_repository.flush()
        return allocation


def _sect_from_orm(sect: object) -> Sect:
    return Sect(
        id=sect.id,
        player_id=sect.player_id,
        name=sect.name,
        tier=sect.tier,
        qi_current=sect.qi_current,
        qi_lifetime_total=sect.qi_lifetime_total,
        qi_last_updated=sect.qi_last_updated,
        created_at=sect.created_at,
        buildings=[],
        momentum_current=getattr(sect, "momentum_current", 0.0),
        momentum_cap=getattr(sect, "momentum_cap", 100.0),
        momentum_last_updated=getattr(sect, "momentum_last_updated", sect.qi_last_updated),
        specialization=getattr(sect, "specialization", "balanced"),
        specialization_tier=getattr(sect, "specialization_tier", "founder"),
        specialization_history=[],
    )


def _apply_sect_to_orm(domain_sect: Sect, orm_sect: object) -> None:
    orm_sect.qi_current = domain_sect.qi_current
    orm_sect.qi_lifetime_total = domain_sect.qi_lifetime_total
    orm_sect.qi_last_updated = domain_sect.qi_last_updated
    orm_sect.momentum_current = domain_sect.momentum_current
    orm_sect.momentum_cap = domain_sect.momentum_cap
    orm_sect.momentum_last_updated = domain_sect.momentum_last_updated or domain_sect.qi_last_updated
    orm_sect.specialization = domain_sect.specialization
    orm_sect.specialization_tier = domain_sect.specialization_tier