"""Deterministic NPC sect decision-cycle foundation."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from enum import StrEnum

from wuxia.domain.sect.rival_sects import RivalSect


class NpcDecisionKind(StrEnum):
    DIPLOMACY = "diplomacy"
    TRADE = "trade"
    ESPIONAGE = "espionage"
    COMPETITION = "competition"


@dataclass(frozen=True)
class NpcDecision:
    npc_sect_id: str
    simulation_day: int
    decision_kind: NpcDecisionKind
    pressure_score: float
    rationale_signals: dict[str, float]


def derive_npc_daily_decision(
    *,
    rival_sect: RivalSect,
    simulation_day: int,
) -> NpcDecision:
    """Derive one replay-stable NPC action from canonical traits and simulation time."""
    signals = {
        NpcDecisionKind.DIPLOMACY.value: max(
            0.0, rival_sect.commerce * 0.7 + (1.0 - rival_sect.aggression) * 0.3
        ),
        NpcDecisionKind.TRADE.value: max(
            0.0, rival_sect.commerce * 0.8 + rival_sect.qi_reserve / 10000.0
        ),
        NpcDecisionKind.ESPIONAGE.value: max(
            0.0, rival_sect.cunning * 0.75 + rival_sect.aggression * 0.25
        ),
        NpcDecisionKind.COMPETITION.value: max(
            0.0, rival_sect.martial_pressure * 0.75 + rival_sect.aggression * 0.25
        ),
    }
    digest = hashlib.sha256(f"{rival_sect.id}:{simulation_day}".encode()).digest()
    rotation = int.from_bytes(digest[:4], "big") % len(signals)
    ranked = sorted(signals.items(), key=lambda item: (-item[1], item[0]))
    selected_key, selected_score = ranked[rotation % len(ranked)]
    return NpcDecision(
        npc_sect_id=str(rival_sect.id),
        simulation_day=simulation_day,
        decision_kind=NpcDecisionKind(selected_key),
        pressure_score=round(min(1.0, selected_score), 4),
        rationale_signals={key: round(value, 4) for key, value in signals.items()},
    )
