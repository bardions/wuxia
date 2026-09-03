from __future__ import annotations

import asyncio
import uuid
from types import SimpleNamespace

import pytest

from wuxia.application.backend_services import SectActionService
from wuxia.core.exceptions import InsufficientMomentumError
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
