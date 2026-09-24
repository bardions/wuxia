from __future__ import annotations

import asyncio
import uuid
from types import SimpleNamespace

import pytest

from wuxia.application.backend_services import SectActionService
from wuxia.core.exceptions import InsufficientMomentumError, RequestIdempotencyConflictError
from wuxia.domain.momentum.models import (
    MomentumAction,
    calculate_daily_momentum,
    calculate_momentum_cost,
    clamp_momentum,
)
from wuxia.domain.sect.models import SectTier


def test_daily_momentum_generation_caps_at_100_percent() -> None:
    generated = calculate_daily_momentum(activity_value=1000.0, activity_weight=2.0, sect_efficiency=0.0)
    assert 0.0 <= generated <= 100.0
    assert generated == 100.0


def test_daily_momentum_generation_scales_with_activity() -> None:
    low = calculate_daily_momentum(activity_value=10.0, activity_weight=1.0, sect_efficiency=0.0)
    high = calculate_daily_momentum(activity_value=100.0, activity_weight=1.0, sect_efficiency=0.0)
    assert low < high
    assert 0.0 < low < 100.0
    assert 0.0 < high <= 100.0


def test_action_costs_match_alpha_examples() -> None:
    assert calculate_momentum_cost(MomentumAction.TRAIN_DISCIPLE, sect_size=1) == 10.0
    assert calculate_momentum_cost(MomentumAction.EXPEDITION, sect_size=1) == 15.0
    assert calculate_momentum_cost(MomentumAction.SPLIT_EXPEDITION, sect_size=1) == 18.0
    assert calculate_momentum_cost(MomentumAction.GROUPED_EXPEDITION, sect_size=1) == 12.0
    assert calculate_momentum_cost(MomentumAction.PRESTIGE_CONTEST, sect_size=1) == 22.0
    assert calculate_momentum_cost(MomentumAction.RESEARCH, sect_size=1) == 20.0


def test_costs_scale_with_sect_size_and_efficiency() -> None:
    base = calculate_momentum_cost(MomentumAction.TRAIN_DISCIPLE, sect_size=4)
    reduced = calculate_momentum_cost(
        MomentumAction.TRAIN_DISCIPLE,
        sect_size=4,
        efficiency_bonus=0.15,
    )
    assert base > 10.0
    assert reduced < base
    assert 0.0 <= reduced <= 100.0


def test_clamp_momentum_prevents_inflation() -> None:
    assert clamp_momentum(150.0) == 100.0
    assert clamp_momentum(-5.0) == 0.0
    assert clamp_momentum(42.5) == 42.5


def test_sect_action_service_spends_momentum_without_touching_qi() -> None:
    sect_id = uuid.uuid4()
    player_id = uuid.uuid4()
    async def fake_get(sect_id_arg, for_update=False):
        return SimpleNamespace(
            id=sect_id,
            player_id=player_id,
            name="Test Sect",
            tier=SectTier.MORTAL,
            qi_current=456.0,
            qi_lifetime_total=789.0,
            qi_last_updated=None,
            created_at=None,
            momentum_current=50.0,
            momentum_cap=100.0,
            momentum_last_updated=None,
        )

    async def fake_flush() -> None:
        return None

    repo = SimpleNamespace(
        get=fake_get,
        flush=fake_flush,
    )

    service = SectActionService(sect_repository=repo)
    result = asyncio.run(
        service.execute_action(
            player_id=player_id,
            sect_id=sect_id,
            action=MomentumAction.TRAIN_DISCIPLE,
            sect_size=1,
            efficiency_bonus=0.0,
        )
    )

    assert result["cost"] == 10.0
    assert result["momentum_after"] == 40.0
    assert result["qi_current"] == 456.0
    assert result["momentum_current"] == 40.0


def test_sect_action_service_rejects_underfunded_momentum() -> None:
    sect_id = uuid.uuid4()
    player_id = uuid.uuid4()
    async def fake_get(sect_id_arg, for_update=False):
        return SimpleNamespace(
            id=sect_id,
            player_id=player_id,
            name="Test Sect",
            tier=SectTier.MORTAL,
            qi_current=10.0,
            qi_lifetime_total=10.0,
            qi_last_updated=None,
            created_at=None,
            momentum_current=5.0,
            momentum_cap=100.0,
            momentum_last_updated=None,
        )

    async def fake_flush() -> None:
        return None

    repo = SimpleNamespace(
        get=fake_get,
        flush=fake_flush,
    )

    service = SectActionService(sect_repository=repo)
    with pytest.raises(InsufficientMomentumError):
        asyncio.run(
            service.execute_action(
                player_id=player_id,
                sect_id=sect_id,
                action=MomentumAction.EXPEDITION,
                sect_size=1,
                efficiency_bonus=0.0,
            )
        )


def test_sect_action_service_replays_same_idempotency_key_without_double_spend() -> None:
    sect_id = uuid.uuid4()
    player_id = uuid.uuid4()
    sect_row = SimpleNamespace(
        id=sect_id,
        player_id=player_id,
        name="Replay Sect",
        tier=SectTier.MORTAL,
        qi_current=200.0,
        qi_lifetime_total=500.0,
        qi_last_updated=None,
        created_at=None,
        momentum_current=80.0,
        momentum_cap=100.0,
        momentum_last_updated=None,
    )

    async def fake_get(sect_id_arg, for_update=False):
        assert sect_id_arg == sect_id
        return sect_row

    async def fake_flush() -> None:
        return None

    class _IdempotencyRepo:
        def __init__(self) -> None:
            self._records: dict[tuple[uuid.UUID, str], SimpleNamespace] = {}

        async def get(self, *, player_id: uuid.UUID, idempotency_key: str):
            return self._records.get((player_id, idempotency_key))

        async def create(
            self,
            *,
            player_id: uuid.UUID,
            sect_id: uuid.UUID,
            idempotency_key: str,
            request_hash: str,
            response_payload: dict,
        ):
            record = SimpleNamespace(
                player_id=player_id,
                sect_id=sect_id,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                response_payload=response_payload,
            )
            self._records[(player_id, idempotency_key)] = record
            return record

    repo = SimpleNamespace(get=fake_get, flush=fake_flush)
    idempotency_repo = _IdempotencyRepo()
    service = SectActionService(
        sect_repository=repo,
        idempotency_repository=idempotency_repo,
    )

    first = asyncio.run(
        service.execute_action(
            player_id=player_id,
            sect_id=sect_id,
            action=MomentumAction.TRAIN_DISCIPLE,
            idempotency_key="decide-001",
            sect_size=1,
            efficiency_bonus=0.0,
        )
    )
    momentum_after_first = sect_row.momentum_current

    second = asyncio.run(
        service.execute_action(
            player_id=player_id,
            sect_id=sect_id,
            action=MomentumAction.TRAIN_DISCIPLE,
            idempotency_key="decide-001",
            sect_size=1,
            efficiency_bonus=0.0,
        )
    )

    assert first["cost"] == 10.0
    assert first["momentum_after"] == 70.0
    assert second["action"] == first["action"]
    assert second["cost"] == first["cost"]
    assert second["momentum_before"] == first["momentum_before"]
    assert second["momentum_after"] == first["momentum_after"]
    assert momentum_after_first == 70.0
    assert sect_row.momentum_current == 70.0


def test_sect_action_service_rejects_idempotency_key_reuse_with_changed_payload() -> None:
    sect_id = uuid.uuid4()
    player_id = uuid.uuid4()
    sect_row = SimpleNamespace(
        id=sect_id,
        player_id=player_id,
        name="Replay Sect",
        tier=SectTier.MORTAL,
        qi_current=200.0,
        qi_lifetime_total=500.0,
        qi_last_updated=None,
        created_at=None,
        momentum_current=80.0,
        momentum_cap=100.0,
        momentum_last_updated=None,
    )

    async def fake_get(sect_id_arg, for_update=False):
        assert sect_id_arg == sect_id
        return sect_row

    async def fake_flush() -> None:
        return None

    class _IdempotencyRepo:
        def __init__(self) -> None:
            self._records: dict[tuple[uuid.UUID, str], SimpleNamespace] = {}

        async def get(self, *, player_id: uuid.UUID, idempotency_key: str):
            return self._records.get((player_id, idempotency_key))

        async def create(
            self,
            *,
            player_id: uuid.UUID,
            sect_id: uuid.UUID,
            idempotency_key: str,
            request_hash: str,
            response_payload: dict,
        ):
            record = SimpleNamespace(
                player_id=player_id,
                sect_id=sect_id,
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                response_payload=response_payload,
            )
            self._records[(player_id, idempotency_key)] = record
            return record

    repo = SimpleNamespace(get=fake_get, flush=fake_flush)
    idempotency_repo = _IdempotencyRepo()
    service = SectActionService(
        sect_repository=repo,
        idempotency_repository=idempotency_repo,
    )

    asyncio.run(
        service.execute_action(
            player_id=player_id,
            sect_id=sect_id,
            action=MomentumAction.TRAIN_DISCIPLE,
            idempotency_key="decide-002",
            sect_size=1,
            efficiency_bonus=0.0,
        )
    )

    with pytest.raises(RequestIdempotencyConflictError):
        asyncio.run(
            service.execute_action(
                player_id=player_id,
                sect_id=sect_id,
                action=MomentumAction.RESEARCH,
                idempotency_key="decide-002",
                sect_size=1,
                efficiency_bonus=0.0,
            )
        )


def test_sect_action_service_writes_deterministic_reaction_fields() -> None:
    sect_id = uuid.uuid4()
    player_id = uuid.uuid4()
    target_agent_id = uuid.uuid4()
    elder_id = uuid.uuid4()
    sect_row = SimpleNamespace(
        id=sect_id,
        player_id=player_id,
        name="Replay Sect",
        tier=SectTier.MORTAL,
        qi_current=200.0,
        qi_lifetime_total=500.0,
        qi_last_updated=None,
        created_at=None,
        momentum_current=100.0,
        momentum_cap=100.0,
        momentum_last_updated=None,
    )
    target_agent = SimpleNamespace(id=target_agent_id, name="Mei")
    elder = SimpleNamespace(id=elder_id, name="Elder Ren")
    created_context = {}

    async def fake_get(sect_id_arg, for_update=False):
        assert sect_id_arg == sect_id
        return sect_row

    async def fake_flush() -> None:
        return None

    class _AgentRepo:
        async def get_in_sect(self, *, agent_id: uuid.UUID, sect_id: uuid.UUID):
            return target_agent if agent_id == target_agent_id else None

        async def get_first_elder_in_sect(self, *, sect_id: uuid.UUID):
            return elder

    class _EventRepo:
        async def list(self, *, player_id: uuid.UUID, sect_id: uuid.UUID | None, limit: int, offset: int):
            return []

        async def create_training_event(self, *, sect_id: uuid.UUID, agent_id: uuid.UUID, context: dict, severity: float, occurred_at):
            created_context.update(context)
            return SimpleNamespace(id=uuid.uuid4())

        async def create_founding_scene(self, **kwargs):
            return SimpleNamespace(id=uuid.uuid4())

    class _RelationshipService:
        async def apply_interaction(self, **kwargs):
            return SimpleNamespace(event_id=uuid.uuid4())

    repo = SimpleNamespace(get=fake_get, flush=fake_flush)
    service = SectActionService(
        sect_repository=repo,
        agent_repository=_AgentRepo(),
        event_repository=_EventRepo(),
        relationship_service=_RelationshipService(),
    )

    asyncio.run(
        service.execute_action(
            player_id=player_id,
            sect_id=sect_id,
            action=MomentumAction.TRAIN_DISCIPLE,
            target_agent_id=target_agent_id,
            response_kind="stay_with_them",
            sect_size=1,
            efficiency_bonus=0.0,
        )
    )

    assert created_context["what_changed"]
    assert created_context["who_changed"] == "Mei"
    assert "actor_reaction" in created_context
    assert "witness_reaction" in created_context
    assert "social_pressure" in created_context
    assert "future_hook" in created_context
    assert "what_happens_next" in created_context
    assert "why_it_matters" in created_context
