"""Immutable, content-hashed culture pack manifest.

Packs are data for generation and presentation. They carry no costs, probabilities,
thresholds or unlock rules, and the simulation never reads a pack key.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any

from wuxia.domain.culture.version import PackVersion

SCHEMA_VERSION = 1

# Shared value axes. Packs give priors over these; characters persist the drawn vectors.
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
TITLE_ROLES: frozenset[str] = frozenset(
    {"founder", "elder", "disciple", "envoy", "merchant", "traveler", "guest"}
)
REQUIRED_TITLE_ROLES: frozenset[str] = frozenset({"founder", "elder", "disciple"})
TERM_KEYS: frozenset[str] = frozenset(
    {
        "community_kind",
        "community_member",
        "founder",
        "founding_elder",
        "elder",
        "disciple",
        "practitioner",
        "momentum",
        "qi",
        "cultivation",
        "training",
        "breakthrough",
        "chronicle",
        "tradition",
    }
)
LINEAGE_RULES: frozenset[str] = frozenset({"none", "patronymic", "clan", "family"})
VOICE_FORMS: frozenset[str] = frozenset(
    {"annal", "chronicle", "saga", "record", "oral_history", "court_record"}
)

# Realization fragments: category -> simulation-owned id -> culture-flavored text variants.
REALIZATION_CATEGORIES: frozenset[str] = frozenset(
    {
        "archetype_label",
        "archetype_line",
        "archetype_stake",
        "desire",
        "fear",
        "habit",
        "flaw",
        "tension_scene",
        "tension_tension",
        "tension_question",
        "tradition_theme",
        "tradition_practice",
        "tradition_occasion",
        "tradition_name",
        "tradition_line",
    }
)
TRADITION_TEMPLATE_CATEGORIES: frozenset[str] = frozenset({"tradition_name", "tradition_line"})
TRADITION_PLACEHOLDERS: frozenset[str] = frozenset({"theme", "practice", "occasion"})
TENSION_CATEGORIES: frozenset[str] = frozenset(
    {"tension_scene", "tension_tension", "tension_question"}
)
TENSION_PLACEHOLDERS: frozenset[str] = frozenset({"elder", "lead", "witness", "peer"})
MAX_FRAGMENT_CHARS = 240
MAX_TENSION_FRAGMENT_CHARS = 400

MIN_GIVEN_NAMES = 10
MAX_VOICE_SUMMARY_CHARS = 1200
MAX_VOICE_TONES = 6
MAX_VOICE_TONE_CHARS = 40
MAX_LORE_CHARS = 400

RealizationTable = tuple[tuple[str, tuple[tuple[str, tuple[str, ...]], ...]], ...]


@dataclass(frozen=True)
class NameSpec:
    given: tuple[str, ...]
    lineage: tuple[str, ...]
    epithets: tuple[str, ...]
    lineage_rule: str


@dataclass(frozen=True)
class ValueRange:
    low: int
    high: int


@dataclass(frozen=True)
class VoiceCard:
    form: str
    summary: str
    lexicon: tuple[str, ...]
    banned: tuple[str, ...]
    calendar: str
    tone: tuple[str, ...] = ()


@dataclass(frozen=True)
class PortraitSpec:
    layers: tuple[tuple[str, tuple[str, ...]], ...]
    palettes: tuple[tuple[str, tuple[str, ...]], ...]


@dataclass(frozen=True)
class LoreSnippet:
    id: str
    text: str


@dataclass(frozen=True)
class PackManifest:
    key: str
    version: PackVersion
    display_name: str
    names: NameSpec
    titles: tuple[tuple[str, str], ...]
    terminology: tuple[tuple[str, str], ...]
    value_priors: tuple[tuple[str, ValueRange], ...]
    voice_card: VoiceCard
    portrait: PortraitSpec
    lore_snippets: tuple[LoreSnippet, ...]
    realizations: RealizationTable = ()
    term_plurals: tuple[tuple[str, str], ...] = ()
    schema_version: int = SCHEMA_VERSION
    content_hash: str = field(init=False, compare=False, repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "content_hash", _hash_canonical(self.to_canonical_dict()))

    def title_for(self, role: str) -> str | None:
        return dict(self.titles).get(role)

    def term(self, key: str) -> str | None:
        """Display alias for a canonical term; None means the caller uses its default."""
        return dict(self.terminology).get(key)

    def term_plural(self, key: str) -> str | None:
        """Explicit plural override, if the pack authored one."""
        return dict(self.term_plurals).get(key)

    def value_range(self, axis: str) -> ValueRange:
        return dict(self.value_priors)[axis]

    def lore(self, snippet_id: str) -> LoreSnippet | None:
        return next((snippet for snippet in self.lore_snippets if snippet.id == snippet_id), None)

    def realization(self, category: str, item_id: str) -> tuple[str, ...]:
        """Authored text variants for one simulation-owned id; empty when the pack has none."""
        return dict(dict(self.realizations).get(category, ())).get(item_id, ())

    def realization_ids(self, category: str) -> tuple[str, ...]:
        return tuple(item_id for item_id, _ in dict(self.realizations).get(category, ()))

    def to_canonical_dict(self) -> dict[str, Any]:
        """Order-independent form used for hashing and storage. Name pools keep authored order."""
        canonical: dict[str, Any] = {
            "schema_version": self.schema_version,
            "key": self.key,
            "version": str(self.version),
            "display_name": self.display_name,
            "names": {
                "given": list(self.names.given),
                "lineage": list(self.names.lineage),
                "epithets": list(self.names.epithets),
                "lineage_rule": self.names.lineage_rule,
            },
            "titles": dict(self.titles),
            "terminology": dict(self.terminology),
            "value_priors": {axis: [rng.low, rng.high] for axis, rng in self.value_priors},
            "voice_card": {
                "form": self.voice_card.form,
                "summary": self.voice_card.summary,
                "lexicon": list(self.voice_card.lexicon),
                "banned": list(self.voice_card.banned),
                "calendar": self.voice_card.calendar,
            },
            "portrait": {
                "layers": {name: list(ids) for name, ids in self.portrait.layers},
                "palettes": {name: list(colors) for name, colors in self.portrait.palettes},
            },
            "lore_snippets": [{"id": s.id, "text": s.text} for s in self.lore_snippets],
        }
        # Omitted when empty so packs authored before this section keep their content hash.
        if self.voice_card.tone:
            canonical["voice_card"]["tone"] = list(self.voice_card.tone)
        if self.term_plurals:
            canonical["terminology_plurals"] = dict(self.term_plurals)
        if self.realizations:
            canonical["realizations"] = {
                category: {item_id: list(texts) for item_id, texts in table}
                for category, table in self.realizations
            }
        return canonical


def _hash_canonical(canonical: dict[str, Any]) -> str:
    payload = json.dumps(canonical, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
