"""
Domain model for Realm Discovery and Sect Recognition State Machine (Living Realm Phase 3 / ALPHA-21).

Progression States:
  UNKNOWN -> RUMOR -> RECOGNITION -> DISCOVERY -> CONTACT -> RELATIONSHIP
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class SectRecognitionStage(StrEnum):
    UNKNOWN = "unknown"
    RUMOR = "rumor"
    RECOGNITION = "recognition"
    DISCOVERY = "discovery"
    CONTACT = "contact"
    RELATIONSHIP = "relationship"


RECOGNITION_ORDER: dict[SectRecognitionStage, int] = {
    SectRecognitionStage.UNKNOWN: 0,
    SectRecognitionStage.RUMOR: 1,
    SectRecognitionStage.RECOGNITION: 2,
    SectRecognitionStage.DISCOVERY: 3,
    SectRecognitionStage.CONTACT: 4,
    SectRecognitionStage.RELATIONSHIP: 5,
}


@dataclass(frozen=True)
class SectDiscoveryDossier:
    id: uuid.UUID
    observer_sect_id: uuid.UUID
    target_sect_id: uuid.UUID
    target_sect_name: str
    stage: SectRecognitionStage
    visibility_score: float  # 0.0 to 100.0
    known_doctrine: str | None = None
    known_traditions: tuple[str, ...] = ()
    first_heard_at: datetime | None = None
    last_signal_at: datetime | None = None
    provenance_event_ids: tuple[uuid.UUID, ...] = ()
    notes: str = ""


def derive_recognition_stage(
    *,
    visibility_score: float,
    has_contact_event: bool = False,
    has_active_relation: bool = False,
) -> SectRecognitionStage:
    """
    Deterministic state machine for sect discovery recognition:
    - RELATIONSHIP: Active relation exists (diplomacy, rivalry, trade, feud, etc.)
    - CONTACT: Envoy/direct exchange event recorded
    - DISCOVERY: visibility_score >= 60.0
    - RECOGNITION: visibility_score >= 30.0
    - RUMOR: visibility_score >= 10.0
    - UNKNOWN: visibility_score < 10.0
    """
    if has_active_relation:
        return SectRecognitionStage.RELATIONSHIP
    if has_contact_event:
        return SectRecognitionStage.CONTACT
    if visibility_score >= 60.0:
        return SectRecognitionStage.DISCOVERY
    if visibility_score >= 30.0:
        return SectRecognitionStage.RECOGNITION
    if visibility_score >= 10.0:
        return SectRecognitionStage.RUMOR
    return SectRecognitionStage.UNKNOWN


def advance_discovery_dossier(
    current: SectDiscoveryDossier,
    *,
    signal_strength: float,
    event_id: uuid.UUID,
    event_time: datetime,
    revealed_doctrine: str | None = None,
    revealed_traditions: list[str] | None = None,
    is_contact_event: bool = False,
    is_relation_active: bool = False,
) -> SectDiscoveryDossier:
    """
    Deterministically update a discovery dossier from new canonical signals.
    """
    new_visibility = min(100.0, max(0.0, current.visibility_score + signal_strength))
    new_stage = derive_recognition_stage(
        visibility_score=new_visibility,
        has_contact_event=is_contact_event
        or RECOGNITION_ORDER[current.stage] >= RECOGNITION_ORDER[SectRecognitionStage.CONTACT],
        has_active_relation=is_relation_active
        or current.stage == SectRecognitionStage.RELATIONSHIP,
    )

    merged_traditions = set(current.known_traditions)
    if revealed_traditions:
        merged_traditions.update(revealed_traditions)

    first_heard = current.first_heard_at or event_time
    provenance = tuple(list(current.provenance_event_ids) + [event_id])

    return SectDiscoveryDossier(
        id=current.id,
        observer_sect_id=current.observer_sect_id,
        target_sect_id=current.target_sect_id,
        target_sect_name=current.target_sect_name,
        stage=new_stage,
        visibility_score=round(new_visibility, 2),
        known_doctrine=revealed_doctrine or current.known_doctrine,
        known_traditions=tuple(sorted(merged_traditions)),
        first_heard_at=first_heard,
        last_signal_at=event_time,
        provenance_event_ids=provenance,
        notes=f"Updated stage to {new_stage.value} with visibility {new_visibility:.1f}.",
    )
