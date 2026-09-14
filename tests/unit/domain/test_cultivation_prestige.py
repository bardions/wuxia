"""
Unit tests for cultivation prestige scaling and recruitment tier models (ALPHA-16).
"""
import pytest

from wuxia.domain.cultivation import CultivationRealmTier
from wuxia.domain.cultivation.prestige import (
    RecruitPotentialTier,
    SectRenownTier,
    calculate_breakthrough_prestige_gain,
    calculate_sect_prestige_multiplier,
    derive_sect_renown_tier,
)


def test_derive_sect_renown_tier():
    assert derive_sect_renown_tier(50.0).tier == SectRenownTier.UNKNOWN
    assert derive_sect_renown_tier(100.0).tier == SectRenownTier.UNKNOWN
    assert derive_sect_renown_tier(250.0).tier == SectRenownTier.LOCAL
    assert derive_sect_renown_tier(1200.0).tier == SectRenownTier.ESTABLISHED
    assert derive_sect_renown_tier(5000.0).tier == SectRenownTier.RENOWNED
    assert derive_sect_renown_tier(25000.0).tier == SectRenownTier.LEGENDARY


def test_calculate_breakthrough_prestige_gain():
    # Novice disciple breakthrough at Qi Condensation (Tier 3) with base 15 prestige:
    # Realm factor = 1 + 3/5 = 1.6, Status mult = 1.0 -> 15 * 1.6 = 24.0
    gain_disciple = calculate_breakthrough_prestige_gain(
        base_event_prestige=15.0,
        actor_realm=CultivationRealmTier.QI_CONDENSATION,
        actor_role="disciple",
    )
    assert gain_disciple == 24.0

    # Sect Master breakthrough at Foundation Establishment (Tier 4) with base 40 prestige:
    # Realm factor = 1 + 4/5 = 1.8, Status mult = 5.0 -> 40 * 1.8 * 5 = 360.0
    gain_master = calculate_breakthrough_prestige_gain(
        base_event_prestige=40.0,
        actor_realm=CultivationRealmTier.FOUNDATION_ESTABLISHMENT,
        actor_role="sect_master",
    )
    assert gain_master == 360.0


def test_calculate_sect_prestige_multiplier():
    # Master = Foundation (Tier 4), 1 Elder = Foundation (Tier 4), 3 Disciples = Qi Condensation (Tier 3)
    # Mult = 1.0 + (0.05 * 4) + (0.03 * 4) + (0.01 * 3) = 1.0 + 0.20 + 0.12 + 0.03 = 1.35
    mult = calculate_sect_prestige_multiplier(
        master_realm=CultivationRealmTier.FOUNDATION_ESTABLISHMENT,
        elder_realms=[CultivationRealmTier.FOUNDATION_ESTABLISHMENT],
        disciple_realms=[
            CultivationRealmTier.QI_CONDENSATION,
            CultivationRealmTier.QI_CONDENSATION,
            CultivationRealmTier.QI_CONDENSATION,
        ],
    )
    assert mult == 1.35
