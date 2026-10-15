"""FoundingCastComposerV2: determinism, persistence metadata and 500-cast coverage."""

from __future__ import annotations

import ast
import hashlib
import json
import uuid
from collections import Counter
from pathlib import Path

import pytest

from wuxia.domain.culture import PackLoader, PackValidationError
from wuxia.domain.culture.builtin import builtin_registry
from wuxia.domain.generation import cast_taxonomy as tax
from wuxia.domain.generation.cast_v2 import (
    GENERATION_VERSION,
    ROLES,
    STAGES,
    CastPackCoverageError,
    FoundingCastComposerV2,
    missing_realizations,
)
from wuxia.domain.generation.prng import ALGORITHM_ID

CAST_COUNT = 500
TAXONOMY_FILE = Path(tax.__file__)
FRONTEND_KEYS = (
    "role",
    "title",
    "dilemma",
    "fear",
    "ambition",
    "behavior_cue",
    "relationship_stake",
    "opening_line",
)
# Pinned fingerprint of 20 casts from wuxia@1.0.0. If this fails, persisted-cast reproducibility
# changed: bump the pack version or GENERATION_VERSION instead of editing the constant.
GOLDEN_CAST_DIGEST = "f92ec4edd584ace3ac371c69a0893c212e3ae6c2ff7434469117b51e8cb9a42d"


def synthetic_pack(*, key: str = "iron_fjords", version: str = "1.0.0", drop: str | None = None):
    realizations: dict[str, dict[str, list[str]]] = {}
    for category, ids in tax.required_realizations().items():
        if category == drop:
            continue
        table = {}
        for item_id in ids:
            if category == "tension_scene":
                table[item_id] = [
                    f"{{elder}} faces {{lead}} while {{witness}} and {{peer}} watch ({item_id})."
                ]
            elif category.startswith("tension_"):
                table[item_id] = [f"{{lead}} and {{elder}} disagree ({category} {item_id})."]
            else:
                table[item_id] = [
                    f"{category} {item_id} variant one",
                    f"{category} {item_id} variant two",
                ]
        realizations[category] = table
    return PackLoader().load_mapping(
        {
            "schema_version": 1,
            "key": key,
            "version": version,
            "display_name": "Iron Fjords",
            "names": {
                "given": [f"Skarn{i:02d}" for i in range(40)],
                "lineage": [f"Line{i}son" for i in range(8)],
                "epithets": ["the Weathered"],
                "lineage_rule": "patronymic",
            },
            "titles": {"founder": "Chieftain", "elder": "Skald-Elder", "disciple": "Oarsworn"},
            "value_priors": {axis: [10, 90] for axis in tax.VALUE_AXES},
            "voice_card": {"form": "saga", "summary": "Terse saga voice."},
            "portrait": {"layers": {"hair": ["braid_a"]}, "palettes": {"slate": ["#334455"]}},
            "realizations": realizations,
        }
    )


@pytest.fixture(scope="module", params=["wuxia", "iron_fjords"])
def pack(request):
    return builtin_registry().latest("wuxia") if request.param == "wuxia" else synthetic_pack()


@pytest.fixture(scope="module")
def casts(pack):
    composer = FoundingCastComposerV2(pack)
    return [composer.compose(uuid.UUID(int=i + 1)) for i in range(CAST_COUNT)]


# --- taxonomy and pack coverage ----------------------------------------------


def test_shipped_pack_realizes_every_simulation_owned_id() -> None:
    assert missing_realizations(builtin_registry().latest("wuxia")) == ()


def test_incomplete_pack_is_rejected_with_the_missing_ids() -> None:
    with pytest.raises(CastPackCoverageError, match="flaw.speaks_too_late"):
        FoundingCastComposerV2(synthetic_pack(drop="flaw"))


def test_archetype_trait_sets_are_distinct_per_category() -> None:
    assert len(tax.ARCHETYPES) == 11
    for attribute in ("desires", "fears", "habits", "flaws"):
        sets = [frozenset(getattr(a, attribute)) for a in tax.ARCHETYPES]
        assert all(len(s) == 4 for s in sets) and len(set(sets)) == len(sets)


def test_taxonomy_has_no_culture_dependency() -> None:
    tree = ast.parse(TAXONOMY_FILE.read_text(encoding="utf-8"))
    imported = {
        node.module if isinstance(node, ast.ImportFrom) else alias.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for alias in (node.names if isinstance(node, ast.Import) else [None])
    }
    assert not any("culture" in (name or "") for name in imported)


# --- per-cast invariants over 500 casts ---------------------------------------


def test_every_cast_has_unique_names_roles_and_persisted_metadata(pack, casts) -> None:
    composer = FoundingCastComposerV2(pack)
    for cast in casts:
        assert len(cast.members) == 5
        assert [m.order for m in cast.members] == [0, 1, 2, 3, 4]
        assert tuple(m.role for m in cast.members) == ROLES
        assert tuple(m.stage for m in cast.members) == STAGES
        names = [m.name for m in cast.members]
        assert len({n.casefold() for n in names}) == 5
        assert all(0 < len(n) <= 120 for n in names)
        for member in cast.members:
            meta = member.traits
            assert meta["cast_generation_version"] == GENERATION_VERSION == 2
            assert meta["cast_seed"] == str(cast.sect_id)
            assert meta["cast_prng"] == ALGORITHM_ID
            assert meta["culture_pack"] == composer.pin.to_dict() == cast.pack.to_dict()
            assert meta["name_parts"]["display"] == member.name
            json.dumps(meta)  # persisted as JSON


def test_every_cast_covers_all_roles_with_compatible_archetypes(casts) -> None:
    for cast in casts:
        roles = [tax.ARCHETYPES_BY_ID[m.traits["archetype"]].role for m in cast.members]
        assert roles == ["master", "elder", "disciple", "disciple", "disciple"]
        disciples = [m.traits["archetype"] for m in cast.members[2:]]
        assert len(set(disciples)) == 3
        kernel = tax.KERNELS_BY_ID[cast.kernel_id]
        assert cast.members[2].traits["archetype"] in kernel.leads
        assert cast.members[1].traits["archetype"] in kernel.elders


def test_traits_are_distinct_within_each_cast(casts) -> None:
    for cast in casts:
        for category, _ in tax.TRAIT_CATEGORIES:
            ids = [m.traits["canonical"][category] for m in cast.members]
            assert len(set(ids)) == 5, (cast.sect_id, category)


def test_value_profiles_are_complete_integers(casts) -> None:
    for cast in casts:
        for member in cast.members:
            profile = member.traits["value_profile"]
            assert tuple(profile) == tax.VALUE_AXES
            assert all(isinstance(v, int) and 0 <= v <= 100 for v in profile.values())


def test_realized_text_is_complete_and_fully_formatted(casts) -> None:
    for cast in casts:
        for member in cast.members:
            for key in FRONTEND_KEYS:
                value = member.traits[key]
                assert isinstance(value, str) and value and "{" not in value and "}" not in value
        lead = cast.members[2].traits
        names = {m.order: m.name for m in cast.members}
        for field in ("opening_scene", "opening_tension", "opening_question"):
            assert lead[field] and "{" not in lead[field]
            # Provisioning formats these again; that must be a no-op.
            assert lead[field].format(elder="x", lead="y", witness="z") == lead[field]
        assert names[1] in lead["opening_scene"] and names[2] in lead["opening_scene"]
        assert names[3] in lead["opening_scene"]
        assert lead["opening_kernel"] == cast.kernel_id
        assert all("opening_scene" not in m.traits for m in cast.members if m.order != 2)


# --- relationship tension coverage --------------------------------------------


def test_every_cast_has_a_connected_tension_graph_covering_all_members(casts) -> None:
    for cast in casts:
        assert [t.id for t in cast.tensions] == [
            "opening",
            "master_elder",
            "lead_witness",
            "lead_peer",
        ]
        assert cast.tensions[0].kind == cast.kernel_id and all(t.kind for t in cast.tensions)
        parent = list(range(5))

        def find(x: int, parent: list[int] = parent) -> int:
            while parent[x] != x:
                x = parent[x]
            return x

        for t in cast.tensions:
            parent[find(t.a)] = find(t.b)
        assert len({find(i) for i in range(5)}) == 1
        for member in cast.members:  # edges are recorded symmetrically on both people
            for edge in member.traits["tensions"]:
                partner = cast.members[edge["with"]].traits["tensions"]
                assert {"id": edge["id"], "kind": edge["kind"], "with": member.order} in partner


def test_tension_and_archetype_coverage_across_all_casts(casts) -> None:
    kernels = Counter(c.kernel_id for c in casts)
    assert set(kernels) == {k.id for k in tax.TENSION_KERNELS}
    assert min(kernels.values()) >= CAST_COUNT // 10
    seen_archetypes = {m.traits["archetype"] for c in casts for m in c.members}
    assert seen_archetypes == {a.id for a in tax.ARCHETYPES}
    leads = {c.members[2].traits["archetype"] for c in casts}
    assert leads == set(tax.DISCIPLE_ARCHETYPES)
    friction = {t.kind for c in casts for t in c.tensions if t.id != "opening"}
    assert len(friction) >= 10
    for category, ids in tax.TRAIT_CATEGORIES:
        used = {m.traits["canonical"][category] for c in casts for m in c.members}
        assert used == set(ids)


# --- no duplicates / variety --------------------------------------------------


def test_no_duplicate_casts_and_broad_variety(pack, casts) -> None:
    signatures = {tuple(m.name for m in c.members) for c in casts}
    assert len(signatures) == CAST_COUNT
    assert len({c.members[2].traits["opening_scene"] for c in casts}) >= CAST_COUNT * 0.98
    used_names = {m.name for c in casts for m in c.members}
    assert len(used_names) >= len(pack.names.given) * 0.9 or pack.names.lineage_rule != "none"
    assert (
        len({tuple(sorted(m.traits["value_profile"].items())) for c in casts for m in c.members})
        > 2400
    )


# --- determinism and pinning --------------------------------------------------


def test_composition_is_deterministic_and_seed_sensitive(pack) -> None:
    composer = FoundingCastComposerV2(pack)
    sect_id = uuid.UUID(int=424242)
    assert composer.compose(sect_id) == FoundingCastComposerV2(pack).compose(sect_id)
    assert composer.compose(sect_id) != composer.compose(uuid.UUID(int=424243))


def test_pack_version_is_part_of_the_seed() -> None:
    sect_id = uuid.UUID(int=7)
    v1 = FoundingCastComposerV2(synthetic_pack(version="1.0.0")).compose(sect_id)
    v2 = FoundingCastComposerV2(synthetic_pack(version="1.0.1")).compose(sect_id)
    assert [m.name for m in v1.members] != [m.name for m in v2.members]
    assert v2.pack.to_dict()["version"] == "1.0.1"


def test_golden_cast_fingerprint_is_stable() -> None:
    composer = FoundingCastComposerV2(builtin_registry().latest("wuxia"))
    rosters = [
        [(n, s.value, t) for n, s, t in composer.compose(uuid.UUID(int=i + 1)).to_roster()]
        for i in range(20)
    ]
    canonical = json.dumps(rosters, sort_keys=True, separators=(",", ":"))
    assert hashlib.sha256(canonical.encode("utf-8")).hexdigest() == GOLDEN_CAST_DIGEST


def test_loader_still_rejects_bad_realizations() -> None:
    data = {
        "schema_version": 1,
        "key": "bad_pack",
        "version": "1.0.0",
        "display_name": "Bad",
        "names": {"given": [f"N{i}" for i in range(12)]},
        "titles": {"founder": "A", "elder": "B", "disciple": "C"},
        "value_priors": {axis: [0, 10] for axis in tax.VALUE_AXES},
        "voice_card": {"form": "saga", "summary": "x", "banned": ["boss"]},
        "portrait": {"layers": {"hair": ["a"]}, "palettes": {"p": ["#112233"]}},
    }
    bad = {
        "unknown_category": {"x": ["text"]},
        "desire": {"be_trusted_for_judgment": ["uses {lead}"]},
        "tension_scene": {"overlooked_detail": ["{stranger} appears", "My boss arrives"]},
    }
    with pytest.raises(PackValidationError) as exc:
        PackLoader().load_mapping({**data, "realizations": bad})
    text = " ".join(exc.value.errors)
    assert "unknown category" in text and "not allowed" in text
    assert "{stranger}" in text and "banned term" in text
