"""Pack versions and pins."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from wuxia.domain.culture.errors import PackValidationError

_SEMVER = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
_HASH = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True, order=True)
class PackVersion:
    """MAJOR.MINOR.PATCH, ordered numerically (1.10.0 > 1.9.0). No pre-release tags."""

    major: int
    minor: int
    patch: int

    @classmethod
    def parse(cls, text: str) -> PackVersion:
        match = _SEMVER.match(text) if isinstance(text, str) else None
        if match is None:
            raise PackValidationError([f"version: {text!r} is not MAJOR.MINOR.PATCH"])
        return cls(*(int(part) for part in match.groups()))

    def __str__(self) -> str:
        return f"{self.major}.{self.minor}.{self.patch}"


@dataclass(frozen=True)
class PackPin:
    """What a sect stores at founding: exact pack version plus the content it was built from."""

    key: str
    version: PackVersion
    content_hash: str

    def to_dict(self) -> dict[str, str]:
        return {"key": self.key, "version": str(self.version), "content_hash": self.content_hash}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> PackPin:
        key, version, content_hash = data.get("key"), data.get("version"), data.get("content_hash")
        if not isinstance(key, str) or not key:
            raise PackValidationError(["pin.key: required string"])
        if not isinstance(version, str):
            raise PackValidationError(["pin.version: required string"])
        if not isinstance(content_hash, str) or not _HASH.match(content_hash):
            raise PackValidationError(["pin.content_hash: expected 64 hex characters"])
        return cls(key=key, version=PackVersion.parse(version), content_hash=content_hash)
