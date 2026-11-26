"""
Prestige scaling and prestige-driven recruitment pool models (ALPHA-16).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from wuxia.domain.cultivation import CultivationRealmTier, get_realm_spec


class SectRenownTier(StrEnum):
    UNKNOWN = "unknown"
    LOCAL = "local"
    ESTABLISHED = "established"
    RENOWNED = "renowned"
    LEGENDARY = "legendary"


class RecruitPotentialTier(StrEnum):
    COMMON = "common"
    PROMISING = "promising"
    TALENTED = "talented"
    EXCEPTIONAL = "exceptional"
    LEGENDARY = "legendary"


@dataclass(frozen=True)
class SectRenownSpec:
    tier: SectRenownTier
    min_prestige: float
    max_prestige: float
    disciple_capacity_range: tuple[int, int]
    monthly_recruit_pool_range: tuple[int, int]
    quality_distribution: dict[RecruitPotentialTier, float]


SECT_RENOWN_LADDER: dict[SectRenownTier, SectRenownSpec] = {
    SectRenownTier.UNKNOWN: SectRenownSpec(
        tier=SectRenownTier.UNKNOWN,
        min_prestige=0.0,
        max_prestige=100.0,
        disciple_capacity_range=(3, 8),
        monthly_recruit_pool_range=(1, 2),
        quality_distribution={
            RecruitPotentialTier.COMMON: 0.85,
            RecruitPotentialTier.PROMISING: 0.15,
            RecruitPotentialTier.TALENTED: 0.0,
            RecruitPotentialTier.EXCEPTIONAL: 0.0,
            RecruitPotentialTier.LEGENDARY: 0.0,
        },
    ),
    SectRenownTier.LOCAL: SectRenownSpec(
        tier=SectRenownTier.LOCAL,
        min_prestige=101.0,
        max_prestige=500.0,
        disciple_capacity_range=(10, 20),
        monthly_recruit_pool_range=(3, 5),
        quality_distribution={
            RecruitPotentialTier.COMMON: 0.60,
            RecruitPotentialTier.PROMISING: 0.30,
            RecruitPotentialTier.TALENTED: 0.10,
            RecruitPotentialTier.EXCEPTIONAL: 0.0,
            RecruitPotentialTier.LEGENDARY: 0.0,
        },
    ),
    SectRenownTier.ESTABLISHED: SectRenownSpec(
        tier=SectRenownTier.ESTABLISHED,
        min_prestige=501.0,
        max_prestige=2500.0,
        disciple_capacity_range=(20, 40),
        monthly_recruit_pool_range=(6, 10),
        quality_distribution={
            RecruitPotentialTier.COMMON: 0.30,
            RecruitPotentialTier.PROMISING: 0.45,
            RecruitPotentialTier.TALENTED: 0.20,
            RecruitPotentialTier.EXCEPTIONAL: 0.05,
            RecruitPotentialTier.LEGENDARY: 0.0,
        },
    ),
    SectRenownTier.RENOWNED: SectRenownSpec(
        tier=SectRenownTier.RENOWNED,
        min_prestige=2501.0,
        max_prestige=10000.0,
        disciple_capacity_range=(40, 80),
        monthly_recruit_pool_range=(12, 20),
        quality_distribution={
            RecruitPotentialTier.COMMON: 0.10,
            RecruitPotentialTier.PROMISING: 0.35,
            RecruitPotentialTier.TALENTED: 0.40,
            RecruitPotentialTier.EXCEPTIONAL: 0.14,
            RecruitPotentialTier.LEGENDARY: 0.01,
        },
    ),
    SectRenownTier.LEGENDARY: SectRenownSpec(
        tier=SectRenownTier.LEGENDARY,
        min_prestige=10001.0,
        max_prestige=float("inf"),
        disciple_capacity_range=(80, 150),
        monthly_recruit_pool_range=(25, 40),
        quality_distribution={
            RecruitPotentialTier.COMMON: 0.05,
            RecruitPotentialTier.PROMISING: 0.20,
            RecruitPotentialTier.TALENTED: 0.45,
            RecruitPotentialTier.EXCEPTIONAL: 0.25,
            RecruitPotentialTier.LEGENDARY: 0.05,
        },
    ),
}


def derive_sect_renown_tier(prestige: float) -> SectRenownSpec:
    """Determine Sect Renown Tier from total accumulated sect prestige."""
    val = max(0.0, float(prestige))
    for spec in SECT_RENOWN_LADDER.values():
        if spec.min_prestige <= val <= spec.max_prestige:
            return spec
    return SECT_RENOWN_LADDER[SectRenownTier.LEGENDARY]


def calculate_breakthrough_prestige_gain(
    *,
    base_event_prestige: float,
    actor_realm: CultivationRealmTier | int | str,
    actor_role: str = "disciple",  # "disciple", "senior_disciple", "elder", "master", "legendary"
) -> float:
    """
    PrestigeGain = BasePrestige(Event) * (1 + RealmTier(Actor) / 5) * Multiplier_Status
    """
    spec = get_realm_spec(actor_realm)
    realm_tier_val = float(int(spec.tier))

    role_multipliers = {
        "disciple": 1.0,
        "novice": 1.0,
        "senior_disciple": 1.5,
        "elder": 3.0,
        "founding_elder": 3.0,
        "master": 5.0,
        "sect_master": 5.0,
        "legendary": 10.0,
    }
    status_multiplier = role_multipliers.get(actor_role.lower().strip(), 1.0)
    realm_factor = 1.0 + (realm_tier_val / 5.0)

    prestige_gain = base_event_prestige * realm_factor * status_multiplier
    return round(prestige_gain, 2)


def calculate_sect_prestige_multiplier(
    *,
    master_realm: CultivationRealmTier | int | str,
    elder_realms: list[CultivationRealmTier | int | str] | None = None,
    disciple_realms: list[CultivationRealmTier | int | str] | None = None,
) -> float:
    """
    SectPrestigeMultiplier = (
        1.0 + 0.05 * Realm_Master + 0.03 * AvgRealm_Elders + 0.01 * AvgRealm_Disciples
    )
    """
    master_spec = get_realm_spec(master_realm)
    master_tier = float(int(master_spec.tier))

    elders = elder_realms or []
    if elders:
        elder_avg = sum(float(int(get_realm_spec(r).tier)) for r in elders) / len(elders)
    else:
        elder_avg = 0.0

    disciples = disciple_realms or []
    if disciples:
        disciple_avg = sum(float(int(get_realm_spec(r).tier)) for r in disciples) / len(disciples)
    else:
        disciple_avg = 0.0

    mult = 1.0 + (0.05 * master_tier) + (0.03 * elder_avg) + (0.01 * disciple_avg)
    return round(mult, 4)
