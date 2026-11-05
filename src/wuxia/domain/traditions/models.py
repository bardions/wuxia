"""Culture-independent tradition vocabulary, pattern signatures and origin tracking.

A tradition is a recurring pattern the simulation observes: what a group values, what that group
does, and what happens around it. Everything here is expressed in canonical ids; culture packs
only supply the words for them (see `application/tradition_rendering.py`).
"""

from __future__ import annotations

import hashlib
import json
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from wuxia.domain.agents.actions import ActionType
from wuxia.domain.events.models import RECORD_REVIEW_EVENT_TYPES, EventType
from wuxia.domain.generation.cast_taxonomy import VALUE_AXES

SIGNATURE_VERSION = 1
THEMES: tuple[str, ...] = tuple(VALUE_AXES)
PRACTICES: tuple[str, ...] = tuple(
    action.value for action in ActionType if action is not ActionType.REQUEST_RECORD_REVIEW
)
OCCASIONS: tuple[str, ...] = tuple(
    event.value for event in EventType if event not in RECORD_REVIEW_EVENT_TYPES
)
NATIVE_GROUP = "native"
MAX_FOUNDERS = 5
MAX_FIRST_EVENTS = 5
MAX_CONTRIBUTORS = 64
KEY_PREFIX = "pattern:"


def required_tradition_realizations() -> dict[str, tuple[str, ...]]:
    """Realization category -> ids a pack should word so every tradition can be rendered."""
    return {
        "tradition_theme": THEMES,
        "tradition_practice": PRACTICES,
        "tradition_occasion": OCCASIONS,
        "tradition_name": ("form",),
        "tradition_line": ("form",),
    }


class TraditionStage(StrEnum):
    CANDIDATE = "candidate"
    EMERGING = "emerging"
    ESTABLISHED = "established"
    FADED = "faded"


class SignatureError(ValueError):
    pass


Channel = tuple[tuple[str, int], ...]


def _digest(payload: object) -> str:
    text = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _check_channel(
    name: str, channel: Channel, vocabulary: Sequence[str], *, anchored: bool
) -> None:
    if not 1 <= len(channel) <= 2:
        raise SignatureError(f"{name} channel needs one or two entries")
    names = [entry for entry, _ in channel]
    if len(set(names)) != len(names) or any(n not in vocabulary for n in names):
        raise SignatureError(f"{name} channel has unknown or repeated entries")
    if any(not isinstance(level, int) or not 1 <= level <= 3 for _, level in channel):
        raise SignatureError(f"{name} levels must be integers from 1 to 3")
    rest = channel[1:] if anchored else channel
    if list(rest) != sorted(rest, key=lambda e: (-e[1], e[0])):
        raise SignatureError(f"{name} channel is not in canonical order")


@dataclass(frozen=True)
class PatternSignature:
    """Quantized fingerprint of a pattern across the value, behavior and event channels.

    `value[0]` is the anchor value the carriers share; behavior and event are ordered by level.
    `core_id` names the tradition and survives level drift; `id` fingerprints the exact pattern.
    """

    value: Channel
    behavior: Channel
    event: Channel
    version: int = SIGNATURE_VERSION

    def __post_init__(self) -> None:
        if self.version != SIGNATURE_VERSION:
            raise SignatureError(f"unsupported signature version {self.version}")
        _check_channel("value", self.value, THEMES, anchored=True)
        _check_channel("behavior", self.behavior, PRACTICES, anchored=False)
        _check_channel("event", self.event, OCCASIONS, anchored=False)

    @classmethod
    def of(
        cls,
        value: Mapping[str, int] | Channel,
        behavior: Mapping[str, int] | Channel,
        event: Mapping[str, int] | Channel,
    ) -> PatternSignature:
        """Build from loosely ordered input; the first value entry is the anchor."""

        def ordered(raw: Mapping[str, int] | Channel) -> Channel:
            items = tuple(raw.items()) if isinstance(raw, Mapping) else tuple(raw)
            return tuple(sorted(items, key=lambda e: (-e[1], e[0])))

        anchor_items = tuple(value.items()) if isinstance(value, Mapping) else tuple(value)
        if not anchor_items:
            raise SignatureError("value channel needs an anchor")
        anchor, rest = anchor_items[0], anchor_items[1:]
        return cls((anchor, *ordered(rest)), ordered(behavior), ordered(event))

    @property
    def anchor_value(self) -> str:
        return self.value[0][0]

    @property
    def dominant_behavior(self) -> str:
        return self.behavior[0][0]

    @property
    def dominant_event(self) -> str:
        return self.event[0][0]

    @property
    def core_id(self) -> str:
        return _digest(
            ["core", self.version, self.anchor_value, self.dominant_behavior, self.dominant_event]
        )

    @property
    def id(self) -> str:
        return _digest(["signature", self.version, self.value, self.behavior, self.event])

    @property
    def key(self) -> str:
        return f"{KEY_PREFIX}{self.core_id}"

    @property
    def gain(self) -> int:
        """Evidence a single observation adds: the three dominant levels."""
        return self.value[0][1] + self.behavior[0][1] + self.event[0][1]

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "value": [list(e) for e in self.value],
            "behavior": [list(e) for e in self.behavior],
            "event": [list(e) for e in self.event],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> PatternSignature:
        def channel(name: str) -> Channel:
            return tuple((str(entry), int(level)) for entry, level in data[name])

        return cls(channel("value"), channel("behavior"), channel("event"), int(data["version"]))


@dataclass(frozen=True)
class OriginTracking:
    """Where a tradition first showed up, who carried it, and which groups have joined in."""

    first_day: int
    founders: tuple[uuid.UUID, ...]
    first_event_ids: tuple[uuid.UUID, ...]
    origin_groups: tuple[tuple[str, int], ...]  # (group, day first seen), sorted by group
    contributor_ids: tuple[uuid.UUID, ...]
    parent_key: str | None = None

    @property
    def groups(self) -> tuple[str, ...]:
        return tuple(group for group, _ in self.origin_groups)

    @property
    def is_cross_origin(self) -> bool:
        return len(self.origin_groups) >= 2

    @classmethod
    def begin(
        cls,
        day: int,
        carriers: Sequence[tuple[uuid.UUID, str]],
        event_ids: Sequence[uuid.UUID],
        parent_key: str | None = None,
    ) -> OriginTracking:
        ordered = sorted(carriers, key=lambda c: str(c[0]))
        groups = {group: day for _, group in ordered}
        return cls(
            first_day=day,
            founders=tuple(agent for agent, _ in ordered[:MAX_FOUNDERS]),
            first_event_ids=tuple(sorted(event_ids, key=str)[:MAX_FIRST_EVENTS]),
            origin_groups=tuple(sorted(groups.items())),
            contributor_ids=tuple(agent for agent, _ in ordered[:MAX_CONTRIBUTORS]),
            parent_key=parent_key,
        )

    def observe(self, day: int, carriers: Sequence[tuple[uuid.UUID, str]]) -> OriginTracking:
        groups = dict(self.origin_groups)
        for _, group in carriers:
            groups.setdefault(group, day)
        contributors = sorted({*self.contributor_ids, *(agent for agent, _ in carriers)}, key=str)
        return OriginTracking(
            first_day=self.first_day,
            founders=self.founders,
            first_event_ids=self.first_event_ids,
            origin_groups=tuple(sorted(groups.items())),
            contributor_ids=tuple(contributors[:MAX_CONTRIBUTORS]),
            parent_key=self.parent_key,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "first_day": self.first_day,
            "founders": [str(a) for a in self.founders],
            "first_event_ids": [str(e) for e in self.first_event_ids],
            "origin_groups": [list(g) for g in self.origin_groups],
            "contributor_ids": [str(a) for a in self.contributor_ids],
            "parent_key": self.parent_key,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> OriginTracking:
        return cls(
            first_day=int(data["first_day"]),
            founders=tuple(uuid.UUID(a) for a in data["founders"]),
            first_event_ids=tuple(uuid.UUID(e) for e in data["first_event_ids"]),
            origin_groups=tuple((str(g), int(d)) for g, d in data["origin_groups"]),
            contributor_ids=tuple(uuid.UUID(a) for a in data["contributor_ids"]),
            parent_key=data.get("parent_key"),
        )


@dataclass(frozen=True)
class TraditionRecord:
    signature: PatternSignature
    stage: TraditionStage
    strength: int
    first_day: int
    last_day: int
    observation_days: int
    signature_changes: int
    origin: OriginTracking

    @property
    def core_id(self) -> str:
        return self.signature.core_id

    @property
    def key(self) -> str:
        return self.signature.key

    def to_dict(self) -> dict[str, Any]:
        return {
            "signature": self.signature.to_dict(),
            "stage": self.stage.value,
            "strength": self.strength,
            "first_day": self.first_day,
            "last_day": self.last_day,
            "observation_days": self.observation_days,
            "signature_changes": self.signature_changes,
            "origin": self.origin.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> TraditionRecord:
        return cls(
            signature=PatternSignature.from_dict(data["signature"]),
            stage=TraditionStage(data["stage"]),
            strength=int(data["strength"]),
            first_day=int(data["first_day"]),
            last_day=int(data["last_day"]),
            observation_days=int(data["observation_days"]),
            signature_changes=int(data["signature_changes"]),
            origin=OriginTracking.from_dict(data["origin"]),
        )


@dataclass(frozen=True)
class TraditionLedger:
    """Everything a sect has observed so far; pure data that can be replayed from the facts."""

    records: tuple[TraditionRecord, ...] = ()
    last_processed_day: int | None = None

    def get(self, core_id: str) -> TraditionRecord | None:
        return next((r for r in self.records if r.core_id == core_id), None)

    def by_stage(self, *stages: TraditionStage) -> tuple[TraditionRecord, ...]:
        return tuple(r for r in self.records if r.stage in stages)

    def keys(self, *stages: TraditionStage) -> frozenset[str]:
        return frozenset(r.key for r in self.by_stage(*stages))

    def to_dict(self) -> dict[str, Any]:
        return {
            "last_processed_day": self.last_processed_day,
            "records": [r.to_dict() for r in self.records],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> TraditionLedger:
        records = tuple(TraditionRecord.from_dict(r) for r in data.get("records", ()))
        last = data.get("last_processed_day")
        return cls(
            tuple(sorted(records, key=lambda r: r.core_id)), None if last is None else int(last)
        )


def common_tradition_keys(*ledgers: TraditionLedger) -> frozenset[str]:
    """Traditions that emerged independently in every ledger; keys do not depend on culture."""
    if not ledgers:
        return frozenset()
    shared = ledgers[0].keys(TraditionStage.EMERGING, TraditionStage.ESTABLISHED)
    for ledger in ledgers[1:]:
        shared &= ledger.keys(TraditionStage.EMERGING, TraditionStage.ESTABLISHED)
    return shared
