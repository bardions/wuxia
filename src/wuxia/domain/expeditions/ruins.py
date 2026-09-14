"""
Ancient Ruins lifecycle and deterministic expedition outcome resolution (ALPHA-22).

Ruin Lifecycle:
  DISCOVERED -> INVESTIGATING -> PREPARED -> EXPEDITION -> RESOLVED -> EXHAUSTED
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

from wuxia.domain.sect.models import SectMasteryKind


class RuinStage(StrEnum):
    DISCOVERED = "discovered"
    INVESTIGATING = "investigating"
    PREPARED = "prepared"
    EXPEDITION = "expedition"
    RESOLVED = "resolved"
    EXHAUSTED = "exhausted"


class RuinDangerTier(StrEnum):
    MORTAL = "mortal"
    EARTH = "earth"
    SKY = "sky"
    IMMORTAL = "immortal"


class ExpeditionStrategy(StrEnum):
    SPLIT = "split"
    GROUPED = "grouped"


@dataclass(frozen=True)
class KnowledgeArtifact:
    id: uuid.UUID
    name: str
    mastery_affinity: SectMasteryKind
    prestige_value: float
    lore_summary: str
    lineage_fragment: str | None = None


@dataclass(frozen=True)
class RuinSpec:
    id: uuid.UUID
    name: str
    stage: RuinStage
    danger_tier: RuinDangerTier
    primary_affinity: SectMasteryKind
    base_required_power: float
    discovered_at: datetime
    artifacts: tuple[KnowledgeArtifact, ...] = ()
    investigation_progress: float = 0.0  # 0.0 to 100.0


@dataclass(frozen=True)
class ExpeditionOutcome:
    success: bool
    ruin_id: uuid.UUID
    strategy: ExpeditionStrategy
    effective_power: float
    required_power: float
    power_ratio: float
    prestige_gain: float
    affinity_gains: dict[str, float]
    artifacts_acquired: tuple[KnowledgeArtifact, ...]
    injuries: tuple[str, ...]
    bond_cohesion_delta: int
    chronicle_summary: str
    next_stage: RuinStage


_DANGER_POWER_BASE: dict[RuinDangerTier, float] = {
    RuinDangerTier.MORTAL: 50.0,
    RuinDangerTier.EARTH: 350.0,
    RuinDangerTier.SKY: 2500.0,
    RuinDangerTier.IMMORTAL: 20000.0,
}

_STAGE_TRANSITIONS: dict[RuinStage, RuinStage] = {
    RuinStage.DISCOVERED: RuinStage.INVESTIGATING,
    RuinStage.INVESTIGATING: RuinStage.PREPARED,
    RuinStage.PREPARED: RuinStage.EXPEDITION,
    RuinStage.EXPEDITION: RuinStage.RESOLVED,
    RuinStage.RESOLVED: RuinStage.EXHAUSTED,
    RuinStage.EXHAUSTED: RuinStage.EXHAUSTED,
}


def advance_ruin_stage(current_stage: RuinStage) -> RuinStage:
    """Transition to next canonical lifecycle stage."""
    return _STAGE_TRANSITIONS.get(current_stage, current_stage)


def evaluate_expedition_outcome(
    *,
    ruin: RuinSpec,
    team_combat_power: float,
    strategy: ExpeditionStrategy = ExpeditionStrategy.GROUPED,
    mentor_present: bool = False,
    mastery_matched: bool = False,
    preparation_bonus: float = 0.0,  # from investigation (0.0 to 0.3)
    seeded_roll: float = 0.0,  # bounded between -0.05 and +0.05
) -> ExpeditionOutcome:
    """
    Deterministic Expedition Evaluator:
    - Grouped Strategy: +15% mentor protection, +20% boss power, -60% casualty/injury risk, high bond cohesion (+15).
    - Split Strategy: +50% artifact salvage rate, +30% danger/injury risk, pair-level trust (+5).
    - Mastery Match: +15% tactical effectiveness in ruin's affinity domain.
    """
    req_power = max(10.0, ruin.base_required_power or _DANGER_POWER_BASE[ruin.danger_tier])

    # Effective team power adjustments
    strategy_power_mult = 1.20 if strategy == ExpeditionStrategy.GROUPED else 0.95
    mentor_mult = 1.15 if mentor_present else 1.0
    mastery_mult = 1.15 if mastery_matched else 1.0
    prep_mult = 1.0 + max(0.0, min(0.30, preparation_bonus))
    bounded_roll = max(-0.05, min(0.05, seeded_roll))
    roll_mult = 1.0 + bounded_roll

    effective_power = team_combat_power * strategy_power_mult * mentor_mult * mastery_mult * prep_mult * roll_mult
    power_ratio = effective_power / req_power
    success = power_ratio >= 0.90

    # Rewards & Affinity Gains
    affinity_name = ruin.primary_affinity.value
    affinity_gains: dict[str, float] = {}
    artifacts_won: list[KnowledgeArtifact] = []
    injuries: list[str] = []

    if success:
        base_prestige = 30.0 if ruin.danger_tier == RuinDangerTier.MORTAL else (
            120.0 if ruin.danger_tier == RuinDangerTier.EARTH else (
                500.0 if ruin.danger_tier == RuinDangerTier.SKY else 2000.0
            )
        )
        prestige_gain = round(base_prestige * min(2.0, max(0.8, power_ratio)), 2)
        affinity_gains[affinity_name] = round(12.0 * (1.5 if mastery_matched else 1.0), 2)

        # Artifact recovery based on strategy
        if ruin.artifacts:
            take_count = len(ruin.artifacts) if strategy == ExpeditionStrategy.SPLIT else max(1, len(ruin.artifacts) // 2)
            artifacts_won = list(ruin.artifacts[:take_count])
            for art in artifacts_won:
                prestige_gain += art.prestige_value

        bond_delta = 15 if strategy == ExpeditionStrategy.GROUPED else 6
        chronicle = (
            f"The expedition to {ruin.name} triumphed with {effective_power:.1f} effective combat force. "
            f"The sect recovered ancient secrets and secured {prestige_gain:.1f} prestige."
        )
        next_stage = RuinStage.RESOLVED
    else:
        prestige_gain = 5.0
        affinity_gains[affinity_name] = 4.0
        bond_delta = 8 if strategy == ExpeditionStrategy.GROUPED else -5

        # Injury evaluation
        if strategy == ExpeditionStrategy.SPLIT and not mentor_present:
            injuries.append("Minor Qi backlash from an unshielded spiritual ward.")
            if power_ratio < 0.6:
                injuries.append("Severe spiritual trauma requiring hall convalescence.")
        elif strategy == ExpeditionStrategy.GROUPED and mentor_present:
            injuries.append("The mentor absorbed the ruin's defensive shockwave; disciples escaped unharmed.")
        else:
            injuries.append("Disciples were forced to retreat under heavy spiritual suppression.")

        chronicle = (
            f"The expedition to {ruin.name} was repelled by overwhelming spiritual barriers. "
            f"Disciples retreated with hard-won tactical insights."
        )
        next_stage = RuinStage.PREPARED  # Remains prepared to try again

    return ExpeditionOutcome(
        success=success,
        ruin_id=ruin.id,
        strategy=strategy,
        effective_power=round(effective_power, 2),
        required_power=round(req_power, 2),
        power_ratio=round(power_ratio, 4),
        prestige_gain=prestige_gain,
        affinity_gains=affinity_gains,
        artifacts_acquired=tuple(artifacts_won),
        injuries=tuple(injuries),
        bond_cohesion_delta=bond_delta,
        chronicle_summary=chronicle,
        next_stage=next_stage,
    )
