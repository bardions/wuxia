"""
Tests for the 26-realm cultivation ladder and deterministic combat power calculations (ALPHA-15).
"""
import pytest

from wuxia.domain.cultivation import (
    CULTIVATION_REALM_LADDER,
    CombatCalculationResult,
    CultivationRealmCategory,
    CultivationRealmTier,
    calculate_combat_power,
    get_realm_spec,
)


def test_cultivation_realm_ladder_completeness():
    assert len(CULTIVATION_REALM_LADDER) == 26
    for tier in range(26):
        enum_tier = CultivationRealmTier(tier)
        assert enum_tier in CULTIVATION_REALM_LADDER
        spec = CULTIVATION_REALM_LADDER[enum_tier]
        assert spec.tier == enum_tier
        assert spec.name
        assert spec.combat_base_points > 0
        assert spec.breakthrough_prestige_base > 0


def test_get_realm_spec_lookups():
    # By Enum
    spec_mortal = get_realm_spec(CultivationRealmTier.MORTAL)
    assert spec_mortal.name == "Mortal"
    assert spec_mortal.combat_base_points == 10.0

    # By Integer
    spec_foundation = get_realm_spec(4)
    assert spec_foundation.name == "Foundation Establishment"
    assert spec_foundation.tier == CultivationRealmTier.FOUNDATION_ESTABLISHMENT

    # By Name string
    spec_golden_core = get_realm_spec("golden core")
    assert spec_golden_core.tier == CultivationRealmTier.GOLDEN_CORE

    # By Legacy alias
    spec_legacy = get_realm_spec("qi_condensation")
    assert spec_legacy.tier == CultivationRealmTier.QI_CONDENSATION


def test_calculate_combat_power_deterministic_formula():
    # Base Mortal with no attributes or bonuses
    result = calculate_combat_power(realm=CultivationRealmTier.MORTAL)
    assert isinstance(result, CombatCalculationResult)
    assert result.total_power == 10.0
    assert result.realm_base_points == 10.0
    assert result.attribute_multiplier == 1.0
    assert result.mastery_multiplier == 1.0
    assert result.trait_multiplier == 1.0
    assert result.relationship_multiplier == 1.0
    assert result.seeded_roll_multiplier == 1.0

    # Foundation Establishment with attributes and weapon mastery
    # RealmBase = 200 pts
    # attributes: str=20, agi=30 -> sum = 50 -> attr_multiplier = 1.0 + 0.5 = 1.5
    # weapon_mastery = 0.1, elem_mastery = 0.05 -> mastery_multiplier = 1.0 + 0.15 = 1.15
    # trait_bonus = 0.1 -> trait_multiplier = 1.1
    # relationship_bonus = 0.15 (e.g. mentor bonus) -> rel_multiplier = 1.15
    # seeded_roll = +0.02 -> roll_multiplier = 1.02
    # Expected power = 200 * 1.5 * 1.15 * 1.1 * 1.15 * 1.02 = 445.149 -> 445.15
    res = calculate_combat_power(
        realm=CultivationRealmTier.FOUNDATION_ESTABLISHMENT,
        attributes={"strength": 20.0, "agility": 30.0},
        weapon_mastery_level=0.1,
        element_mastery_level=0.05,
        trait_bonus=0.1,
        relationship_bonus=0.15,
        seeded_roll=0.02,
    )
    assert res.realm_base_points == 200.0
    assert res.attribute_multiplier == 1.5
    assert res.mastery_multiplier == 1.15
    assert res.trait_multiplier == 1.1
    assert res.relationship_multiplier == 1.15
    assert res.seeded_roll_multiplier == 1.02
    assert res.total_power == 445.15


def test_calculate_combat_power_roll_clamping():
    # Verify roll is bounded to [-0.05, +0.05]
    res_high = calculate_combat_power(realm=CultivationRealmTier.MORTAL, seeded_roll=0.50)
    assert res_high.seeded_roll_multiplier == 1.05

    res_low = calculate_combat_power(realm=CultivationRealmTier.MORTAL, seeded_roll=-0.50)
    assert res_low.seeded_roll_multiplier == 0.95
