"""Momentum economy model.

This is a culture-neutral, percentage-based resource that replaces the
player-facing Qi concept without redesigning the existing simulation pipeline.

The canonical simulation still works off the current activity and sect domain
rules; Momentum is a normalized view layered over those values.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class MomentumAction(StrEnum):
    """Canonical action families expressed as momentum costs."""

    TRAIN_DISCIPLE = "train_disciple"
    EXPEDITION = "expedition"
    SPLIT_EXPEDITION = "split_expedition"
    GROUPED_EXPEDITION = "grouped_expedition"
    PRESTIGE_CONTEST = "prestige_contest"
    RESEARCH = "research"
    ELITE_TRAINING = "elite_training"
    MAJOR_EXPEDITION = "major_expedition"
    SECT_PROJECT = "sect_project"


EXECUTABLE_MOMENTUM_ACTIONS = frozenset(
    {
        MomentumAction.TRAIN_DISCIPLE,
        MomentumAction.EXPEDITION,
        MomentumAction.SPLIT_EXPEDITION,
        MomentumAction.GROUPED_EXPEDITION,
        MomentumAction.PRESTIGE_CONTEST,
        MomentumAction.RESEARCH,
    }
)


@dataclass(frozen=True)
class MomentumBudget:
    """Daily momentum budget with a hard cap and deterministic normalization."""

    current: float
    cap: float = 100.0

    def __post_init__(self) -> None:
        object.__setattr__(self, "current", clamp_momentum(self.current))

    def spend(self, amount: float) -> MomentumBudget:
        remaining = clamp_momentum(self.current - amount)
        return MomentumBudget(current=remaining, cap=self.cap)

    def add(self, amount: float) -> MomentumBudget:
        next_value = clamp_momentum(self.current + amount)
        return MomentumBudget(current=next_value, cap=self.cap)


def clamp_momentum(value: float) -> float:
    """Clamp momentum to a safe percentage-based range for the sect budget."""

    if value < 0.0:
        return 0.0
    if value > 100.0:
        return 100.0
    return round(value, 4)


def calculate_daily_momentum(
    *,
    activity_value: float,
    activity_weight: float = 1.0,
    sect_efficiency: float = 0.0,
    cap: float = 100.0,
) -> float:
    """Convert a normalized daily activity score into a capped momentum percent.

    This intentionally keeps the model simple and deterministic while preventing
    extreme scaling from raw step counts or other activity spikes.
    """

    raw = 10.0 + (0.35 * activity_value * activity_weight) + (0.12 * sect_efficiency)
    return clamp_momentum(min(raw, cap))


def calculate_momentum_cost(
    action: MomentumAction | str,
    sect_size: int = 1,
    efficiency_bonus: float = 0.0,
    *,
    action_key: MomentumAction | str | None = None,
) -> float:
    """Compute a percentage cost for a sect action.

    This function accepts positional or keyword usage so the design remains easy to
    consume from both tests and future API layers while keeping the cost model
    deterministic and bounded.
    """

    normalized_action = action_key if action_key is not None else action
    if isinstance(normalized_action, str):
        normalized_action = MomentumAction(normalized_action)

    base_costs = {
        MomentumAction.TRAIN_DISCIPLE: 10.0,
        MomentumAction.EXPEDITION: 15.0,
        MomentumAction.SPLIT_EXPEDITION: 18.0,
        MomentumAction.GROUPED_EXPEDITION: 12.0,
        MomentumAction.PRESTIGE_CONTEST: 22.0,
        MomentumAction.RESEARCH: 20.0,
        MomentumAction.ELITE_TRAINING: 30.0,
        MomentumAction.MAJOR_EXPEDITION: 40.0,
        MomentumAction.SECT_PROJECT: 50.0,
    }

    base = float(base_costs[normalized_action])
    size_multiplier = 1.0 + (0.08 * max(sect_size - 1, 0))
    efficiency_multiplier = max(0.0, 1.0 - min(efficiency_bonus, 0.35))
    cost = base * size_multiplier * efficiency_multiplier

    if normalized_action in {
        MomentumAction.TRAIN_DISCIPLE,
        MomentumAction.EXPEDITION,
        MomentumAction.SPLIT_EXPEDITION,
        MomentumAction.GROUPED_EXPEDITION,
        MomentumAction.PRESTIGE_CONTEST,
        MomentumAction.RESEARCH,
    }:
        cost = max(5.0, min(60.0, cost))
    else:
        cost = max(10.0, min(60.0, cost))

    return round(cost, 4)


def momentum_action_costs() -> dict[str, float]:
    """Return the default alpha costs for the canonical action families."""

    return {
        MomentumAction.TRAIN_DISCIPLE.value: calculate_momentum_cost(
            action=MomentumAction.TRAIN_DISCIPLE
        ),
        MomentumAction.EXPEDITION.value: calculate_momentum_cost(action=MomentumAction.EXPEDITION),
        MomentumAction.SPLIT_EXPEDITION.value: calculate_momentum_cost(
            action=MomentumAction.SPLIT_EXPEDITION
        ),
        MomentumAction.GROUPED_EXPEDITION.value: calculate_momentum_cost(
            action=MomentumAction.GROUPED_EXPEDITION
        ),
        MomentumAction.PRESTIGE_CONTEST.value: calculate_momentum_cost(
            action=MomentumAction.PRESTIGE_CONTEST
        ),
        MomentumAction.RESEARCH.value: calculate_momentum_cost(action=MomentumAction.RESEARCH),
        MomentumAction.ELITE_TRAINING.value: calculate_momentum_cost(
            action=MomentumAction.ELITE_TRAINING
        ),
        MomentumAction.MAJOR_EXPEDITION.value: calculate_momentum_cost(
            action=MomentumAction.MAJOR_EXPEDITION
        ),
        MomentumAction.SECT_PROJECT.value: calculate_momentum_cost(
            action=MomentumAction.SECT_PROJECT
        ),
    }
