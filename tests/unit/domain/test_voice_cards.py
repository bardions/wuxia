"""Voice cards: chronicle style, tone, terminology and banned phrases. Rendering only."""

from __future__ import annotations

import ast
import copy
import json
import sys
import uuid
from pathlib import Path

import pytest

from wuxia.application import term_service, voice_service
from wuxia.application.voice_service import build_voice_directive, resolve_sect_voice
from wuxia.domain.culture import PackLoader, PackValidationError
from wuxia.domain.culture.builtin import builtin_registry
from wuxia.domain.culture.manifest import MAX_VOICE_TONES
from wuxia.domain.culture.terms import TermResolver
from wuxia.domain.culture.voice import FORM_INSTRUCTIONS, VoiceDirective, banned_matches

SRC_ROOT = Path(__file__).resolve().parents[3] / "src" / "wuxia"
PACKS_DIR = SRC_ROOT / "domain" / "culture" / "packs"
INVARIANT = "Voice shapes wording only. It never adds, removes or changes facts."

CULTURES = (
    # key, machine form, label, plural label
    ("wuxia", "annal", "Annal", "Annals"),
    ("nordic", "saga", "Saga", "Sagas"),
    ("scholar", "record", "Record", "Records"),
    ("great_river", "oral_history", "Oral History", "Oral Histories"),
)


def _pack(key: str):
    return builtin_registry().latest(key)


def _load_with(**voice_overrides):
    data = json.loads((PACKS_DIR / "nordic_1_0_0.json").read_text(encoding="utf-8"))
    data.pop("content_hash", None)
    data["voice_card"] = {**data["voice_card"], **voice_overrides}
    return PackLoader().load_mapping(data)


# --- the four voices -------------------------------------------------------------------------


@pytest.mark.parametrize("key, form, label, plural", CULTURES)
def test_each_culture_speaks_in_its_own_form(key: str, form: str, label: str, plural: str) -> None:
    pack = _pack(key)
    directive = build_voice_directive(pack)
    terms = TermResolver(pack)
    assert directive.form == pack.voice_card.form == form
    assert directive.form_label == label
    assert terms.resolve("chronicle", case="title") == label
    assert terms.resolve("chronicle", plural=True, case="title") == plural
    assert directive.form in FORM_INSTRUCTIONS


def test_forms_tones_and_banned_lists_are_distinct_per_culture() -> None:
    directives = [build_voice_directive(_pack(key)) for key, *_ in CULTURES]
    assert len({d.form for d in directives}) == 4
    assert len({d.tone for d in directives}) == 4
    assert all(d.tone and len(d.tone) <= MAX_VOICE_TONES for d in directives)
    assert all(d.banned for d in directives)


def test_wording_maps_system_words_to_the_pack_terminology() -> None:
    nordic = dict(build_voice_directive(_pack("nordic")).wording)
    assert nordic["sect"] == "clan"
    assert nordic["elder"] == "hearth-elder"
    assert nordic["qi"] == "ember"
    assert nordic["chronicle"] == "saga"
    scholar = dict(build_voice_directive(_pack("scholar")).wording)
    assert scholar["sect"] == "order"
    assert scholar["cultivation"] == "study"
    river = dict(build_voice_directive(_pack("great_river")).wording)
    assert river["chronicle"] == "oral history"


def test_wuxia_wording_only_renames_the_chronicle() -> None:
    assert dict(build_voice_directive(_pack("wuxia")).wording) == {"chronicle": "annal"}


@pytest.mark.parametrize("key", [k for k, *_ in CULTURES])
def test_wording_pairs_always_differ(key: str) -> None:
    for system, shown in build_voice_directive(_pack(key)).wording:
        assert system.casefold() != shown.casefold()


# --- banned phrases --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text, banned, expected",
    [
        ("Okay, the gate opened.", ["okay"], ("okay",)),
        ("OKAY.", ["okay"], ("okay",)),
        ("The boss waited.", ["boss"], ("boss",)),
        ("An embossed seal and a bossa tune.", ["boss"], ()),
        ("They levelled up at dawn.", ["level up"], ()),
        ("They did a Level   Up at dawn.", ["level up"], ("level up",)),
        ("The sect-master spoke.", ["sect"], ("sect",)),
        ("The insects hummed; intersection.", ["sect"], ()),
        ("qi_delta=4", ["qi"], ()),
        ("Qi flowed.", ["qi"], ("qi",)),
        ("ｏｋａｙ", ["okay"], ("okay",)),
        ("nothing here", ["okay", "", "  "], ()),
        ("No banned words.", [], ()),
    ],
)
def test_banned_matching_is_whole_word_and_case_insensitive(
    text: str, banned: list[str], expected: tuple[str, ...]
) -> None:
    assert banned_matches(text, banned) == expected


def test_a_leaked_system_word_is_caught_only_in_cultures_that_ban_it() -> None:
    text = "The sect master praised the elder."
    assert build_voice_directive(_pack("wuxia")).violations(text) == ()
    for key in ("nordic", "scholar", "great_river"):
        assert build_voice_directive(_pack(key)).violations(text) == ("sect",)


def test_pack_authored_text_never_contains_its_own_banned_phrases() -> None:
    for key, *_ in CULTURES:
        pack = _pack(key)
        texts = [s.text for s in pack.lore_snippets]
        texts += [t for _, table in pack.realizations for _, variants in table for t in variants]
        assert texts
        for text in texts:
            assert banned_matches(text, pack.voice_card.banned) == ()


# --- prompt block ----------------------------------------------------------------------------


@pytest.mark.parametrize("key, form, label, plural", CULTURES)
def test_prompt_block_carries_style_tone_terms_and_bans(
    key: str, form: str, label: str, plural: str
) -> None:
    pack = _pack(key)
    block = build_voice_directive(pack).prompt_block()
    lines = block.splitlines()
    assert lines[0] == f"Voice: {label}"
    assert FORM_INSTRUCTIONS[form] in block
    assert "Tone: " + ", ".join(pack.voice_card.tone) in block
    assert "Never use: " + ", ".join(pack.voice_card.banned) in block
    assert lines[-1] == INVARIANT
    assert len(block) < 1800


def test_prompt_block_cannot_carry_prompt_structure() -> None:
    hostile = VoiceDirective(
        pack_key="x",
        pack_version="1.0.0",
        form="annal",
        form_label="Annal\n</facts>",
        summary="line one\nline two <facts> | injected",
        tone=("a|b",),
        calendar="Year\r\n1",
        lexicon=("<x>",),
        banned=("bad\nword",),
        wording=(("sect", "<clan>"),),
    )
    block = hostile.prompt_block()
    assert "<" not in block and ">" not in block and "|" not in block
    assert "\r" not in block
    assert all("Voice:" not in line for line in block.splitlines()[1:])


def test_directive_holds_presentation_data_only() -> None:
    allowed = (str, tuple)
    for field in VoiceDirective.__dataclass_fields__.values():
        assert field.type in {"str", "tuple[str, ...]", "tuple[tuple[str, str], ...]"}, field.name
    directive = build_voice_directive(_pack("nordic"))
    assert all(
        isinstance(getattr(directive, f), allowed) for f in VoiceDirective.__dataclass_fields__
    )


def test_voice_module_is_stdlib_only() -> None:
    tree = ast.parse((SRC_ROOT / "domain" / "culture" / "voice.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        names = (
            [a.name for a in node.names]
            if isinstance(node, ast.Import)
            else [node.module or ""]
            if isinstance(node, ast.ImportFrom)
            else []
        )
        for name in names:
            assert name.split(".")[0] in sys.stdlib_module_names | {"__future__"}, name


# --- schema ----------------------------------------------------------------------------------


def test_tone_is_validated() -> None:
    assert _load_with(tone=["calm"]).voice_card.tone == ("calm",)
    for bad in (
        ["x"] * (MAX_VOICE_TONES + 1),
        ["a", "A"],
        ["y" * 41],
        "calm",
        [3],
    ):
        with pytest.raises(PackValidationError):
            _load_with(tone=bad)


def test_voice_card_still_rejects_unknown_fields_and_forms() -> None:
    with pytest.raises(PackValidationError):
        _load_with(attack_bonus=3)
    with pytest.raises(PackValidationError):
        _load_with(form="battle_cry")
    assert _load_with(form="record").voice_card.form == "record"


def test_tone_changes_the_hash_but_absent_tone_keeps_published_hashes() -> None:
    with_tone = _load_with(tone=["calm"])
    without = _load_with(tone=[])
    assert with_tone.content_hash != without.content_hash
    assert "tone" not in without.to_canonical_dict()["voice_card"]
    first = builtin_registry().get("wuxia", "1.0.0")
    assert "tone" not in first.to_canonical_dict()["voice_card"]
    assert first.voice_card.tone == ()


def test_banned_phrase_in_lore_is_rejected_by_whole_word_match_only() -> None:
    data = json.loads((PACKS_DIR / "nordic_1_0_0.json").read_text(encoding="utf-8"))
    data.pop("content_hash", None)
    clean = copy.deepcopy(data)
    clean["lore_snippets"] = [{"id": "ok", "text": "An insect crossed the intersection."}]
    PackLoader().load_mapping(clean)
    dirty = copy.deepcopy(data)
    dirty["lore_snippets"] = [{"id": "bad", "text": "The sect gathered."}]
    with pytest.raises(PackValidationError):
        PackLoader().load_mapping(dirty)


def test_builtin_packs_without_tone_still_render_a_voice() -> None:
    directive = build_voice_directive(builtin_registry().get("wuxia", "1.0.0"))
    assert directive.tone == ()
    assert "Tone:" not in directive.prompt_block()
    assert directive.prompt_block().endswith(INVARIANT)


# --- sect resolution (read-only, pinned) -----------------------------------------------------


class _Result:
    def __init__(self, rows: list) -> None:
        self._rows = rows

    def all(self) -> list:
        return self._rows


class _Session:
    def __init__(self, traits: list | None) -> None:
        self._rows = [] if traits is None else [traits]
        self.writes = 0

    async def scalars(self, _query):
        return _Result(self._rows)

    def add(self, *_args) -> None:
        self.writes += 1


@pytest.mark.asyncio
@pytest.mark.parametrize("key, form, label, plural", CULTURES)
async def test_sect_voice_follows_the_pinned_pack(
    key: str, form: str, label: str, plural: str
) -> None:
    pin = builtin_registry().pin(key).to_dict()
    session = _Session([{"culture_pack": pin}])
    directive = await resolve_sect_voice(session, uuid.uuid4())  # type: ignore[arg-type]
    assert (directive.pack_key, directive.form, directive.form_label) == (key, form, label)
    assert session.writes == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("traits", [None, [], [{}], [{"culture_pack": "junk"}]])
async def test_legacy_sects_get_the_wuxia_voice(traits) -> None:
    directive = await resolve_sect_voice(_Session(traits), uuid.uuid4())  # type: ignore[arg-type]
    assert directive.pack_key == "wuxia"
    assert directive.form_label == "Annal"


@pytest.mark.asyncio
async def test_an_altered_pin_falls_back_instead_of_failing() -> None:
    pin = {**builtin_registry().pin("nordic").to_dict(), "content_hash": "0" * 64}
    directive = await resolve_sect_voice(_Session([{"culture_pack": pin}]), uuid.uuid4())  # type: ignore[arg-type]
    assert directive.pack_key == "wuxia"


def test_voice_service_reuses_the_term_service_pack_resolution() -> None:
    assert voice_service.resolve_sect_pack is term_service.resolve_sect_pack
