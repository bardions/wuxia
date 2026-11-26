"""Event-hook mapping for production memory capture."""

from __future__ import annotations

import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any

from wuxia.domain.agents.memory_rules import score_importance
from wuxia.domain.agents.models import MemoryType
from wuxia.domain.agents.relationship_interactions import RelationshipInteractionKind
from wuxia.domain.sect.models import SectSpecialization


class MemoryCategory(StrEnum):
    TRAINING = "training"
    DEFEAT = "defeat"
    FRIENDSHIP = "friendship"
    PROMOTION = "promotion"
    BETRAYAL = "betrayal"
    PROCEDURAL = "procedural"


@dataclass(frozen=True)
class MemoryHook:
    agent_id: uuid.UUID
    summary: str
    source_event_id: uuid.UUID
    importance: float
    emotional_weight: float
    timestamp: datetime
    memory_type: MemoryType
    category: MemoryCategory


_LOW_IMPORTANCE_STORE_FLOOR = 0.20

_CATEGORY_MEMORY_TYPE: dict[MemoryCategory, MemoryType] = {
    MemoryCategory.TRAINING: MemoryType.TRAINING,
    MemoryCategory.DEFEAT: MemoryType.DEFEAT,
    MemoryCategory.FRIENDSHIP: MemoryType.FRIENDSHIP,
    MemoryCategory.PROMOTION: MemoryType.PROMOTION,
    MemoryCategory.BETRAYAL: MemoryType.BETRAYAL,
    MemoryCategory.PROCEDURAL: MemoryType.PROCEDURAL,
}

_BASE_EMOTIONAL_WEIGHT: dict[MemoryCategory, float] = {
    MemoryCategory.TRAINING: 0.55,
    MemoryCategory.DEFEAT: -0.70,
    MemoryCategory.FRIENDSHIP: 0.65,
    MemoryCategory.PROMOTION: 0.85,
    MemoryCategory.BETRAYAL: -0.95,
    MemoryCategory.PROCEDURAL: 0.0,
}


def build_relationship_memory_hooks(
    *,
    event_id: uuid.UUID,
    interaction_kind: str,
    opportunities: list[dict[str, Any]],
    occurred_at: datetime,
    specialization: SectSpecialization | str | None = None,
    agent_names: Mapping[uuid.UUID, str] | None = None,
) -> list[MemoryHook]:
    """Convert relationship opportunities into memory capture hooks."""
    hooks: list[MemoryHook] = []
    kind = _parse_kind(interaction_kind)
    specialization_key = _normalize_specialization(specialization)

    for item in opportunities:
        if not isinstance(item, dict):
            continue
        source_id = item.get("source_agent_id")
        if source_id is None:
            continue

        agent_id = _parse_uuid(source_id)
        if agent_id is None:
            continue
        target_id = _parse_uuid(item.get("target_agent_id"))
        counterpart_name = (agent_names or {}).get(target_id) if target_id else None

        delta_raw = item.get("delta", 0)
        try:
            delta = int(delta_raw)
        except (TypeError, ValueError):
            delta = 0

        category = _classify_category(kind=kind, delta=delta)
        emotional_weight = _emotional_weight(category=category, delta=delta)
        severity = min(1.0, max(0.0, abs(delta) / 30.0))
        emotional_weight = _apply_specialization_emotion_bias(
            kind=kind,
            category=category,
            emotional_weight=emotional_weight,
            specialization=specialization_key,
        )
        severity = _apply_specialization_severity_bias(
            kind=kind,
            severity=severity,
            category=category,
            specialization=specialization_key,
        )
        memory_type = _CATEGORY_MEMORY_TYPE[category]
        importance = score_importance(
            memory_type,
            event_severity=severity,
            emotional_weight=emotional_weight,
        )
        importance = _apply_specialization_importance_bias(
            kind=kind,
            importance=importance,
            category=category,
            specialization=specialization_key,
        )
        if importance < _LOW_IMPORTANCE_STORE_FLOOR:
            continue

        story_hook = item.get("story_hook")
        summary = _build_summary(
            category=category,
            interaction_kind=interaction_kind,
            story_hook=story_hook if isinstance(story_hook, str) else "",
            counterpart_name=counterpart_name,
        )

        hooks.append(
            MemoryHook(
                agent_id=agent_id,
                summary=summary,
                source_event_id=event_id,
                importance=importance,
                emotional_weight=emotional_weight,
                timestamp=occurred_at,
                memory_type=memory_type,
                category=category,
            )
        )

    return hooks


_FOUNDING_CATEGORY: dict[str, MemoryCategory] = {
    "stay_with_them": MemoryCategory.FRIENDSHIP,
    "ask_what_they_saw": MemoryCategory.FRIENDSHIP,
    "invite_them_to_speak": MemoryCategory.PROMOTION,
}


def build_founding_response_memory_hooks(
    *,
    event_id: uuid.UUID,
    response_kind: str,
    target_agent_id: uuid.UUID,
    elder_agent_id: uuid.UUID | None,
    target_summary: str,
    elder_summary: str,
    occurred_at: datetime,
    severity: float = 0.25,
) -> list[MemoryHook]:
    """Memories of a player's founding response, tied to the event that records the choice."""
    category = _FOUNDING_CATEGORY.get(response_kind, MemoryCategory.FRIENDSHIP)
    memory_type = _CATEGORY_MEMORY_TYPE[category]
    weight = _emotional_weight(category=category, delta=0)
    importance = score_importance(memory_type, event_severity=severity, emotional_weight=weight)
    people = [(target_agent_id, target_summary)]
    if elder_agent_id is not None and elder_agent_id != target_agent_id:
        people.append((elder_agent_id, elder_summary))
    return [
        MemoryHook(
            agent_id=agent_id,
            summary=summary.strip(),
            source_event_id=event_id,
            importance=importance,
            emotional_weight=weight,
            timestamp=occurred_at,
            memory_type=memory_type,
            category=category,
        )
        for agent_id, summary in people
        if summary and summary.strip()
    ]


def build_record_review_memory_hooks(
    *,
    event_id: uuid.UUID,
    claimant_agent_id: uuid.UUID,
    elder_agent_id: uuid.UUID,
    occurred_at: datetime,
) -> list[MemoryHook]:
    """Capture the request as a neutral procedural fact for its two participants."""
    if claimant_agent_id == elder_agent_id:
        return []
    return [
        MemoryHook(
            agent_id=claimant_agent_id,
            summary="Requested a review of the courtyard record.",
            source_event_id=event_id,
            importance=0.35,
            emotional_weight=0.0,
            timestamp=occurred_at,
            memory_type=MemoryType.PROCEDURAL,
            category=MemoryCategory.PROCEDURAL,
        ),
        MemoryHook(
            agent_id=elder_agent_id,
            summary="Received a request to review the courtyard record.",
            source_event_id=event_id,
            importance=0.35,
            emotional_weight=0.0,
            timestamp=occurred_at,
            memory_type=MemoryType.PROCEDURAL,
            category=MemoryCategory.PROCEDURAL,
        ),
    ]


def _parse_kind(value: str) -> RelationshipInteractionKind | None:
    try:
        return RelationshipInteractionKind(value)
    except ValueError:
        return None


def _parse_uuid(value: object) -> uuid.UUID | None:
    try:
        return uuid.UUID(str(value))
    except (TypeError, ValueError):
        return None


def _classify_category(*, kind: RelationshipInteractionKind | None, delta: int) -> MemoryCategory:
    betrayal_kinds = {
        RelationshipInteractionKind.BROKEN_PROMISE,
        RelationshipInteractionKind.SECRET_BETRAYAL,
    }
    if kind in betrayal_kinds:
        return MemoryCategory.BETRAYAL
    if kind == RelationshipInteractionKind.PUBLIC_PRAISE:
        return MemoryCategory.PROMOTION
    if kind == RelationshipInteractionKind.SHARED_TRAINING:
        return MemoryCategory.TRAINING
    if delta >= 8:
        return MemoryCategory.FRIENDSHIP
    if delta <= -8:
        return MemoryCategory.DEFEAT
    return MemoryCategory.FRIENDSHIP if delta >= 0 else MemoryCategory.DEFEAT


def _emotional_weight(*, category: MemoryCategory, delta: int) -> float:
    base = _BASE_EMOTIONAL_WEIGHT[category]
    magnitude_bonus = min(abs(delta) / 50.0, 0.25)
    if base >= 0:
        return min(1.0, round(base + magnitude_bonus, 3))
    return max(-1.0, round(base - magnitude_bonus, 3))


def _normalize_specialization(
    specialization: SectSpecialization | str | None,
) -> SectSpecialization | None:
    if specialization is None:
        return None
    if isinstance(specialization, SectSpecialization):
        return specialization
    try:
        return SectSpecialization(specialization)
    except ValueError:
        return None


def _apply_specialization_importance_bias(
    *,
    kind: RelationshipInteractionKind | None,
    importance: float,
    category: MemoryCategory,
    specialization: SectSpecialization | None,
) -> float:
    if specialization is None:
        return importance
    if specialization == SectSpecialization.MARTIAL and kind in {
        RelationshipInteractionKind.SHARED_TRAINING,
        RelationshipInteractionKind.SPARRING_DUEL,
        RelationshipInteractionKind.SHARED_VICTORY,
        RelationshipInteractionKind.PUBLIC_PRAISE,
    }:
        return min(1.0, importance + 0.08)
    if specialization == SectSpecialization.SHADOW and kind in {
        RelationshipInteractionKind.BROKEN_PROMISE,
        RelationshipInteractionKind.SECRET_BETRAYAL,
        RelationshipInteractionKind.HUMILIATION,
    }:
        return min(1.0, importance + 0.08)
    if (
        specialization == SectSpecialization.DIPLOMATIC
        and kind == RelationshipInteractionKind.PUBLIC_PRAISE
    ):
        return min(1.0, importance + 0.06)
    if (
        specialization == SectSpecialization.SCHOLAR
        and kind == RelationshipInteractionKind.SHARED_TRAINING
    ):
        return min(1.0, importance + 0.06)
    return importance


def _apply_specialization_severity_bias(
    *,
    kind: RelationshipInteractionKind | None,
    severity: float,
    category: MemoryCategory,
    specialization: SectSpecialization | None,
) -> float:
    if specialization is None:
        return severity
    if specialization == SectSpecialization.MARTIAL and kind in {
        RelationshipInteractionKind.SHARED_TRAINING,
        RelationshipInteractionKind.SPARRING_DUEL,
        RelationshipInteractionKind.SHARED_VICTORY,
        RelationshipInteractionKind.PUBLIC_PRAISE,
    }:
        return min(1.0, severity + 0.10)
    if specialization == SectSpecialization.SHADOW and kind in {
        RelationshipInteractionKind.BROKEN_PROMISE,
        RelationshipInteractionKind.SECRET_BETRAYAL,
        RelationshipInteractionKind.HUMILIATION,
    }:
        return min(1.0, severity + 0.12)
    if (
        specialization == SectSpecialization.DIPLOMATIC
        and kind == RelationshipInteractionKind.PUBLIC_PRAISE
    ):
        return min(1.0, severity + 0.08)
    if (
        specialization == SectSpecialization.SCHOLAR
        and kind == RelationshipInteractionKind.SHARED_TRAINING
    ):
        return min(1.0, severity + 0.08)
    return severity


def _apply_specialization_emotion_bias(
    *,
    kind: RelationshipInteractionKind | None,
    category: MemoryCategory,
    emotional_weight: float,
    specialization: SectSpecialization | None,
) -> float:
    if specialization is None:
        return emotional_weight
    if specialization == SectSpecialization.MARTIAL and kind in {
        RelationshipInteractionKind.SHARED_TRAINING,
        RelationshipInteractionKind.SPARRING_DUEL,
        RelationshipInteractionKind.SHARED_VICTORY,
        RelationshipInteractionKind.PUBLIC_PRAISE,
    }:
        return min(1.0, emotional_weight + 0.08)
    if specialization == SectSpecialization.SHADOW and kind in {
        RelationshipInteractionKind.BROKEN_PROMISE,
        RelationshipInteractionKind.SECRET_BETRAYAL,
        RelationshipInteractionKind.HUMILIATION,
    }:
        return max(-1.0, emotional_weight - 0.08)
    if (
        specialization == SectSpecialization.DIPLOMATIC
        and kind == RelationshipInteractionKind.PUBLIC_PRAISE
    ):
        return min(1.0, emotional_weight + 0.06)
    if (
        specialization == SectSpecialization.SCHOLAR
        and kind == RelationshipInteractionKind.SHARED_TRAINING
    ):
        return min(1.0, emotional_weight + 0.06)
    return emotional_weight


def _build_summary(
    *,
    category: MemoryCategory,
    interaction_kind: str,
    story_hook: str,
    counterpart_name: str | None = None,
) -> str:
    if counterpart_name and story_hook:
        return f"With {counterpart_name}: {story_hook}"
    if counterpart_name:
        return f"A moment with {counterpart_name} during {interaction_kind.replace('_', ' ')}"
    base = f"{category.value.capitalize()} memory from {interaction_kind.replace('_', ' ')}"
    if not story_hook:
        return base
    return f"{base}: {story_hook}"
