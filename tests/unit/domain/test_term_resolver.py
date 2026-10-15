"""TermResolver: per-culture examples, fallbacks, templates, pinning and the UI-only boundary."""

from __future__ import annotations

import pytest

from wuxia.domain.culture import PackLoader, PackValidationError
from wuxia.domain.culture.builtin import builtin_registry
from wuxia.domain.culture.manifest import TERM_KEYS
from wuxia.domain.culture.terms import (
    NEUTRAL_TERMS,
    TermResolver,
    UnknownTermError,
    apply_case,
    pluralize,
)

# key -> (singular, plural, title-case singular). Mirrored in the frontend spec.
EXAMPLES = {
    "wuxia": {
        "community_kind": ("sect", "sects", "Sect"),
        "community_member": ("disciple", "disciples", "Disciple"),
        "founder": ("sect master", "sect masters", "Sect Master"),
        "founding_elder": ("founding elder", "founding elders", "Founding Elder"),
        "elder": ("elder", "elders", "Elder"),
        "practitioner": ("cultivator", "cultivators", "Cultivator"),
        "momentum": ("momentum", "momentum", "Momentum"),
        "qi": ("qi", "qi", "Qi"),
        "cultivation": ("cultivation", "cultivation", "Cultivation"),
    },
    "nordic": {
        "community_kind": ("clan", "clans", "Clan"),
        "community_member": ("clan member", "clan members", "Clan Member"),
        "founder": ("chieftain", "chieftains", "Chieftain"),
        "founding_elder": ("law-speaker", "law-speakers", "Law-Speaker"),
        "elder": ("hearth-elder", "hearth-elders", "Hearth-Elder"),
        "practitioner": ("raider", "raiders", "Raider"),
        "momentum": ("wind", "wind", "Wind"),
        "qi": ("ember", "ember", "Ember"),
        "cultivation": ("forging", "forging", "Forging"),
    },
    "scholar": {
        "community_kind": ("order", "orders", "Order"),
        "community_member": ("fellow", "fellows", "Fellow"),
        "founder": ("magister", "magistri", "Magister"),
        "founding_elder": ("founding prior", "founding priors", "Founding Prior"),
        "elder": ("prior", "priors", "Prior"),
        "practitioner": ("scholar", "scholars", "Scholar"),
        "momentum": ("diligence", "diligence", "Diligence"),
        "qi": ("grace", "grace", "Grace"),
        "cultivation": ("study", "study", "Study"),
    },
    "great_river": {
        "community_kind": ("lineage", "lineages", "Lineage"),
        "community_member": ("kinsperson", "kin", "Kinsperson"),
        "founder": ("lineage head", "lineage heads", "Lineage Head"),
        "founding_elder": ("first elder", "first elders", "First Elder"),
        "elder": ("elder", "elders", "Elder"),
        "practitioner": ("keeper", "keepers", "Keeper"),
        "momentum": ("current", "current", "Current"),
        "qi": ("flow", "flow", "Flow"),
        "cultivation": ("tending", "tending", "Tending"),
    },
}


def resolver(key: str) -> TermResolver:
    return TermResolver(builtin_registry().latest(key))


@pytest.mark.parametrize("culture", sorted(EXAMPLES))
def test_examples_for_every_culture(culture: str) -> None:
    terms = resolver(culture)
    for key, (singular, plural, title) in EXAMPLES[culture].items():
        assert terms.resolve(key) == singular, (culture, key)
        assert terms.resolve(key, plural=True) == plural, (culture, key)
        assert terms.resolve(key, case="title") == title, (culture, key)


@pytest.mark.parametrize("culture", sorted(EXAMPLES))
def test_every_canonical_term_resolves_to_non_empty_text(culture: str) -> None:
    table = resolver(culture).table()
    assert set(table) == set(TERM_KEYS)
    assert all(forms["singular"] and forms["plural"] for forms in table.values())


def test_each_culture_names_the_community_differently() -> None:
    kinds = {c: resolver(c).resolve("community_kind") for c in EXAMPLES}
    assert kinds == {
        "wuxia": "sect",
        "nordic": "clan",
        "scholar": "order",
        "great_river": "lineage",
    }


def test_wuxia_pack_reproduces_todays_wording() -> None:
    """Default rendering must not change what existing players see."""
    terms = resolver("wuxia")
    assert terms.resolve("founder", case="title") == "Sect Master"
    assert terms.resolve("founding_elder", case="title") == "Founding Elder"
    assert terms.resolve("disciple", case="title") == "Disciple"
    assert terms.resolve("practitioner", case="title") == "Cultivator"


# --- templates -----------------------------------------------------------------


@pytest.mark.parametrize(
    "culture, expected",
    [
        ("wuxia", "People of the Sect: 3 disciples, led by a Sect Master"),
        ("nordic", "People of the Clan: 3 oathsworn, led by a Chieftain"),
        ("scholar", "People of the Order: 3 novices, led by a Magister"),
        ("great_river", "People of the Lineage: 3 apprentices, led by a Lineage Head"),
    ],
)
def test_templates_render_ui_copy_per_culture(culture: str, expected: str) -> None:
    copy = "People of the {community_kind:title}: 3 {disciple:plural}, led by a {founder:title}"
    assert resolver(culture).format(copy) == expected


def test_template_errors_are_explicit() -> None:
    terms = resolver("nordic")
    assert terms.format("no placeholders {") == "no placeholders {"
    assert terms.format("{community_kind:sentence}") == "Clan"
    with pytest.raises(UnknownTermError, match="stranger"):
        terms.format("{stranger}")
    with pytest.raises(UnknownTermError, match="shout"):
        terms.format("{elder:shout}")
    with pytest.raises(UnknownTermError):
        terms.resolve("elder", case="loud")  # type: ignore[arg-type]


# --- fallbacks, helpers and pinning -------------------------------------------


def test_without_a_pack_the_neutral_vocabulary_is_used() -> None:
    terms = TermResolver()
    assert terms.pack_key is None
    assert terms.resolve("community_kind") == NEUTRAL_TERMS["community_kind"] == "community"
    assert terms.resolve("community_kind", plural=True) == "communities"
    assert terms.resolve("qi") == "reserve"


def test_pluralize_and_case_rules() -> None:
    assert pluralize("party") == "parties" and pluralize("day") == "days"
    assert pluralize("bench") == "benches" and pluralize("box") == "boxes"
    assert (
        pluralize("sect master") == "sect masters" and pluralize("hearth-elder") == "hearth-elders"
    )
    assert apply_case("hearth-elder", "title") == "Hearth-Elder"
    assert apply_case("sect master", "sentence") == "Sect master"
    assert apply_case("", "title") == ""


def test_pin_resolves_the_pinned_version_not_the_latest() -> None:
    registry = builtin_registry()
    old = TermResolver.for_pin(registry, registry.pin("wuxia", "1.0.0"))
    new = TermResolver.for_pin(registry, registry.pin("wuxia"))
    assert (old.pack_version, new.pack_version) == ("1.0.0", "1.1.0")
    assert old.resolve("community_kind") == new.resolve("community_kind") == "sect"
    assert old.resolve("qi") == "reserve"  # 1.0.0 predates the term; neutral fallback
    assert new.resolve("qi") == "qi"


def test_unknown_term_key_is_rejected() -> None:
    with pytest.raises(UnknownTermError):
        resolver("wuxia").resolve("sect")


# --- manifest support for plural overrides ------------------------------------


def _pack(terminology: dict) -> dict:
    return {
        "schema_version": 1,
        "key": "term_pack",
        "version": "1.0.0",
        "display_name": "Terms",
        "names": {"given": [f"N{i}" for i in range(12)]},
        "titles": {"founder": "A", "elder": "B", "disciple": "C"},
        "terminology": terminology,
        "value_priors": {
            a: [0, 10]
            for a in (
                "mastery",
                "honor",
                "knowledge",
                "community",
                "lineage",
                "faith",
                "exploration",
                "order",
            )
        },
        "voice_card": {"form": "saga", "summary": "x"},
        "portrait": {"layers": {"hair": ["a"]}, "palettes": {"p": ["#112233"]}},
    }


def test_plural_overrides_are_hashed_only_when_present() -> None:
    loader = PackLoader()
    plain = loader.load_mapping(_pack({"elder": "elder"}))
    with_plural = loader.load_mapping(_pack({"elder": {"singular": "elder", "plural": "elders"}}))
    assert plain.term_plural("elder") is None and with_plural.term_plural("elder") == "elders"
    assert plain.content_hash != with_plural.content_hash
    assert (
        loader.load_mapping(_pack({"elder": {"singular": "elder"}})).content_hash
        == plain.content_hash
    )


def test_terminology_validation() -> None:
    loader = PackLoader()
    for terminology, fragment in [
        ({"sect": "sect"}, "unknown canonical term"),
        ({"elder": {"singular": "elder", "gender": "x"}}, "elder.gender"),
        ({"elder": {"plural": "elders"}}, "elder.singular"),
        ({"elder": ""}, "must not be empty"),
    ]:
        with pytest.raises(PackValidationError) as exc:
            loader.load_mapping(_pack(terminology))
        assert fragment in " ".join(exc.value.errors)
