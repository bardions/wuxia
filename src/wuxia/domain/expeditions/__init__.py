"""
Expeditions and Ancient Ruins domain module (Living Realm Phase 7 / ALPHA-22).
"""
from __future__ import annotations

from wuxia.domain.expeditions.ruins import (
    ExpeditionOutcome,
    ExpeditionStrategy,
    KnowledgeArtifact,
    RuinDangerTier,
    RuinSpec,
    RuinStage,
    advance_ruin_stage,
    evaluate_expedition_outcome,
)

__all__ = [
    "ExpeditionOutcome",
    "ExpeditionStrategy",
    "KnowledgeArtifact",
    "RuinDangerTier",
    "RuinSpec",
    "RuinStage",
    "advance_ruin_stage",
    "evaluate_expedition_outcome",
]
