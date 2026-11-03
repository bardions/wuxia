"""
Cultivation domain models, 26-realm ladder, and deterministic combat power calculations.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import IntEnum, StrEnum


class CultivationRealmCategory(StrEnum):
    MORTAL_STAGE = "mortal_stage"
    QI_STAGE = "qi_stage"
    CORE_STAGE = "core_stage"
    GRANDMASTER = "grandmaster"
    ASCENDANT = "ascendant"
    SOVEREIGN = "sovereign"
    IMMORTAL = "immortal"
    TRANSCENDENT = "transcendent"
    DIVINE = "divine"
    SUPREME = "supreme"


class CultivationRealmTier(IntEnum):
    MORTAL = 0
    BODY_TEMPERING = 1
    QI_GATHERING = 2
    QI_CONDENSATION = 3
    FOUNDATION_ESTABLISHMENT = 4
    CORE_FORMATION = 5
    GOLDEN_CORE = 6
    NASCENT_SOUL = 7
    SOUL_TRANSFORMATION = 8
    SPIRIT_LORD = 9
    VOID_WALKER = 10
    DOMAIN_MASTER = 11
    HEAVENLY_ASCENDANT = 12
    SAINT = 13
    GREAT_SAINT = 14
    DAO_LORD = 15
    DAO_KING = 16
    DAO_EMPEROR = 17
    TRUE_IMMORTAL = 18
    EARTH_IMMORTAL = 19
    HEAVENLY_IMMORTAL = 20
    GOLDEN_IMMORTAL = 21
    IMMORTAL_KING = 22
    IMMORTAL_EMPEROR = 23
    CELESTIAL_SOVEREIGN = 24
    ETERNAL_SOVEREIGN = 25


@dataclass(frozen=True)
class CultivationRealmSpec:
    tier: CultivationRealmTier
    name: str
    category: CultivationRealmCategory
    combat_base_multiplier: float
    combat_base_points: float
    breakthrough_prestige_base: float
    capabilities_summary: str


CULTIVATION_REALM_LADDER: dict[CultivationRealmTier, CultivationRealmSpec] = {
    CultivationRealmTier.MORTAL: CultivationRealmSpec(
        tier=CultivationRealmTier.MORTAL,
        name="Mortal",
        category=CultivationRealmCategory.MORTAL_STAGE,
        combat_base_multiplier=1.0,
        combat_base_points=10.0,
        breakthrough_prestige_base=2.0,
        capabilities_summary="Unawakened physical labor; vulnerable to wild beasts.",
    ),
    CultivationRealmTier.BODY_TEMPERING: CultivationRealmSpec(
        tier=CultivationRealmTier.BODY_TEMPERING,
        name="Body Tempering",
        category=CultivationRealmCategory.MORTAL_STAGE,
        combat_base_multiplier=2.5,
        combat_base_points=25.0,
        breakthrough_prestige_base=5.0,
        capabilities_summary="Skin and bone refinement; immune to common mundane diseases.",
    ),
    CultivationRealmTier.QI_GATHERING: CultivationRealmSpec(
        tier=CultivationRealmTier.QI_GATHERING,
        name="Qi Gathering",
        category=CultivationRealmCategory.MORTAL_STAGE,
        combat_base_multiplier=4.0,
        combat_base_points=40.0,
        breakthrough_prestige_base=10.0,
        capabilities_summary="Sensing environmental Qi; can wield basic spiritual tools.",
    ),
    CultivationRealmTier.QI_CONDENSATION: CultivationRealmSpec(
        tier=CultivationRealmTier.QI_CONDENSATION,
        name="Qi Condensation",
        category=CultivationRealmCategory.QI_STAGE,
        combat_base_multiplier=5.0,
        combat_base_points=50.0,
        breakthrough_prestige_base=15.0,
        capabilities_summary=(
            'Internal Qi circulation; basic elemental manipulation & mart'
            'ial forms.'
        ),
    ),
    CultivationRealmTier.FOUNDATION_ESTABLISHMENT: CultivationRealmSpec(
        tier=CultivationRealmTier.FOUNDATION_ESTABLISHMENT,
        name="Foundation Establishment",
        category=CultivationRealmCategory.QI_STAGE,
        combat_base_multiplier=20.0,
        combat_base_points=200.0,
        breakthrough_prestige_base=40.0,
        capabilities_summary=(
            'Solid spiritual foundation; flight via spiritual weapons; 20'
            '0-year lifespan.'
        ),
    ),
    CultivationRealmTier.CORE_FORMATION: CultivationRealmSpec(
        tier=CultivationRealmTier.CORE_FORMATION,
        name="Core Formation",
        category=CultivationRealmCategory.QI_STAGE,
        combat_base_multiplier=80.0,
        combat_base_points=800.0,
        breakthrough_prestige_base=100.0,
        capabilities_summary=(
            'Condenses internal Golden/Elemental Core; can lead expeditio'
            'ns into ruins.'
        ),
    ),
    CultivationRealmTier.GOLDEN_CORE: CultivationRealmSpec(
        tier=CultivationRealmTier.GOLDEN_CORE,
        name="Golden Core",
        category=CultivationRealmCategory.CORE_STAGE,
        combat_base_multiplier=160.0,
        combat_base_points=1600.0,
        breakthrough_prestige_base=200.0,
        capabilities_summary="Flawless spiritual core; unlocks domain-infused techniques.",
    ),
    CultivationRealmTier.NASCENT_SOUL: CultivationRealmSpec(
        tier=CultivationRealmTier.NASCENT_SOUL,
        name="Nascent Soul",
        category=CultivationRealmCategory.CORE_STAGE,
        combat_base_multiplier=320.0,
        combat_base_points=3200.0,
        breakthrough_prestige_base=450.0,
        capabilities_summary=(
            'Soul can survive body destruction; 1,000-year lifespan; crea'
            'tes lineages.'
        ),
    ),
    CultivationRealmTier.SOUL_TRANSFORMATION: CultivationRealmSpec(
        tier=CultivationRealmTier.SOUL_TRANSFORMATION,
        name="Soul Transformation",
        category=CultivationRealmCategory.CORE_STAGE,
        combat_base_multiplier=600.0,
        combat_base_points=6000.0,
        breakthrough_prestige_base=800.0,
        capabilities_summary="Soul projects into the spiritual realm; can mentor multiple schools.",
    ),
    CultivationRealmTier.SPIRIT_LORD: CultivationRealmSpec(
        tier=CultivationRealmTier.SPIRIT_LORD,
        name="Spirit Lord",
        category=CultivationRealmCategory.GRANDMASTER,
        combat_base_multiplier=1200.0,
        combat_base_points=12000.0,
        breakthrough_prestige_base=1500.0,
        capabilities_summary="Commands regional spiritual veins; establishes sect-wide traditions.",
    ),
    CultivationRealmTier.VOID_WALKER: CultivationRealmSpec(
        tier=CultivationRealmTier.VOID_WALKER,
        name="Void Walker",
        category=CultivationRealmCategory.GRANDMASTER,
        combat_base_multiplier=2500.0,
        combat_base_points=25000.0,
        breakthrough_prestige_base=2500.0,
        capabilities_summary="Steps through dimensional folds; immune to mundane spatial traps.",
    ),
    CultivationRealmTier.DOMAIN_MASTER: CultivationRealmSpec(
        tier=CultivationRealmTier.DOMAIN_MASTER,
        name="Domain Master",
        category=CultivationRealmCategory.GRANDMASTER,
        combat_base_multiplier=5000.0,
        combat_base_points=50000.0,
        breakthrough_prestige_base=4000.0,
        capabilities_summary="Enforces individual Dao domain over battlefield radius.",
    ),
    CultivationRealmTier.HEAVENLY_ASCENDANT: CultivationRealmSpec(
        tier=CultivationRealmTier.HEAVENLY_ASCENDANT,
        name="Heavenly Ascendant",
        category=CultivationRealmCategory.ASCENDANT,
        combat_base_multiplier=10000.0,
        combat_base_points=100000.0,
        breakthrough_prestige_base=6500.0,
        capabilities_summary="Survives Heavenly Tribulation; commands celestial spirit arts.",
    ),
    CultivationRealmTier.SAINT: CultivationRealmSpec(
        tier=CultivationRealmTier.SAINT,
        name="Saint",
        category=CultivationRealmCategory.ASCENDANT,
        combat_base_multiplier=20000.0,
        combat_base_points=200000.0,
        breakthrough_prestige_base=10000.0,
        capabilities_summary="Saintly aura suppresses lower realms; revered across continents.",
    ),
    CultivationRealmTier.GREAT_SAINT: CultivationRealmSpec(
        tier=CultivationRealmTier.GREAT_SAINT,
        name="Great Saint",
        category=CultivationRealmCategory.ASCENDANT,
        combat_base_multiplier=40000.0,
        combat_base_points=400000.0,
        breakthrough_prestige_base=15000.0,
        capabilities_summary="Manifests Saint Avatar; leads grand inter-sect alliances.",
    ),
    CultivationRealmTier.DAO_LORD: CultivationRealmSpec(
        tier=CultivationRealmTier.DAO_LORD,
        name="Dao Lord",
        category=CultivationRealmCategory.SOVEREIGN,
        combat_base_multiplier=80000.0,
        combat_base_points=800000.0,
        breakthrough_prestige_base=25000.0,
        capabilities_summary="Master of a fundamental universal Dao path.",
    ),
    CultivationRealmTier.DAO_KING: CultivationRealmSpec(
        tier=CultivationRealmTier.DAO_KING,
        name="Dao King",
        category=CultivationRealmCategory.SOVEREIGN,
        combat_base_multiplier=160000.0,
        combat_base_points=1600000.0,
        breakthrough_prestige_base=40000.0,
        capabilities_summary="Commands legions of tributary sects; reshapes mountain ranges.",
    ),
    CultivationRealmTier.DAO_EMPEROR: CultivationRealmSpec(
        tier=CultivationRealmTier.DAO_EMPEROR,
        name="Dao Emperor",
        category=CultivationRealmCategory.SOVEREIGN,
        combat_base_multiplier=350000.0,
        combat_base_points=3500000.0,
        breakthrough_prestige_base=60000.0,
        capabilities_summary="Sovereign authority over major realm spiritual planes.",
    ),
    CultivationRealmTier.TRUE_IMMORTAL: CultivationRealmSpec(
        tier=CultivationRealmTier.TRUE_IMMORTAL,
        name="True Immortal",
        category=CultivationRealmCategory.IMMORTAL,
        combat_base_multiplier=750000.0,
        combat_base_points=7500000.0,
        breakthrough_prestige_base=100000.0,
        capabilities_summary="Transcends mortal aging; immune to physical decay.",
    ),
    CultivationRealmTier.EARTH_IMMORTAL: CultivationRealmSpec(
        tier=CultivationRealmTier.EARTH_IMMORTAL,
        name="Earth Immortal",
        category=CultivationRealmCategory.IMMORTAL,
        combat_base_multiplier=1500000.0,
        combat_base_points=15000000.0,
        breakthrough_prestige_base=150000.0,
        capabilities_summary="Anchors personal spirit into the planetary crust.",
    ),
    CultivationRealmTier.HEAVENLY_IMMORTAL: CultivationRealmSpec(
        tier=CultivationRealmTier.HEAVENLY_IMMORTAL,
        name="Heavenly Immortal",
        category=CultivationRealmCategory.IMMORTAL,
        combat_base_multiplier=3000000.0,
        combat_base_points=30000000.0,
        breakthrough_prestige_base=250000.0,
        capabilities_summary="Ascends to higher spiritual planes; commands stellar arrays.",
    ),
    CultivationRealmTier.GOLDEN_IMMORTAL: CultivationRealmSpec(
        tier=CultivationRealmTier.GOLDEN_IMMORTAL,
        name="Golden Immortal",
        category=CultivationRealmCategory.IMMORTAL,
        combat_base_multiplier=6000000.0,
        combat_base_points=60000000.0,
        breakthrough_prestige_base=400000.0,
        capabilities_summary="Indestructible golden body; impervious to regular Dao suppression.",
    ),
    CultivationRealmTier.IMMORTAL_KING: CultivationRealmSpec(
        tier=CultivationRealmTier.IMMORTAL_KING,
        name="Immortal King",
        category=CultivationRealmCategory.TRANSCENDENT,
        combat_base_multiplier=12000000.0,
        combat_base_points=120000000.0,
        breakthrough_prestige_base=600000.0,
        capabilities_summary="Rules over immortal provinces; creates new heavenly laws.",
    ),
    CultivationRealmTier.IMMORTAL_EMPEROR: CultivationRealmSpec(
        tier=CultivationRealmTier.IMMORTAL_EMPEROR,
        name="Immortal Emperor",
        category=CultivationRealmCategory.TRANSCENDENT,
        combat_base_multiplier=25000000.0,
        combat_base_points=250000000.0,
        breakthrough_prestige_base=900000.0,
        capabilities_summary="Commands the fate of entire realms and ancient star clusters.",
    ),
    CultivationRealmTier.CELESTIAL_SOVEREIGN: CultivationRealmSpec(
        tier=CultivationRealmTier.CELESTIAL_SOVEREIGN,
        name="Celestial Sovereign",
        category=CultivationRealmCategory.DIVINE,
        combat_base_multiplier=50000000.0,
        combat_base_points=500000000.0,
        breakthrough_prestige_base=1500000.0,
        capabilities_summary="Manipulates cosmic time and planar boundaries.",
    ),
    CultivationRealmTier.ETERNAL_SOVEREIGN: CultivationRealmSpec(
        tier=CultivationRealmTier.ETERNAL_SOVEREIGN,
        name="Eternal Sovereign",
        category=CultivationRealmCategory.SUPREME,
        combat_base_multiplier=100000000.0,
        combat_base_points=1000000000.0,
        breakthrough_prestige_base=3000000.0,
        capabilities_summary="Coexists with the Dao; immortal existence across all dimensions.",
    ),
}


# Map legacy 7 stages to closest 26-realm tier for backwards compatibility
LEGACY_STAGE_MAPPING: dict[str, CultivationRealmTier] = {
    "qi_condensation": CultivationRealmTier.QI_CONDENSATION,
    "foundation": CultivationRealmTier.FOUNDATION_ESTABLISHMENT,
    "core_formation": CultivationRealmTier.CORE_FORMATION,
    "nascent_soul": CultivationRealmTier.NASCENT_SOUL,
    "void_refinement": CultivationRealmTier.SOUL_TRANSFORMATION,
    "body_integration": CultivationRealmTier.SPIRIT_LORD,
    "mahayana": CultivationRealmTier.HEAVENLY_ASCENDANT,
}


def get_realm_spec(tier_or_name: CultivationRealmTier | int | str) -> CultivationRealmSpec:
    """Retrieve realm specification by tier enum, integer, or name string."""
    if isinstance(tier_or_name, CultivationRealmTier):
        return CULTIVATION_REALM_LADDER[tier_or_name]
    if isinstance(tier_or_name, int):
        tier = CultivationRealmTier(tier_or_name)
        return CULTIVATION_REALM_LADDER[tier]
    if isinstance(tier_or_name, str):
        normalized = tier_or_name.strip().lower().replace(" ", "_").replace("-", "_")
        if normalized in LEGACY_STAGE_MAPPING:
            return CULTIVATION_REALM_LADDER[LEGACY_STAGE_MAPPING[normalized]]
        for tier, spec in CULTIVATION_REALM_LADDER.items():
            if spec.name.lower().replace(" ", "_") == normalized or tier.name.lower() == normalized:
                return spec
    raise ValueError(f"Unknown cultivation realm tier or name: {tier_or_name}")


@dataclass(frozen=True)
class CombatCalculationResult:
    total_power: float
    realm_base_points: float
    attribute_multiplier: float
    mastery_multiplier: float
    trait_multiplier: float
    relationship_multiplier: float
    seeded_roll_multiplier: float


def calculate_combat_power(
    *,
    realm: CultivationRealmTier | int | str,
    attributes: dict[str, float] | None = None,
    weapon_mastery_level: float = 0.0,
    element_mastery_level: float = 0.0,
    trait_bonus: float = 0.0,
    relationship_bonus: float = 0.0,
    seeded_roll: float = 0.0,  # bounded between -0.05 and +0.05
) -> CombatCalculationResult:
    """
    Deterministic Combat Effectiveness Formulation:
    Power = RealmBase * (1 + sum(Attr_i / 100)) * (1 + M_weapon + M_elem) * (1 + T_trait) * (1 + R_rel) * (1 + Roll)
    """
    spec = get_realm_spec(realm)
    base_points = spec.combat_base_points

    attrs = attributes or {}
    attr_sum = sum(max(0.0, float(v)) for v in attrs.values())
    attr_multiplier = 1.0 + (attr_sum / 100.0)

    # Masteries (each point of weapon/element mastery adds a fractional boost, e.g. 0.05 per
    # tier/level)
    m_weapon = max(0.0, float(weapon_mastery_level))
    m_elem = max(0.0, float(element_mastery_level))
    mastery_multiplier = 1.0 + m_weapon + m_elem

    # Trait & Rel bonuses
    t_trait = float(trait_bonus)
    trait_multiplier = max(0.1, 1.0 + t_trait)

    r_rel = float(relationship_bonus)
    rel_multiplier = max(0.1, 1.0 + r_rel)

    # Seeded roll bounded between -0.05 and +0.05 (deterministic ±5%)
    bounded_roll = max(-0.05, min(0.05, float(seeded_roll)))
    roll_multiplier = 1.0 + bounded_roll

    power = (
        base_points
        * attr_multiplier
        * mastery_multiplier
        * trait_multiplier
        * rel_multiplier
        * roll_multiplier
    )

    return CombatCalculationResult(
        total_power=round(power, 2),
        realm_base_points=base_points,
        attribute_multiplier=round(attr_multiplier, 4),
        mastery_multiplier=round(mastery_multiplier, 4),
        trait_multiplier=round(trait_multiplier, 4),
        relationship_multiplier=round(rel_multiplier, 4),
        seeded_roll_multiplier=round(roll_multiplier, 4),
    )
