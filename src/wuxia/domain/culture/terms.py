"""Terminology resolution for the presentation boundary.

Canonical term keys are stable identifiers. A culture pack supplies the display words for them
(sect / clan / order / lineage ...). Resolution happens only when text is rendered for a player:
the database, events and business logic keep their existing names (`sect`, `qi`, ...).
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

from wuxia.domain.culture.errors import PackError
from wuxia.domain.culture.manifest import TERM_KEYS, PackManifest
from wuxia.domain.culture.registry import PackRegistry
from wuxia.domain.culture.version import PackPin

TermCase = Literal["lower", "sentence", "title"]
_CASES = ("lower", "sentence", "title")

# Culture-neutral fallback, used when a pack does not alias a term.
NEUTRAL_TERMS: Mapping[str, str] = {
    "community_kind": "community",
    "community_member": "member",
    "founder": "founder",
    "founding_elder": "founding elder",
    "elder": "elder",
    "disciple": "apprentice",
    "practitioner": "practitioner",
    "momentum": "momentum",
    "qi": "reserve",
    "cultivation": "practice",
    "training": "training",
    "breakthrough": "breakthrough",
    "chronicle": "chronicle",
    "tradition": "tradition",
}

# Mass nouns keep their singular form unless a pack authors an explicit plural.
_UNCOUNTABLE = frozenset({"momentum", "qi", "cultivation", "training"})
_PLACEHOLDER = re.compile(r"\{([a-z_]+)(?::([a-z,]+))?\}")
_TITLE = re.compile(r"(^|[\s\-])(\S)")


class UnknownTermError(PackError):
    """A canonical term key or template modifier is not recognised."""


@dataclass(frozen=True)
class TermForms:
    singular: str
    plural: str


def pluralize(phrase: str) -> str:
    """Regular English plural of the last word; irregular terms need an authored plural."""
    head, sep, word = phrase.rpartition(" ")
    lower = word.lower()
    if lower.endswith(("s", "x", "z", "ch", "sh")):
        word += "es"
    elif lower.endswith("y") and len(lower) > 1 and lower[-2] not in "aeiou":
        word = word[:-1] + "ies"
    else:
        word += "s"
    return f"{head}{sep}{word}"


def apply_case(text: str, case: TermCase) -> str:
    if case == "lower":
        return text
    if case == "sentence":
        return text[:1].upper() + text[1:]
    if case == "title":
        return _TITLE.sub(lambda m: m.group(1) + m.group(2).upper(), text)
    raise UnknownTermError(f"Unknown case {case!r}; expected one of {_CASES}")


class TermResolver:
    """Resolves canonical term keys to a pack's display words. Pure and immutable."""

    def __init__(self, pack: PackManifest | None = None) -> None:
        self._pack = pack
        self._forms: dict[str, TermForms] = {}
        for key in sorted(TERM_KEYS):
            singular = (pack.term(key) if pack else None) or NEUTRAL_TERMS[key]
            explicit = pack.term_plural(key) if pack else None
            plural = explicit or (singular if key in _UNCOUNTABLE else pluralize(singular))
            self._forms[key] = TermForms(singular, plural)

    @classmethod
    def for_pin(cls, registry: PackRegistry, pin: PackPin) -> TermResolver:
        """Resolve exactly the pinned pack version (verifies its content hash)."""
        return cls(registry.resolve(pin))

    @property
    def pack_key(self) -> str | None:
        return self._pack.key if self._pack else None

    @property
    def pack_version(self) -> str | None:
        return str(self._pack.version) if self._pack else None

    def forms(self, key: str) -> TermForms:
        try:
            return self._forms[key]
        except KeyError:
            raise UnknownTermError(f"Unknown term key {key!r}") from None

    def resolve(self, key: str, *, plural: bool = False, case: TermCase = "lower") -> str:
        forms = self.forms(key)
        return apply_case(forms.plural if plural else forms.singular, case)

    def table(self) -> dict[str, dict[str, str]]:
        """Serializable form for the API: every canonical key with singular and plural."""
        return {
            key: {"singular": forms.singular, "plural": forms.plural}
            for key, forms in sorted(self._forms.items())
        }

    def format(self, template: str) -> str:
        """Fill `{key}`, `{key:plural}`, `{key:title}` or `{key:title,plural}` in UI copy."""

        def replace(match: re.Match[str]) -> str:
            modifiers = set(match.group(2).split(",")) if match.group(2) else set()
            unknown = modifiers - {"plural", "sentence", "title"}
            if unknown:
                raise UnknownTermError(f"Unknown modifier(s) {sorted(unknown)} in {match.group(0)}")
            case: TermCase = (
                "title"
                if "title" in modifiers
                else "sentence"
                if "sentence" in modifiers
                else "lower"
            )
            return self.resolve(match.group(1), plural="plural" in modifiers, case=case)

        return _PLACEHOLDER.sub(replace, template)
