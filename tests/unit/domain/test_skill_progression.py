"""Unit tests for skill progression rules."""

import uuid
from datetime import UTC, datetime

from wuxia.domain.agents.models import (
    AgentSkill,
    AgentSkillMutation,
    MutationTrigger,
    SkillCategory,
    SkillModifier,
    SkillMutation,
)
from wuxia.domain.agents.skill_progression import (
    effective_modifiers,
    level_for_xp,
    progress_skill,
    xp_required_for_level,
)


def _agent_skill() -> AgentSkill:
    return AgentSkill(
        id=uuid.uuid4(),
        skill_id=uuid.uuid4(),
        skill_name="Iron Palm",
        category=SkillCategory.COMBAT,
        level=1,
        xp=0,
        acquired_at=datetime.now(UTC),
    )


def test_xp_curve_is_monotonic():
    values = [xp_required_for_level(level) for level in range(1, 11)]
    assert values[0] == 0
    assert values == sorted(values)


def test_level_for_xp_respects_boundaries():
    lvl_2_xp = xp_required_for_level(2)
    lvl_3_xp = xp_required_for_level(3)

    assert level_for_xp(0, max_level=10) == 1
    assert level_for_xp(lvl_2_xp - 1, max_level=10) == 1
    assert level_for_xp(lvl_2_xp, max_level=10) == 2
    assert level_for_xp(lvl_3_xp, max_level=10) == 3


def test_progress_skill_unlocks_level_mutations():
    skill = _agent_skill()
    mutation = SkillMutation(
        id=uuid.uuid4(),
        name="Crushing Palm",
        summary="Armor penetration increase.",
        unlock_level=2,
        trigger=MutationTrigger.LEVEL_REACHED,
        modifiers=[
            SkillModifier(id=uuid.uuid4(), stat="armor_penetration", additive=8.0),
        ],
    )

    result = progress_skill(
        skill,
        xp_gain=xp_required_for_level(2),
        max_level=10,
        available_mutations=[mutation],
        now=datetime.now(UTC),
    )

    assert result.new_level >= 2
    assert len(result.unlocked_mutation_ids) == 1
    assert skill.mutations[0].active is True


def test_effective_modifiers_aggregates_base_and_mutations():
    skill = _agent_skill()
    skill.level = 3
    mutation_id = uuid.uuid4()
    skill.mutations.append(
        AgentSkillMutation(
            mutation_id=mutation_id,
            unlocked=True,
            active=True,
            unlocked_at=datetime.now(UTC),
        )
    )

    base = [SkillModifier(id=uuid.uuid4(), stat="combat_power", additive=2.0)]
    mutation = SkillMutation(
        id=mutation_id,
        name="Burning Palm",
        summary="Adds burn.",
        unlock_level=2,
        trigger=MutationTrigger.EVENT_CHAIN,
        modifiers=[
            SkillModifier(id=uuid.uuid4(), stat="combat_power", additive=1.0),
            SkillModifier(id=uuid.uuid4(), stat="move_speed", multiplicative=1.10),
        ],
    )

    result = effective_modifiers(
        skill,
        base_modifiers=base,
        mutation_catalog={str(mutation.id): mutation},
    )

    assert result["combat_power"]["additive"] == 9.0
    assert result["move_speed"]["multiplicative"] > 1.0
