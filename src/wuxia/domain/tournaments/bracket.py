"""
Deterministic tournament bracket resolution engine for Martial Circuits and Doctrine Debates.

Features:
- Elimination bracket mechanics (Quarter-finals -> Semi-finals -> Grand Finals).
- Deterministic match resolution using combat power / debate score + bounded roll.
- Dynamic upset detection and narrative generation.
- Scaled prestige distributions and relationship/memory consequence generation.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from wuxia.domain.cultivation import CultivationRealmTier


class TournamentFormat(StrEnum):
    MARTIAL_CIRCUIT = "martial_circuit"
    DOCTRINE_DEBATE = "doctrine_debate"


class TournamentScope(StrEnum):
    LOCAL = "local"
    REGIONAL = "regional"
    REALM = "realm"


class TournamentRoundKind(StrEnum):
    QUARTER_FINAL = "quarter_final"
    SEMI_FINAL = "semi_final"
    FINAL = "final"


@dataclass(frozen=True)
class TournamentParticipant:
    sect_id: uuid.UUID
    sect_name: str
    champion_agent_id: uuid.UUID
    champion_name: str
    realm_tier: CultivationRealmTier
    base_combat_power: float
    debate_eloquence: float = 50.0  # 0.0 to 100.0
    traditions: tuple[str, ...] = ()
    morale_bonus: float = 0.0


@dataclass(frozen=True)
class TournamentMatch:
    match_id: uuid.UUID
    round_kind: TournamentRoundKind
    participant_a: TournamentParticipant
    participant_b: TournamentParticipant
    winner: TournamentParticipant
    loser: TournamentParticipant
    score_a: float
    score_b: float
    is_upset: bool
    narrative: str


@dataclass(frozen=True)
class TournamentResult:
    tournament_id: uuid.UUID
    name: str
    format: TournamentFormat
    scope: TournamentScope
    champion: TournamentParticipant
    runner_up: TournamentParticipant
    rounds: tuple[tuple[TournamentMatch, ...], ...]
    prestige_gains: dict[uuid.UUID, float]
    social_consequences: tuple[dict[str, Any], ...]
    chronicle_summary: str


def resolve_tournament_match(
    *,
    match_id: uuid.UUID,
    round_kind: TournamentRoundKind,
    participant_a: TournamentParticipant,
    participant_b: TournamentParticipant,
    tournament_format: TournamentFormat = TournamentFormat.MARTIAL_CIRCUIT,
    seeded_roll_a: float = 0.0,  # bounded between -0.05 and +0.05
    seeded_roll_b: float = 0.0,
) -> TournamentMatch:
    """
    Resolve a single match between two participants deterministically.
    """
    roll_a = max(-0.05, min(0.05, float(seeded_roll_a)))
    roll_b = max(-0.05, min(0.05, float(seeded_roll_b)))

    if tournament_format == TournamentFormat.MARTIAL_CIRCUIT:
        score_a = (
            participant_a.base_combat_power * (1.0 + participant_a.morale_bonus) * (1.0 + roll_a)
        )
        score_b = (
            participant_b.base_combat_power * (1.0 + participant_b.morale_bonus) * (1.0 + roll_b)
        )
        action_verb = "struck with decisive martial intent against"
    else:
        score_a = (
            participant_a.debate_eloquence
            * (1.0 + participant_a.morale_bonus * 0.5)
            * (1.0 + roll_a)
        )
        score_b = (
            participant_b.debate_eloquence
            * (1.0 + participant_b.morale_bonus * 0.5)
            * (1.0 + roll_b)
        )
        action_verb = "out-argued the doctrinal premises of"

    if score_a >= score_b:
        winner = participant_a
        loser = participant_b
        # An upset occurs if participant A had substantially lower base strength (>15% lower) but
        # won due to roll/morale
        base_a = (
            participant_a.base_combat_power
            if tournament_format == TournamentFormat.MARTIAL_CIRCUIT
            else participant_a.debate_eloquence
        )
        base_b = (
            participant_b.base_combat_power
            if tournament_format == TournamentFormat.MARTIAL_CIRCUIT
            else participant_b.debate_eloquence
        )
        is_upset = base_a < base_b * 0.85
    else:
        winner = participant_b
        loser = participant_a
        base_a = (
            participant_a.base_combat_power
            if tournament_format == TournamentFormat.MARTIAL_CIRCUIT
            else participant_a.debate_eloquence
        )
        base_b = (
            participant_b.base_combat_power
            if tournament_format == TournamentFormat.MARTIAL_CIRCUIT
            else participant_b.debate_eloquence
        )
        is_upset = base_b < base_a * 0.85

    round_title = round_kind.value.replace("_", " ").title()
    if is_upset:
        narrative = (
            f"In an unexpected {round_title} upset, {winner.champion_name} of {winner.sect_name} "
            f"{action_verb} {loser.champion_name} of {loser.sect_name} "
            f"({score_a:.1f} vs {score_b:.1f})."
        )
    else:
        narrative = (
            f"In the {round_title}, {winner.champion_name} ({winner.sect_name}) {action_verb} "
            f"{loser.champion_name} ({loser.sect_name}) ({score_a:.1f} vs {score_b:.1f})."
        )

    return TournamentMatch(
        match_id=match_id,
        round_kind=round_kind,
        participant_a=participant_a,
        participant_b=participant_b,
        winner=winner,
        loser=loser,
        score_a=round(score_a, 2),
        score_b=round(score_b, 2),
        is_upset=is_upset,
        narrative=narrative,
    )


def resolve_tournament_bracket(
    *,
    tournament_id: uuid.UUID | None = None,
    name: str = "Grand Azure Realm Tournament",
    tournament_format: TournamentFormat = TournamentFormat.MARTIAL_CIRCUIT,
    scope: TournamentScope = TournamentScope.REGIONAL,
    participants: list[TournamentParticipant],
    seeds: list[float] | None = None,
) -> TournamentResult:
    """
    Resolve a full elimination bracket for 2, 4, or 8 participants.
    """
    tid = tournament_id or uuid.uuid4()
    count = len(participants)
    if count not in (2, 4, 8):
        raise ValueError(
            f"Tournament bracket requires exactly 2, 4, or 8 participants, got {count}."
        )

    seed_values = seeds or [0.0] * (count * 2)
    current_tier = participants[:]
    all_rounds: list[tuple[TournamentMatch, ...]] = []
    seed_idx = 0

    round_kinds = (
        [TournamentRoundKind.FINAL]
        if count == 2
        else (
            [TournamentRoundKind.SEMI_FINAL, TournamentRoundKind.FINAL]
            if count == 4
            else [
                TournamentRoundKind.QUARTER_FINAL,
                TournamentRoundKind.SEMI_FINAL,
                TournamentRoundKind.FINAL,
            ]
        )
    )

    for r_kind in round_kinds:
        round_matches: list[TournamentMatch] = []
        next_tier: list[TournamentParticipant] = []
        for i in range(0, len(current_tier), 2):
            p_a = current_tier[i]
            p_b = current_tier[i + 1]
            roll_a = seed_values[seed_idx % len(seed_values)]
            roll_b = seed_values[(seed_idx + 1) % len(seed_values)]
            seed_idx += 2

            match = resolve_tournament_match(
                match_id=uuid.uuid4(),
                round_kind=r_kind,
                participant_a=p_a,
                participant_b=p_b,
                tournament_format=tournament_format,
                seeded_roll_a=roll_a,
                seeded_roll_b=roll_b,
            )
            round_matches.append(match)
            next_tier.append(match.winner)

        all_rounds.append(tuple(round_matches))
        current_tier = next_tier

    final_match = all_rounds[-1][0]
    champion = final_match.winner
    runner_up = final_match.loser

    # Prestige scaling by scope
    scope_mult = (
        1.0
        if scope == TournamentScope.LOCAL
        else (2.5 if scope == TournamentScope.REGIONAL else 6.0)
    )
    prestige_gains: dict[uuid.UUID, float] = {
        champion.sect_id: round(150.0 * scope_mult, 2),
        runner_up.sect_id: round(75.0 * scope_mult, 2),
    }

    # Social consequences & relationship bonds
    social_consequences: list[dict[str, Any]] = []
    for r_matches in all_rounds:
        for m in r_matches:
            # Respect or Rivalry consequence between champions
            rel_delta = -8 if m.is_upset else +5
            social_consequences.append(
                {
                    "source_agent_id": str(m.winner.champion_agent_id),
                    "target_agent_id": str(m.loser.champion_agent_id),
                    "relationship_delta": rel_delta,
                    "reason": f"Tournament duel in {m.round_kind.value}",
                    "is_upset": m.is_upset,
                }
            )

    chronicle = (
        f"{name} concluded with glory for {champion.sect_name}. "
        f"Champion {champion.champion_name} triumphed in the Grand Final over "
        f"{runner_up.champion_name} ({runner_up.sect_name}), claiming the tournament laurels "
        f"and {prestige_gains[champion.sect_id]:.1f} prestige."
    )

    return TournamentResult(
        tournament_id=tid,
        name=name,
        format=tournament_format,
        scope=scope,
        champion=champion,
        runner_up=runner_up,
        rounds=tuple(all_rounds),
        prestige_gains=prestige_gains,
        social_consequences=tuple(social_consequences),
        chronicle_summary=chronicle,
    )
