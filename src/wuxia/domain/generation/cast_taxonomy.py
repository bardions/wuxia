"""Simulation-owned vocabulary for founding casts: archetypes, trait ids, tension kernels.

Everything here is culture-blind. Culture packs only supply wording (realization fragments)
for these ids. Persisted casts reference these ids, so changing a table requires a new
TAXONOMY_VERSION and a new cast generation version.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

TAXONOMY_VERSION = 1

VALUE_AXES: tuple[str, ...] = (
    "mastery",
    "honor",
    "knowledge",
    "community",
    "lineage",
    "faith",
    "exploration",
    "order",
)

DESIRES: tuple[str, ...] = (
    "be_trusted_for_judgment",
    "build_lasting_home",
    "earn_recognition",
    "preserve_the_record",
    "protect_the_vulnerable",
    "master_the_craft",
)
FEARS: tuple[str, ...] = (
    "being_dismissed",
    "scattering_of_the_circle",
    "preventable_harm",
    "losing_a_friend",
    "being_seen_as_weak",
    "being_forgotten",
)
HABITS: tuple[str, ...] = (
    "counts_everyone_present",
    "checks_twice",
    "records_names",
    "takes_things_apart",
    "waits_before_speaking",
    "practices_when_watched",
)
FLAWS: tuple[str, ...] = (
    "speaks_too_late",
    "mistakes_caution_for_duty",
    "holds_grudges_quietly",
    "acts_before_asking",
    "corrects_in_public",
    "avoids_naming_conflict",
)

TRAIT_CATEGORIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("desire", DESIRES),
    ("fear", FEARS),
    ("habit", HABITS),
    ("flaw", FLAWS),
)


@dataclass(frozen=True)
class Archetype:
    id: str
    role: str  # master | elder | disciple
    stance: str
    leans: tuple[tuple[str, int], ...]
    desires: tuple[str, ...]
    fears: tuple[str, ...]
    habits: tuple[str, ...]
    flaws: tuple[str, ...]


# (id, role, stance, leans, primary desire, fear, habit, flaw) as indexes into the tables above.
_ARCHETYPE_SPECS: tuple[tuple[str, str, str, dict[str, int], tuple[int, int, int, int]], ...] = (
    (
        "bold_visionary",
        "master",
        "drive",
        {"exploration": 10, "order": -5, "honor": 5},
        (2, 2, 1, 3),
    ),
    ("careful_steward", "master", "guard", {"order": 10, "community": 8}, (1, 1, 4, 1)),
    ("exacting_archivist", "elder", "record", {"knowledge": 12, "order": 6}, (3, 2, 2, 4)),
    ("gentle_mentor", "elder", "connect", {"community": 12, "faith": 4}, (1, 1, 4, 5)),
    (
        "stern_traditionalist",
        "elder",
        "guard",
        {"order": 12, "lineage": 10, "exploration": -8},
        (3, 5, 0, 1),
    ),
    ("observant_challenger", "disciple", "challenge", {"knowledge": 6, "honor": 6}, (0, 0, 5, 0)),
    ("protective_skeptic", "disciple", "guard", {"community": 8, "order": 4}, (4, 4, 1, 1)),
    ("quiet_truth_teller", "disciple", "record", {"honor": 10, "knowledge": 6}, (3, 3, 2, 5)),
    (
        "restless_improviser",
        "disciple",
        "drive",
        {"exploration": 10, "order": -8, "mastery": 6},
        (5, 0, 3, 3),
    ),
    ("earnest_rival", "disciple", "challenge", {"mastery": 10, "honor": 6}, (5, 3, 5, 4)),
    ("steady_peacemaker", "disciple", "connect", {"community": 10, "order": 4}, (1, 1, 0, 5)),
)


def _assign_subsets(
    primaries: list[int], size: int = 4, universe: int = 6
) -> list[tuple[int, ...]]:
    """Give each archetype a distinct 4-of-6 trait set containing its primary trait.

    Distinct sets guarantee a cast can always be given non-repeating traits per category:
    any two distinct 4-subsets of six ids cover at least five ids.
    """
    used: set[tuple[int, ...]] = set()
    result: list[tuple[int, ...]] = []
    for primary in primaries:
        chosen = next(
            subset
            for subset in combinations(range(universe), size)
            if primary in subset and subset not in used
        )
        used.add(chosen)
        result.append(chosen)
    return result


def _build_archetypes() -> tuple[Archetype, ...]:
    sets = [_assign_subsets([spec[4][i] for spec in _ARCHETYPE_SPECS]) for i in range(4)]
    archetypes = []
    for index, (arch_id, role, stance, leans, _primary) in enumerate(_ARCHETYPE_SPECS):
        archetypes.append(
            Archetype(
                id=arch_id,
                role=role,
                stance=stance,
                leans=tuple(sorted(leans.items())),
                desires=tuple(DESIRES[i] for i in sets[0][index]),
                fears=tuple(FEARS[i] for i in sets[1][index]),
                habits=tuple(HABITS[i] for i in sets[2][index]),
                flaws=tuple(FLAWS[i] for i in sets[3][index]),
            )
        )
    return tuple(archetypes)


ARCHETYPES: tuple[Archetype, ...] = _build_archetypes()
ARCHETYPES_BY_ID: dict[str, Archetype] = {a.id: a for a in ARCHETYPES}
MASTER_ARCHETYPES = tuple(a.id for a in ARCHETYPES if a.role == "master")
ELDER_ARCHETYPES = tuple(a.id for a in ARCHETYPES if a.role == "elder")
DISCIPLE_ARCHETYPES = tuple(a.id for a in ARCHETYPES if a.role == "disciple")


@dataclass(frozen=True)
class TensionKernel:
    """An opening conflict between the founding elder and one disciple, watched by another."""

    id: str
    leads: tuple[str, ...]
    elders: tuple[str, ...]


# Compatibility: who may lead the conflict and which elders can plausibly face it.
TENSION_KERNELS: tuple[TensionKernel, ...] = (
    TensionKernel(
        "overlooked_detail", ("observant_challenger", "quiet_truth_teller"), ELDER_ARCHETYPES
    ),
    TensionKernel("risk_warning", ("protective_skeptic", "steady_peacemaker"), ELDER_ARCHETYPES),
    TensionKernel(
        "omitted_credit",
        ("quiet_truth_teller", "earnest_rival"),
        ("exacting_archivist", "stern_traditionalist"),
    ),
    TensionKernel(
        "unauthorized_change", ("restless_improviser", "observant_challenger"), ELDER_ARCHETYPES
    ),
    TensionKernel(
        "rivalry_slight",
        ("earnest_rival", "restless_improviser"),
        ("gentle_mentor", "stern_traditionalist"),
    ),
)
KERNELS_BY_ID: dict[str, TensionKernel] = {k.id: k for k in TENSION_KERNELS}


def friction_kind(a: Archetype, b: Archetype) -> str:
    """Total rule: any two characters have a named friction, derived from their stances."""
    first, second = sorted((a.stance, b.stance))
    return f"{first}_vs_{second}"


def required_realizations() -> dict[str, tuple[str, ...]]:
    """Realization category -> ids a culture pack must provide wording for."""
    archetype_ids = tuple(a.id for a in ARCHETYPES)
    kernel_ids = tuple(k.id for k in TENSION_KERNELS)
    return {
        "archetype_label": archetype_ids,
        "archetype_line": archetype_ids,
        "archetype_stake": archetype_ids,
        "desire": DESIRES,
        "fear": FEARS,
        "habit": HABITS,
        "flaw": FLAWS,
        "tension_scene": kernel_ids,
        "tension_tension": kernel_ids,
        "tension_question": kernel_ids,
    }
