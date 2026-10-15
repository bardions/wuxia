"""Culture-pack architecture: loading, validation, hashing, registry and version pinning."""

from __future__ import annotations

import ast
import copy
import dataclasses
import json
import sys
import unicodedata
from pathlib import Path

import pytest

from wuxia.domain.culture import (
    PackConflictError,
    PackIntegrityError,
    PackLoader,
    PackNotFoundError,
    PackPin,
    PackRegistry,
    PackValidationError,
    PackVersion,
)
from wuxia.domain.culture.manifest import VALUE_AXES

GOLDEN_HASH = "4091911175f55e0f5a0b48b7e03ec3b153bdf3a2af8267f06aa3cccab4d47fa6"
SRC_ROOT = Path(__file__).resolve().parents[3] / "src" / "wuxia"
CULTURE_DIR = SRC_ROOT / "domain" / "culture"
PACK_MODULES = ("errors", "version", "manifest", "loader", "registry", "builtin", "terms")
# The only code allowed to consume packs: generation (domain) and its application adapter.
PACK_CONSUMERS = (
    CULTURE_DIR,
    SRC_ROOT / "domain" / "generation",
    SRC_ROOT / "application" / "founding_cast.py",
    SRC_ROOT / "application" / "term_service.py",
    SRC_ROOT / "application" / "voice_service.py",
    SRC_ROOT / "application" / "arrival_presentation.py",
    SRC_ROOT / "application" / "tradition_rendering.py",
)


def pack_data(**overrides):
    data = {
        "schema_version": 1,
        "key": "iron_fjords",
        "version": "1.0.0",
        "display_name": "Iron Fjords",
        "names": {
            "given": [f"Given{i:02d}" for i in range(12)],
            "lineage": ["Stonehand", "Ravenmark"],
            "epithets": ["the Weathered"],
            "lineage_rule": "clan",
        },
        "titles": {"founder": "Chieftain", "elder": "Skald-Elder", "disciple": "Oarsworn"},
        "terminology": {"community_kind": "clan", "momentum": "Wind"},
        "value_priors": {axis: [20, 80] for axis in VALUE_AXES},
        "voice_card": {
            "form": "saga",
            "summary": "Terse, kenning-rich telling of deeds.",
            "lexicon": ["longhouse", "oath"],
            "banned": ["cultivation"],
            "calendar": "Winters since the First Landing",
        },
        "portrait": {
            "layers": {"hair": ["braid_a", "braid_b"], "garment": ["wool_a"]},
            "palettes": {"slate": ["#334455", "#AABBCC"]},
        },
        "lore_snippets": [
            {"id": "ls_drum", "text": "The longhouse drum is struck when a vow is made."},
            {"id": "ls_ash", "text": "Ash from the first hearth is kept in a carved box."},
        ],
    }
    data.update(overrides)
    return data


def load(**overrides):
    return PackLoader().load_mapping(pack_data(**overrides))


def errors_for(**overrides) -> tuple[str, ...]:
    with pytest.raises(PackValidationError) as exc:
        PackLoader().load_mapping(pack_data(**overrides))
    return exc.value.errors


# --- loading -----------------------------------------------------------------


def test_loads_all_supported_sections() -> None:
    pack = load()
    assert pack.key == "iron_fjords" and str(pack.version) == "1.0.0"
    assert pack.title_for("founder") == "Chieftain"
    assert pack.term("community_kind") == "clan" and pack.term("tradition") is None
    assert pack.value_range("honor").low == 20
    assert pack.voice_card.form == "saga"
    assert dict(pack.portrait.palettes)["slate"] == ("#334455", "#aabbcc")
    assert pack.lore("ls_drum").text.startswith("The longhouse drum")
    assert len(pack.content_hash) == 64


def test_loads_from_json_file_and_directory(tmp_path: Path) -> None:
    (tmp_path / "b.json").write_text(json.dumps(pack_data(key="zeta_pack")), encoding="utf-8")
    (tmp_path / "a.json").write_text(json.dumps(pack_data(version="1.2.0")), encoding="utf-8")
    loader = PackLoader()
    assert loader.load_file(tmp_path / "a.json").key == "iron_fjords"
    keys = [(m.key, str(m.version)) for m in loader.load_directory(tmp_path)]
    assert keys == [("iron_fjords", "1.2.0"), ("zeta_pack", "1.0.0")]


def test_loaded_pack_is_immutable_and_detached_from_source() -> None:
    source = pack_data()
    pack = PackLoader().load_mapping(source)
    source["names"]["given"].append("Mutated")
    source["titles"]["founder"] = "Changed"
    assert "Mutated" not in pack.names.given and pack.title_for("founder") == "Chieftain"
    with pytest.raises(dataclasses.FrozenInstanceError):
        pack.key = "other"  # type: ignore[misc]
    assert isinstance(pack.names.given, tuple) and isinstance(pack.titles, tuple)


# --- validation --------------------------------------------------------------


@pytest.mark.parametrize(
    "overrides, fragment",
    [
        ({"cost": 5}, "cost: unknown field"),
        ({"key": "Bad Key"}, "key:"),
        ({"version": "1.0"}, "MAJOR.MINOR.PATCH"),
        ({"schema_version": 2}, "schema_version"),
        ({"display_name": ""}, "display_name"),
        ({"titles": {"founder": "A", "elder": "B"}}, "titles.disciple: required"),
        ({"titles": {"founder": "A", "elder": "B", "disciple": "C", "king": "D"}}, "titles.king"),
        ({"terminology": {"gold_cost": "x"}}, "terminology.gold_cost"),
        (
            {"value_priors": {a: [0, 10] for a in VALUE_AXES[:-1]}},
            f"value_priors.{VALUE_AXES[-1]}: required",
        ),
        (
            {"value_priors": {**{a: [0, 10] for a in VALUE_AXES}, "mastery": [60, 10]}},
            "value_priors.mastery",
        ),
        (
            {"value_priors": {**{a: [0, 10] for a in VALUE_AXES}, "mastery": [0.5, 10]}},
            "value_priors.mastery",
        ),
        (
            {"value_priors": {**{a: [0, 10] for a in VALUE_AXES}, "bravery": [0, 10]}},
            "value_priors.bravery",
        ),
        ({"voice_card": {"form": "poem", "summary": "x"}}, "voice_card.form"),
        ({"voice_card": {"form": "saga", "summary": "x" * 1300}}, "voice_card.summary"),
        (
            {
                "voice_card": {
                    "form": "saga",
                    "summary": "x",
                    "lexicon": ["oath"],
                    "banned": ["Oath"],
                }
            },
            "both lexicon and banned",
        ),
        ({"portrait": {"layers": {"hair": ["a"]}, "palettes": {"p": ["red"]}}}, "#rrggbb"),
        ({"portrait": {"layers": {}, "palettes": {"p": ["#112233"]}}}, "portrait.layers"),
        ({"lore_snippets": [{"id": "a", "text": "x"}, {"id": "a", "text": "y"}]}, "duplicate id"),
        ({"lore_snippets": [{"id": "a", "text": "Pure cultivation."}]}, "banned term"),
        ({"lore_snippets": [{"id": "a", "text": "x" * 500}]}, "lore_snippets[0].text"),
    ],
)
def test_invalid_packs_are_rejected(overrides, fragment) -> None:
    assert any(fragment in message for message in errors_for(**overrides))


def test_name_pool_rules() -> None:
    assert any(
        "at least 10" in e for e in errors_for(names={"given": ["A", "B"], "lineage_rule": "none"})
    )
    dup = [f"N{i}" for i in range(11)] + ["n0"]
    assert any("duplicate" in e for e in errors_for(names={"given": dup, "lineage_rule": "none"}))
    no_lineage = {"given": [f"N{i}" for i in range(12)], "lineage_rule": "clan"}
    assert any("names.lineage" in e for e in errors_for(names=no_lineage))


def test_all_errors_are_reported_together() -> None:
    errs = errors_for(key="BAD", version="x", display_name="", extra_field=1)
    assert len(errs) >= 4


def test_json_duplicate_keys_and_malformed_json_rejected() -> None:
    with pytest.raises(PackValidationError, match="duplicate key"):
        PackLoader().load_json('{"key": "a", "key": "b"}')
    with pytest.raises(PackValidationError, match="json"):
        PackLoader().load_json("{not json")
    with pytest.raises(PackValidationError, match="expected an object"):
        PackLoader().load_mapping([])  # type: ignore[arg-type]


# --- hashing -----------------------------------------------------------------


def test_hash_matches_golden_value() -> None:
    assert load().content_hash == GOLDEN_HASH


def test_hash_ignores_key_order_and_unordered_sections() -> None:
    base = pack_data()
    shuffled = json.loads(json.dumps(base, sort_keys=True))
    shuffled["lore_snippets"].reverse()
    shuffled["titles"] = dict(reversed(list(shuffled["titles"].items())))
    assert PackLoader().load_mapping(shuffled).content_hash == load().content_hash


def test_hash_is_unicode_normalization_stable() -> None:
    nfc = pack_data(display_name=unicodedata.normalize("NFC", "Fjörd Lands"))
    nfd = pack_data(display_name=unicodedata.normalize("NFD", "Fjörd Lands"))
    assert (
        PackLoader().load_mapping(nfc).content_hash == PackLoader().load_mapping(nfd).content_hash
    )


@pytest.mark.parametrize(
    "mutate",
    [
        lambda d: d["names"]["given"].reverse(),
        lambda d: d["titles"].update(founder="Jarl"),
        lambda d: d.update(version="1.0.1"),
        lambda d: d["value_priors"].update(honor=[21, 80]),
        lambda d: d["lore_snippets"][0].update(text="A different line."),
        lambda d: d["portrait"]["palettes"]["slate"].append("#000000"),
    ],
)
def test_hash_changes_with_any_content_change(mutate) -> None:
    changed = copy.deepcopy(pack_data())
    mutate(changed)
    assert PackLoader().load_mapping(changed).content_hash != load().content_hash


def test_declared_hash_is_verified() -> None:
    good = load()
    assert (
        PackLoader().load_mapping(pack_data(content_hash=good.content_hash)).content_hash
        == good.content_hash
    )
    with pytest.raises(PackIntegrityError):
        PackLoader().load_mapping(pack_data(content_hash="0" * 64))


# --- versions, registry and pinning -----------------------------------------


def test_versions_order_numerically() -> None:
    assert PackVersion.parse("1.10.0") > PackVersion.parse("1.9.0")
    assert str(PackVersion.parse("2.0.3")) == "2.0.3"
    with pytest.raises(PackValidationError):
        PackVersion.parse("01.0.0")


def test_registry_registers_and_looks_up() -> None:
    registry = PackRegistry()
    pack = load()
    assert registry.register(pack) is True
    assert registry.register(load()) is False  # identical content is idempotent
    assert registry.get("iron_fjords", "1.0.0") is pack
    assert registry.keys() == ("iron_fjords",) and "iron_fjords" in registry and len(registry) == 1
    with pytest.raises(PackNotFoundError):
        registry.get("iron_fjords", "9.9.9")
    with pytest.raises(PackNotFoundError):
        registry.latest("missing")


def test_registry_rejects_changed_content_under_same_version() -> None:
    registry = PackRegistry([load()])
    with pytest.raises(PackConflictError):
        registry.register(load(display_name="Iron Fjords Reforged"))


def test_latest_uses_semantic_order() -> None:
    registry = PackRegistry([load(version="1.9.0"), load(version="1.10.0"), load(version="1.2.0")])
    assert str(registry.latest("iron_fjords").version) == "1.10.0"
    assert [str(v) for v in registry.versions("iron_fjords")] == ["1.2.0", "1.9.0", "1.10.0"]


def test_pin_resolves_to_exact_version_after_newer_release() -> None:
    registry = PackRegistry([load(version="1.0.0")])
    pin = registry.pin("iron_fjords")
    registry.register(load(version="1.1.0", display_name="Iron Fjords II"))
    assert registry.latest("iron_fjords").display_name == "Iron Fjords II"
    assert registry.resolve(pin).display_name == "Iron Fjords"
    assert registry.pin("iron_fjords", "1.1.0").version == PackVersion(1, 1, 0)


def test_pin_round_trips_and_detects_integrity_and_missing_versions() -> None:
    registry = PackRegistry([load()])
    pin = registry.pin("iron_fjords", "1.0.0")
    assert PackPin.from_dict(json.loads(json.dumps(pin.to_dict()))) == pin
    with pytest.raises(PackIntegrityError):
        registry.resolve(dataclasses.replace(pin, content_hash="f" * 64))
    with pytest.raises(PackNotFoundError):
        registry.resolve(dataclasses.replace(pin, version=PackVersion(2, 0, 0)))
    with pytest.raises(PackValidationError):
        PackPin.from_dict({"key": "x", "version": "1.0.0", "content_hash": "short"})


# --- boundary: the simulation stays culture-agnostic --------------------------


def _imports(path: Path) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module)
            found.update(f"{node.module}.{alias.name}" for alias in node.names)
    return found


def test_nothing_outside_the_culture_package_imports_the_pack_modules() -> None:
    pack_prefixes = tuple(f"wuxia.domain.culture.{m}" for m in PACK_MODULES)
    pack_names = {"PackLoader", "PackManifest", "PackRegistry", "PackPin", "PackVersion"}
    offenders = []
    for path in SRC_ROOT.rglob("*.py"):
        if any(consumer == path or consumer in path.parents for consumer in PACK_CONSUMERS):
            continue
        for name in _imports(path):
            if name.startswith(pack_prefixes) or (
                name.startswith("wuxia.domain.culture.") and name.rsplit(".", 1)[-1] in pack_names
            ):
                offenders.append(f"{path.relative_to(SRC_ROOT)} imports {name}")
    assert offenders == []


def test_pack_modules_depend_only_on_stdlib_and_each_other() -> None:
    allowed_internal = ("wuxia.domain.culture.", "wuxia.core.exceptions")
    for module in PACK_MODULES:
        for name in _imports(CULTURE_DIR / f"{module}.py"):
            root = name.split(".")[0]
            assert (
                root in sys.stdlib_module_names
                or name.startswith(allowed_internal)
                or name == "wuxia.core.exceptions"
            ), f"{module}.py imports {name}"
