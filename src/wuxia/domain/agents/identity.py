"""Structured character identity. Names are data about a person, never a source of role or rank.

`Agent.name` and the `agents.name` column stay as the formal display string for compatibility;
`CharacterIdentity` is the record behind it. Roles live in the agent's trait document
(`role`, `founding_order`) and in relationships, never in anything defined here.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

IDENTITY_SCHEMA_VERSION = 1
MAX_PART_CHARS = 80
MAX_FORM_CHARS = 200


class IdentityError(ValueError):
    pass


class NameOrder(StrEnum):
    GIVEN_FIRST = "given_first"
    LINEAGE_FIRST = "lineage_first"


class IdentitySource(StrEnum):
    COMPOSED = "composed"
    LEGACY_NAME = "legacy_name"  # one string we could not split


def _clean(
    value: object, field: str, *, required: bool = False, limit: int = MAX_PART_CHARS
) -> str | None:
    if value is None:
        text = ""
    elif isinstance(value, str):
        text = " ".join(unicodedata.normalize("NFC", value).split())
    else:
        raise IdentityError(f"{field} must be a string")
    if any(unicodedata.category(ch).startswith("C") for ch in text):
        raise IdentityError(f"{field} contains control characters")
    if len(text) > limit:
        raise IdentityError(f"{field} exceeds {limit} characters")
    if not text:
        if required:
            raise IdentityError(f"{field} is required")
        return None
    return text


@dataclass(frozen=True)
class DisplayForms:
    formal: str
    casual: str
    title_form: str

    def __post_init__(self) -> None:
        for field in ("formal", "casual", "title_form"):
            value = getattr(self, field)
            if _clean(value, field, required=True, limit=MAX_FORM_CHARS) != value:
                raise IdentityError(f"display_forms.{field} must be normalized text")

    def to_dict(self) -> dict[str, str]:
        return {"formal": self.formal, "casual": self.casual, "title_form": self.title_form}


@dataclass(frozen=True)
class CharacterIdentity:
    given_name: str
    lineage_name: str | None
    courtesy_name: str | None
    epithet: str | None
    display_forms: DisplayForms
    source: IdentitySource = IdentitySource.COMPOSED
    schema_version: int = IDENTITY_SCHEMA_VERSION

    def __post_init__(self) -> None:
        for field, required in (
            ("given_name", True),
            ("lineage_name", False),
            ("courtesy_name", False),
            ("epithet", False),
        ):
            value = getattr(self, field)
            if _clean(value, field, required=required) != value:
                raise IdentityError(f"{field} must be normalized text or None")
        if self.schema_version != IDENTITY_SCHEMA_VERSION:
            raise IdentityError(f"unsupported identity schema version {self.schema_version}")

    @property
    def formal(self) -> str:
        return self.display_forms.formal

    @classmethod
    def compose(
        cls,
        *,
        given_name: str,
        lineage_name: str | None = None,
        courtesy_name: str | None = None,
        epithet: str | None = None,
        title: str | None = None,
        order: NameOrder = NameOrder.GIVEN_FIRST,
    ) -> CharacterIdentity:
        """Casual form prefers the courtesy name; the epithet is kept apart from every form."""
        given = _clean(given_name, "given_name", required=True)
        lineage = _clean(lineage_name, "lineage_name")
        courtesy = _clean(courtesy_name, "courtesy_name")
        epithet_text = _clean(epithet, "epithet")
        title_text = _clean(title, "title")
        assert given is not None
        parts = (lineage, given) if order is NameOrder.LINEAGE_FIRST else (given, lineage)
        formal = " ".join(part for part in parts if part)
        forms = DisplayForms(
            formal=formal,
            casual=courtesy or given,
            title_form=f"{title_text} {formal}" if title_text else formal,
        )
        return cls(given, lineage, courtesy, epithet_text, forms)

    @classmethod
    def from_legacy_name(
        cls,
        name: str,
        *,
        title: str | None = None,
        name_parts: Mapping[str, Any] | None = None,
    ) -> CharacterIdentity:
        """Rebuild from the old single string; split only when stored parts reproduce it exactly."""
        formal = _clean(name, "name", required=True, limit=MAX_FORM_CHARS)
        if name_parts and isinstance(name_parts.get("given"), str):
            try:
                composed = cls.compose(
                    given_name=name_parts["given"],
                    lineage_name=_optional_text(name_parts.get("lineage")),
                    epithet=_optional_text(name_parts.get("epithet")),
                    title=title,
                )
            except IdentityError:
                composed = None
            if composed is not None and composed.formal == formal:
                return composed
        assert formal is not None
        title_text = _clean(title, "title") if title else None
        forms = DisplayForms(
            formal=formal,
            casual=formal,
            title_form=f"{title_text} {formal}" if title_text else formal,
        )
        return cls(formal, None, None, None, forms, IdentitySource.LEGACY_NAME)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "source": self.source.value,
            "given_name": self.given_name,
            "lineage_name": self.lineage_name,
            "courtesy_name": self.courtesy_name,
            "epithet": self.epithet,
            "display_forms": self.display_forms.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> CharacterIdentity:
        allowed = {
            "schema_version",
            "source",
            "given_name",
            "lineage_name",
            "courtesy_name",
            "epithet",
            "display_forms",
        }
        if not isinstance(data, Mapping) or set(data) - allowed:
            raise IdentityError("identity record has unknown or malformed fields")
        forms = data.get("display_forms")
        if not isinstance(forms, Mapping) or set(forms) != {"formal", "casual", "title_form"}:
            raise IdentityError("display_forms must hold formal, casual and title_form")
        try:
            source = IdentitySource(data.get("source", IdentitySource.COMPOSED.value))
        except ValueError as exc:
            raise IdentityError(str(exc)) from exc
        return cls(
            given_name=data.get("given_name"),  # type: ignore[arg-type]
            lineage_name=data.get("lineage_name"),
            courtesy_name=data.get("courtesy_name"),
            epithet=data.get("epithet"),
            display_forms=DisplayForms(**{k: forms[k] for k in forms}),
            source=source,
            schema_version=data.get("schema_version", IDENTITY_SCHEMA_VERSION),
        )


def _optional_text(value: object) -> str | None:
    return value if isinstance(value, str) else None


def resolve_identity(record: object, *, name: str, traits: object = None) -> CharacterIdentity:
    """Stored identity when it is valid and still matches the name column, else rebuilt from it."""
    if isinstance(record, Mapping):
        try:
            stored = CharacterIdentity.from_dict(record)
        except IdentityError:
            stored = None
        if stored is not None and stored.formal == " ".join(name.split()):
            return stored
    meta = traits[0] if isinstance(traits, list) and traits and isinstance(traits[0], dict) else {}
    parts = meta.get("name_parts")
    title = meta.get("title")
    return CharacterIdentity.from_legacy_name(
        name,
        title=title if isinstance(title, str) else None,
        name_parts=parts if isinstance(parts, Mapping) else None,
    )
