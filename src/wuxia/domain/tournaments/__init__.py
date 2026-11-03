"""
Story-driven Sect Tournaments & Deterministic Bracket Resolution (Living Realm Phase 8 / ALPHA-23).
"""

from __future__ import annotations

from wuxia.domain.tournaments.bracket import (
    TournamentFormat,
    TournamentMatch,
    TournamentParticipant,
    TournamentResult,
    TournamentRoundKind,
    TournamentScope,
    resolve_tournament_bracket,
    resolve_tournament_match,
)

__all__ = [
    "TournamentFormat",
    "TournamentMatch",
    "TournamentParticipant",
    "TournamentResult",
    "TournamentRoundKind",
    "TournamentScope",
    "resolve_tournament_bracket",
    "resolve_tournament_match",
]
