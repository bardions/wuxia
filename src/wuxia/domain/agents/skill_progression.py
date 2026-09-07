"""Skill progression rules: XP, levels, modifiers, and mutations."""
from dataclasses import dataclass
from datetime import UTC, datetime

from wuxia.domain.agents.models import (
    AgentSkill,
    AgentSkillMutation,
    SkillModifier,
    SkillMutation,
)


BASE_XP_PER_LEVEL = 100
XP_CURVE_FACTOR = 1.35


@dataclass(frozen=True)
class ProgressionResult:
    old_level: int
    new_level: int
    xp_gained: int
    level_ups: int
    unlocked_mutation_ids: list[str]


def xp_required_for_level(level: int) -> int:
    """Total XP required to reach a target level (1-indexed)."""
    if level <= 1:
        return 0
    total = 0.0
    for n in range(1, level):
        total += BASE_XP_PER_LEVEL * (n ** XP_CURVE_FACTOR)
    return int(round(total))


def level_for_xp(total_xp: int, max_level: int) -> int:
    """Compute level from accumulated XP with an upper cap."""
    level = 1
    while level < max_level and total_xp >= xp_required_for_level(level + 1):
        level += 1
    return level


def progress_skill(
    skill: AgentSkill,
    xp_gain: int,
    *,
    max_level: int,
    available_mutations: list[SkillMutation] | None = None,
    now: datetime | None = None,
) -> ProgressionResult:
    """Apply XP, recompute level, and unlock level-gated mutations."""
    old_level = skill.level
    skill.xp = max(skill.xp + max(xp_gain, 0), 0)
    skill.level = level_for_xp(skill.xp, max_level)

    unlocked: list[str] = []
    if available_mutations:
        current_ids = {m.mutation_id for m in skill.mutations}
        timestamp = now or datetime.now(UTC)
        for mutation in available_mutations:
            if mutation.id in current_ids:
                continue
            if skill.level >= mutation.unlock_level:
                skill.mutations.append(
                    AgentSkillMutation(
                        mutation_id=mutation.id,
                        unlocked=True,
                        active=True,
                        unlocked_at=timestamp,
                    )
                )
                unlocked.append(str(mutation.id))

    return ProgressionResult(
        old_level=old_level,
        new_level=skill.level,
        xp_gained=max(xp_gain, 0),
        level_ups=max(skill.level - old_level, 0),
        unlocked_mutation_ids=unlocked,
    )


def effective_modifiers(
    skill: AgentSkill,
    *,
    base_modifiers: list[SkillModifier],
    mutation_catalog: dict[str, SkillMutation] | None = None,
) -> dict[str, dict[str, float]]:
    """
    Build final modifier map:
      stat -> { additive, multiplicative }

    Scaling rule (simple):
      additive scales linearly with level
      multiplicative gains 1 percent of distance from 1.0 per extra level
    """
    result: dict[str, dict[str, float]] = {}

    def apply(mod: SkillModifier, level: int) -> None:
        stat = mod.stat
        if stat not in result:
            result[stat] = {"additive": 0.0, "multiplicative": 1.0}

        result[stat]["additive"] += mod.additive * level

        # Smooth multiplicative scaling with level growth
        delta = mod.multiplicative - 1.0
        scaled_mult = 1.0 + delta * (1.0 + 0.01 * max(level - 1, 0))
        result[stat]["multiplicative"] *= scaled_mult

    for mod in base_modifiers:
        apply(mod, skill.level)

    if mutation_catalog:
        for state in skill.mutations:
            if not state.active:
                continue
            mutation = mutation_catalog.get(str(state.mutation_id))
            if mutation is None:
                continue
            for mod in mutation.modifiers:
                apply(mod, skill.level)

    for stat in result:
        result[stat]["additive"] = round(result[stat]["additive"], 4)
        result[stat]["multiplicative"] = round(result[stat]["multiplicative"], 6)

    return result
