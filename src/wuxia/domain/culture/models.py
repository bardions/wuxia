"""Domain models for culture packs and cross-sect interaction contracts."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class InteractionLane(StrEnum):
    DIPLOMACY = "diplomacy"
    TRADE = "trade"
    ESPIONAGE = "espionage"
    PRESTIGE_PRESSURE = "prestige_pressure"


class InteractionStatus(StrEnum):
    OFFERED = "offered"
    ACTIVE = "active"
    RESOLVED = "resolved"
    THREATENED = "threatened"


@dataclass(frozen=True)
class InterPlayerInteractionContract:
    """Canonical inter-player interaction contract without culture-specific logic."""

    source_sect_id: uuid.UUID
    target_sect_id: uuid.UUID
    lane: InteractionLane
    status: InteractionStatus
    intensity: float
    canonical_event_type: str
    summary: str
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not 0.0 <= float(self.intensity) <= 1.0:
            raise ValueError("Interaction intensity must be between 0.0 and 1.0.")


def contract_for_interaction(
    *,
    source_sect_id: uuid.UUID,
    target_sect_id: uuid.UUID,
    lane: InteractionLane,
    intensity: float,
    status: InteractionStatus = InteractionStatus.OFFERED,
    summary: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> InterPlayerInteractionContract:
    """Create a culture-neutral contract while preserving the canonical event lane."""

    canonical_event_type = lane.value
    narrative_summary = summary or (
        f"{lane.value.replace('_', ' ').title()} between sects is now {status.value}."
    )
    return InterPlayerInteractionContract(
        source_sect_id=source_sect_id,
        target_sect_id=target_sect_id,
        lane=lane,
        status=status,
        intensity=float(intensity),
        canonical_event_type=canonical_event_type,
        summary=narrative_summary,
        metadata=metadata or {},
    )
