"""Errors raised by the culture-pack subsystem."""

from __future__ import annotations

from wuxia.core.exceptions import DomainError


class PackError(DomainError):
    """Base class for culture-pack failures."""


class PackValidationError(PackError):
    """The pack data does not satisfy the manifest schema."""

    def __init__(self, errors: list[str] | tuple[str, ...]) -> None:
        self.errors: tuple[str, ...] = tuple(errors)
        preview = "; ".join(self.errors[:5])
        extra = f" (+{len(self.errors) - 5} more)" if len(self.errors) > 5 else ""
        super().__init__(f"Invalid culture pack: {preview}{extra}")


class PackNotFoundError(PackError):
    """No pack is registered for the requested key/version."""


class PackConflictError(PackError):
    """A different manifest is already registered under the same key and version."""


class PackIntegrityError(PackError):
    """Pack content does not match its declared or pinned content hash."""
