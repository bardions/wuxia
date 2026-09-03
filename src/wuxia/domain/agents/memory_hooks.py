"""Event-hook mapping for production memory capture."""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from wuxia.domain.agents.memory_rules import score_importance
from wuxia.domain.agents.models import MemoryType
from wuxia.domain.agents.relationship_interactions import RelationshipInteractionKind


class MemoryCategory(StrEnum):
    TRAINING = "training"
    DEFEAT = "defeat"
    FRIENDSHIP = "friendship"
    PROMOTION = "promotion"
    BETRAYAL = "betrayal"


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
}

_BASE_EMOTIONAL_WEIGHT: dict[MemoryCategory, float] = {
    MemoryCategory.TRAINING: 0.55,
    MemoryCategory.DEFEAT: -0.70,
    MemoryCategory.FRIENDSHIP: 0.65,
    MemoryCategory.PROMOTION: 0.85,
    MemoryCategory.BETRAYAL: -0.95,
}


def build_relationship_memory_hooks(
    *,
    event_id: uuid.UUID,
    interaction_kind: str,
    opportunities: list[dict],
    occurred_at: datetime,
) -> list[MemoryHook]:
    """Convert relationship opportunities into memory capture hooks."""
    hooks: list[MemoryHook] = []
    kind = _parse_kind(interaction_kind)

    for item in opportunities:
        if not isinstance(item, dict):
            continue
        source_id = item.get("source_agent_id")
        if source_id is None:
            continue

        agent_id = _parse_uuid(source_id)
        if agent_id is None:
            continue

        delta_raw = item.get("delta", 0)
        try:
            delta = int(delta_raw)
        except (TypeError, ValueError):
            delta = 0

        category = _classify_category(kind=kind, delta=delta)
        emotional_weight = _emotional_weight(category=category, delta=delta)
        severity = min(1.0, max(0.0, abs(delta) / 30.0))
        memory_type = _CATEGORY_MEMORY_TYPE[category]
        importance = score_importance(
            memory_type,
            event_severity=severity,
            emotional_weight=emotional_weight,
        )
        if importance < _LOW_IMPORTANCE_STORE_FLOOR:
            continue

        story_hook = item.get("story_hook")
        summary = _build_summary(
            category=category,
            interaction_kind=interaction_kind,
            story_hook=story_hook if isinstance(story_hook, str) else "",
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


def _classify_category(
    *, kind: RelationshipInteractionKind | None, delta: int
) -> MemoryCategory:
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


def _build_summary(*, category: MemoryCategory, interaction_kind: str, story_hook: str) -> str:
    base = f"{category.value.capitalize()} memory from {interaction_kind.replace('_', ' ')}"
    if not story_hook:
        return base
    return f"{base}: {story_hook}"
