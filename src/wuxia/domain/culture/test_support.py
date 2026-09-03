"""Helpers for testing culture rendering and canonical invariants."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class EventSnapshot:
    event_type: str
    subject: str
    target: str | None = None
    detail: str = "a measured act of discipline"
    culture_slug: str = "eastern_realm"
    locale: str = "en-US"
    context: dict[str, Any] | None = None
