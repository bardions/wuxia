"""Strict loader: raw pack data in, validated immutable PackManifest out."""

from __future__ import annotations

import json
import re
import string
import unicodedata
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from wuxia.domain.culture.errors import PackIntegrityError, PackValidationError
from wuxia.domain.culture.manifest import (
    LINEAGE_RULES,
    MAX_FRAGMENT_CHARS,
    MAX_LORE_CHARS,
    MAX_TENSION_FRAGMENT_CHARS,
    MAX_VOICE_SUMMARY_CHARS,
    MAX_VOICE_TONE_CHARS,
    MAX_VOICE_TONES,
    MIN_GIVEN_NAMES,
    REALIZATION_CATEGORIES,
    REQUIRED_TITLE_ROLES,
    SCHEMA_VERSION,
    TENSION_CATEGORIES,
    TENSION_PLACEHOLDERS,
    TERM_KEYS,
    TITLE_ROLES,
    TRADITION_PLACEHOLDERS,
    TRADITION_TEMPLATE_CATEGORIES,
    VALUE_AXES,
    VOICE_FORMS,
    LoreSnippet,
    NameSpec,
    PackManifest,
    PortraitSpec,
    ValueRange,
    VoiceCard,
)
from wuxia.domain.culture.version import PackVersion
from wuxia.domain.culture.voice import banned_matches

# Unknown keys are rejected so gameplay-looking fields (costs, weights, unlocks) cannot ride along.
_ALLOWED_KEYS = frozenset(
    {
        "schema_version",
        "key",
        "version",
        "display_name",
        "names",
        "titles",
        "terminology",
        "value_priors",
        "voice_card",
        "portrait",
        "lore_snippets",
        "realizations",
        "content_hash",
    }
)
_KEY = re.compile(r"^[a-z][a-z0-9_]{1,62}$")
_ID = re.compile(r"^[a-z][a-z0-9_]{0,62}$")
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
_MAX_NAME_LEN = 60
_MAX_TEXT_LEN = 120


class _Errors:
    def __init__(self) -> None:
        self.items: list[str] = []

    def add(self, path: str, message: str) -> None:
        self.items.append(f"{path}: {message}")


def _text(
    value: Any, path: str, errs: _Errors, *, max_len: int = _MAX_TEXT_LEN, allow_empty: bool = False
) -> str:
    if not isinstance(value, str):
        errs.add(path, "expected a string")
        return ""
    cleaned = unicodedata.normalize("NFC", value).strip()
    if not cleaned and not allow_empty:
        errs.add(path, "must not be empty")
    if len(cleaned) > max_len:
        errs.add(path, f"exceeds {max_len} characters")
    if any(unicodedata.category(ch).startswith("C") for ch in cleaned):
        errs.add(path, "contains control characters")
    return cleaned


def _mapping(value: Any, path: str, errs: _Errors) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        errs.add(path, "expected an object")
        return {}
    return value


def _text_list(
    value: Any, path: str, errs: _Errors, *, min_len: int = 0, max_len: int = _MAX_NAME_LEN
) -> tuple[str, ...]:
    if not isinstance(value, (list, tuple)):
        errs.add(path, "expected a list")
        return ()
    items = [_text(item, f"{path}[{i}]", errs, max_len=max_len) for i, item in enumerate(value)]
    seen: set[str] = set()
    for item in items:
        folded = item.casefold()
        if folded in seen:
            errs.add(path, f"duplicate entry {item!r}")
        seen.add(folded)
    if len(items) < min_len:
        errs.add(path, f"needs at least {min_len} entries")
    return tuple(items)


def _int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _parse(data: Mapping[str, Any]) -> PackManifest:
    errs = _Errors()
    for unknown in sorted(set(data) - _ALLOWED_KEYS):
        errs.add(str(unknown), "unknown field")

    schema_version = data.get("schema_version")
    if schema_version != SCHEMA_VERSION or not _int(schema_version):
        errs.add("schema_version", f"unsupported (expected {SCHEMA_VERSION})")

    key = _text(data.get("key"), "key", errs)
    if key and not _KEY.match(key):
        errs.add("key", "must match [a-z][a-z0-9_]{1,62}")

    version = PackVersion(0, 0, 0)
    try:
        version = PackVersion.parse(data.get("version"))  # type: ignore[arg-type]
    except PackValidationError as exc:
        errs.items.extend(exc.errors)

    display_name = _text(data.get("display_name"), "display_name", errs)

    names_raw = _mapping(data.get("names"), "names", errs)
    for extra in sorted(set(names_raw) - {"given", "lineage", "epithets", "lineage_rule"}):
        errs.add(f"names.{extra}", "unknown field")
    lineage_rule = _text(names_raw.get("lineage_rule", "none"), "names.lineage_rule", errs)
    if lineage_rule not in LINEAGE_RULES:
        errs.add("names.lineage_rule", f"must be one of {sorted(LINEAGE_RULES)}")
    names = NameSpec(
        given=_text_list(names_raw.get("given"), "names.given", errs, min_len=MIN_GIVEN_NAMES),
        lineage=_text_list(names_raw.get("lineage", []), "names.lineage", errs),
        epithets=_text_list(names_raw.get("epithets", []), "names.epithets", errs),
        lineage_rule=lineage_rule,
    )
    if lineage_rule != "none" and not names.lineage:
        errs.add("names.lineage", f"required when lineage_rule is {lineage_rule!r}")

    titles_raw = _mapping(data.get("titles"), "titles", errs)
    titles: dict[str, str] = {}
    for role, title in titles_raw.items():
        if role not in TITLE_ROLES:
            errs.add(f"titles.{role}", f"unknown role (allowed: {sorted(TITLE_ROLES)})")
            continue
        titles[role] = _text(title, f"titles.{role}", errs, max_len=_MAX_NAME_LEN)
    for role in sorted(REQUIRED_TITLE_ROLES - set(titles)):
        errs.add(f"titles.{role}", "required")

    terms_raw = _mapping(data.get("terminology", {}), "terminology", errs)
    terms: dict[str, str] = {}
    plurals: dict[str, str] = {}
    for term_key, alias in terms_raw.items():
        if term_key not in TERM_KEYS:
            errs.add(
                f"terminology.{term_key}", f"unknown canonical term (allowed: {sorted(TERM_KEYS)})"
            )
            continue
        path = f"terminology.{term_key}"
        if isinstance(alias, Mapping):
            for extra in sorted(set(alias) - {"singular", "plural"}):
                errs.add(f"{path}.{extra}", "unknown field")
            terms[term_key] = _text(
                alias.get("singular"), f"{path}.singular", errs, max_len=_MAX_NAME_LEN
            )
            if "plural" in alias:
                plurals[term_key] = _text(
                    alias["plural"], f"{path}.plural", errs, max_len=_MAX_NAME_LEN
                )
        else:
            terms[term_key] = _text(alias, path, errs, max_len=_MAX_NAME_LEN)

    priors_raw = _mapping(data.get("value_priors"), "value_priors", errs)
    priors: dict[str, ValueRange] = {}
    for axis in sorted(set(priors_raw) - set(VALUE_AXES)):
        errs.add(f"value_priors.{axis}", "unknown axis")
    for axis in VALUE_AXES:
        raw = priors_raw.get(axis)
        if raw is None:
            errs.add(f"value_priors.{axis}", "required")
            continue
        if not (isinstance(raw, (list, tuple)) and len(raw) == 2 and all(_int(v) for v in raw)):
            errs.add(f"value_priors.{axis}", "expected [low, high] integers")
            continue
        low, high = raw
        if not (0 <= low <= high <= 100):
            errs.add(f"value_priors.{axis}", "requires 0 <= low <= high <= 100")
            continue
        priors[axis] = ValueRange(low, high)

    voice_raw = _mapping(data.get("voice_card"), "voice_card", errs)
    voice_keys = {"form", "summary", "lexicon", "banned", "calendar", "tone"}
    for extra in sorted(set(voice_raw) - voice_keys):
        errs.add(f"voice_card.{extra}", "unknown field")
    form = _text(voice_raw.get("form"), "voice_card.form", errs)
    if form and form not in VOICE_FORMS:
        errs.add("voice_card.form", f"must be one of {sorted(VOICE_FORMS)}")
    voice = VoiceCard(
        form=form,
        summary=_text(
            voice_raw.get("summary"), "voice_card.summary", errs, max_len=MAX_VOICE_SUMMARY_CHARS
        ),
        lexicon=_text_list(voice_raw.get("lexicon", []), "voice_card.lexicon", errs),
        banned=_text_list(voice_raw.get("banned", []), "voice_card.banned", errs),
        calendar=_text(
            voice_raw.get("calendar", ""), "voice_card.calendar", errs, allow_empty=True
        ),
        tone=_text_list(
            voice_raw.get("tone", []), "voice_card.tone", errs, max_len=MAX_VOICE_TONE_CHARS
        ),
    )
    if len(voice.tone) > MAX_VOICE_TONES:
        errs.add("voice_card.tone", f"at most {MAX_VOICE_TONES} entries")
    overlap = {w.casefold() for w in voice.lexicon} & {w.casefold() for w in voice.banned}
    for word in sorted(overlap):
        errs.add("voice_card", f"{word!r} is both lexicon and banned")

    portrait_raw = _mapping(data.get("portrait"), "portrait", errs)
    for extra in sorted(set(portrait_raw) - {"layers", "palettes"}):
        errs.add(f"portrait.{extra}", "unknown field")
    layers = _id_lists(
        portrait_raw.get("layers"),
        "portrait.layers",
        errs,
        validator=_ID.match,
        rule="[a-z][a-z0-9_]*",
    )
    palettes = _id_lists(
        portrait_raw.get("palettes"),
        "portrait.palettes",
        errs,
        validator=_HEX.match,
        rule="#rrggbb",
    )
    palettes = tuple((name, tuple(color.lower() for color in colors)) for name, colors in palettes)

    lore_raw = data.get("lore_snippets", [])
    snippets: list[LoreSnippet] = []
    if not isinstance(lore_raw, (list, tuple)):
        errs.add("lore_snippets", "expected a list")
        lore_raw = []
    seen_ids: set[str] = set()
    banned = voice.banned
    for i, item in enumerate(lore_raw):
        path = f"lore_snippets[{i}]"
        entry = _mapping(item, path, errs)
        for extra in sorted(set(entry) - {"id", "text"}):
            errs.add(f"{path}.{extra}", "unknown field")
        snippet_id = _text(entry.get("id"), f"{path}.id", errs, max_len=63)
        if snippet_id and not _ID.match(snippet_id):
            errs.add(f"{path}.id", "must match [a-z][a-z0-9_]*")
        if snippet_id in seen_ids:
            errs.add(f"{path}.id", f"duplicate id {snippet_id!r}")
        seen_ids.add(snippet_id)
        text = _text(entry.get("text"), f"{path}.text", errs, max_len=MAX_LORE_CHARS)
        for word in banned_matches(text, banned):
            errs.add(f"{path}.text", f"contains banned term {word!r}")
        snippets.append(LoreSnippet(id=snippet_id, text=text))

    realizations = _parse_realizations(data.get("realizations", {}), banned, errs)

    if errs.items:
        raise PackValidationError(errs.items)

    manifest = PackManifest(
        key=key,
        version=version,
        display_name=display_name,
        names=names,
        titles=tuple(sorted(titles.items())),
        terminology=tuple(sorted(terms.items())),
        term_plurals=tuple(sorted(plurals.items())),
        value_priors=tuple((axis, priors[axis]) for axis in VALUE_AXES),
        voice_card=voice,
        portrait=PortraitSpec(layers=layers, palettes=palettes),
        lore_snippets=tuple(sorted(snippets, key=lambda s: s.id)),
        realizations=realizations,
    )
    declared = data.get("content_hash")
    if declared is not None and declared != manifest.content_hash:
        raise PackIntegrityError(
            f"Pack {manifest.key}@{manifest.version} content hash mismatch: "
            f"declared {declared!r}, computed {manifest.content_hash!r}"
        )
    return manifest


def _check_placeholders(text: str, category: str, path: str, errs: _Errors) -> None:
    try:
        fields = list(string.Formatter().parse(text))
    except ValueError as exc:
        errs.add(path, f"malformed placeholder syntax ({exc})")
        return
    for _, field_name, spec, conversion in fields:
        if field_name is None:
            continue
        if category in TRADITION_TEMPLATE_CATEGORIES:
            allowed = sorted(TRADITION_PLACEHOLDERS)
        elif category in TENSION_CATEGORIES:
            allowed = sorted(TENSION_PLACEHOLDERS)
        else:
            errs.add(path, "placeholders are not allowed in this category")
            continue
        if field_name not in allowed or spec or conversion:
            errs.add(path, f"placeholder {{{field_name}}} must be one of {allowed}")


def _parse_realizations(
    value: Any, banned: tuple[str, ...], errs: _Errors
) -> tuple[tuple[str, tuple[tuple[str, tuple[str, ...]], ...]], ...]:
    raw = _mapping(value, "realizations", errs)
    result: list[tuple[str, tuple[tuple[str, tuple[str, ...]], ...]]] = []
    for category in sorted(raw):
        path = f"realizations.{category}"
        if category not in REALIZATION_CATEGORIES:
            errs.add(path, f"unknown category (allowed: {sorted(REALIZATION_CATEGORIES)})")
            continue
        limit = MAX_TENSION_FRAGMENT_CHARS if category in TENSION_CATEGORIES else MAX_FRAGMENT_CHARS
        table = _mapping(raw[category], path, errs)
        entries: list[tuple[str, tuple[str, ...]]] = []
        for item_id in sorted(table):
            item_path = f"{path}.{item_id}"
            if not _ID.match(str(item_id)):
                errs.add(item_path, "id must match [a-z][a-z0-9_]*")
            texts = _text_list(table[item_id], item_path, errs, min_len=1, max_len=limit)
            for i, text in enumerate(texts):
                _check_placeholders(text, category, f"{item_path}[{i}]", errs)
                for word in banned_matches(text, banned):
                    errs.add(f"{item_path}[{i}]", f"contains banned term {word!r}")
            entries.append((str(item_id), texts))
        result.append((category, tuple(entries)))
    return tuple(result)


def _id_lists(
    value: Any, path: str, errs: _Errors, *, validator: Any, rule: str
) -> tuple[tuple[str, tuple[str, ...]], ...]:
    raw = _mapping(value, path, errs)
    if not raw:
        errs.add(path, "must define at least one entry")
    result: list[tuple[str, tuple[str, ...]]] = []
    for name in sorted(raw):
        if not _ID.match(str(name)):
            errs.add(f"{path}.{name}", "name must match [a-z][a-z0-9_]*")
        items = _text_list(raw[name], f"{path}.{name}", errs, min_len=1)
        for item in items:
            if not validator(item):
                errs.add(f"{path}.{name}", f"{item!r} must match {rule}")
        result.append((str(name), items))
    return tuple(result)


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    seen: dict[str, Any] = {}
    for key, value in pairs:
        if key in seen:
            raise PackValidationError([f"{key}: duplicate key in JSON object"])
        seen[key] = value
    return seen


class PackLoader:
    """Loads and validates packs. Loading never registers or mutates anything."""

    def load_mapping(self, data: Mapping[str, Any]) -> PackManifest:
        if not isinstance(data, Mapping):
            raise PackValidationError(["pack: expected an object"])
        return _parse(data)

    def load_json(self, text: str) -> PackManifest:
        try:
            data = json.loads(text, object_pairs_hook=_reject_duplicate_keys)
        except json.JSONDecodeError as exc:
            raise PackValidationError([f"json: {exc}"]) from exc
        return self.load_mapping(data)

    def load_file(self, path: str | Path) -> PackManifest:
        return self.load_json(Path(path).read_text(encoding="utf-8"))

    def load_directory(self, path: str | Path) -> tuple[PackManifest, ...]:
        """Load every *.json file, sorted by (key, version) so results are deterministic."""
        manifests = [self.load_file(p) for p in sorted(Path(path).glob("*.json"))]
        return tuple(sorted(manifests, key=lambda m: (m.key, m.version)))
