"""Initial skill catalog for Chronicles of the Unknown."""

import uuid

from wuxia.domain.agents.models import (
    MutationTrigger,
    SkillCategory,
    SkillDefinition,
    SkillModifier,
    SkillMutation,
)

# Stable UUIDs for seed-aligned identity
IRON_PALM_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")
WIND_STEP_ID = uuid.UUID("22222222-2222-2222-2222-222222222222")
STONE_BODY_ID = uuid.UUID("33333333-3333-3333-3333-333333333333")


IRON_PALM_MUTATIONS = [
    SkillMutation(
        id=uuid.UUID("11111111-1111-1111-1111-111111111201"),
        name="Crushing Palm",
        summary="Heavy palm strikes gain armor-penetration.",
        unlock_level=5,
        trigger=MutationTrigger.LEVEL_REACHED,
        modifiers=[
            SkillModifier(
                id=uuid.UUID("11111111-1111-1111-1111-111111111301"),
                stat="armor_penetration",
                additive=8.0,
            ),
        ],
    ),
    SkillMutation(
        id=uuid.UUID("11111111-1111-1111-1111-111111111202"),
        name="Burning Palm",
        summary="Palm attacks apply a short burning effect.",
        unlock_level=8,
        trigger=MutationTrigger.EVENT_CHAIN,
        modifiers=[
            SkillModifier(
                id=uuid.UUID("11111111-1111-1111-1111-111111111302"),
                stat="dot_damage",
                additive=12.0,
            ),
        ],
    ),
]

WIND_STEP_MUTATIONS = [
    SkillMutation(
        id=uuid.UUID("22222222-2222-2222-2222-222222222201"),
        name="Phantom Step",
        summary="Movement gains brief evasion windows.",
        unlock_level=4,
        trigger=MutationTrigger.LEVEL_REACHED,
        modifiers=[
            SkillModifier(
                id=uuid.UUID("22222222-2222-2222-2222-222222222301"),
                stat="evasion_chance",
                additive=0.08,
            ),
        ],
    ),
    SkillMutation(
        id=uuid.UUID("22222222-2222-2222-2222-222222222202"),
        name="Sky Stride",
        summary="Burst speed and aerial repositioning improve.",
        unlock_level=7,
        trigger=MutationTrigger.RELATIONSHIP_STATE,
        modifiers=[
            SkillModifier(
                id=uuid.UUID("22222222-2222-2222-2222-222222222302"),
                stat="move_speed",
                multiplicative=1.15,
            ),
        ],
    ),
]

STONE_BODY_MUTATIONS = [
    SkillMutation(
        id=uuid.UUID("33333333-3333-3333-3333-333333333201"),
        name="Jade Skin",
        summary="Body hardening gains strong damage reduction.",
        unlock_level=5,
        trigger=MutationTrigger.LEVEL_REACHED,
        modifiers=[
            SkillModifier(
                id=uuid.UUID("33333333-3333-3333-3333-333333333301"),
                stat="damage_reduction",
                additive=0.10,
            ),
        ],
    ),
    SkillMutation(
        id=uuid.UUID("33333333-3333-3333-3333-333333333202"),
        name="Mountain Core",
        summary="Greatly increases resilience under pressure.",
        unlock_level=9,
        trigger=MutationTrigger.EVENT_CHAIN,
        modifiers=[
            SkillModifier(
                id=uuid.UUID("33333333-3333-3333-3333-333333333302"),
                stat="resilience",
                additive=25.0,
            ),
        ],
    ),
]


INITIAL_SKILLS = [
    SkillDefinition(
        id=IRON_PALM_ID,
        name="Iron Palm",
        category=SkillCategory.COMBAT,
        description="Palm-focused striking art that trades precision for force.",
        max_level=10,
    ),
    SkillDefinition(
        id=WIND_STEP_ID,
        name="Wind Step",
        category=SkillCategory.SPIRITUAL,
        description="Footwork art that amplifies agility and repositioning.",
        max_level=10,
    ),
    SkillDefinition(
        id=STONE_BODY_ID,
        name="Stone Body",
        category=SkillCategory.COMBAT,
        description="Body-tempering discipline that fortifies defense.",
        max_level=10,
    ),
]


SKILL_BASE_MODIFIERS: dict[uuid.UUID, list[SkillModifier]] = {
    IRON_PALM_ID: [
        SkillModifier(
            id=uuid.UUID("11111111-1111-1111-1111-111111111101"),
            stat="combat_power",
            additive=6.0,
        ),
    ],
    WIND_STEP_ID: [
        SkillModifier(
            id=uuid.UUID("22222222-2222-2222-2222-222222222101"),
            stat="move_speed",
            multiplicative=1.05,
        ),
    ],
    STONE_BODY_ID: [
        SkillModifier(
            id=uuid.UUID("33333333-3333-3333-3333-333333333101"),
            stat="resilience",
            additive=10.0,
        ),
    ],
}


SKILL_MUTATIONS: dict[uuid.UUID, list[SkillMutation]] = {
    IRON_PALM_ID: IRON_PALM_MUTATIONS,
    WIND_STEP_ID: WIND_STEP_MUTATIONS,
    STONE_BODY_ID: STONE_BODY_MUTATIONS,
}
