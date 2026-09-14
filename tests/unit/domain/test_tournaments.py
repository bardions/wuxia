"""
Unit tests for deterministic tournament bracket resolution and disciple circuits (ALPHA-23).
"""
import uuid
import pytest

from wuxia.domain.cultivation import CultivationRealmTier
from wuxia.domain.tournaments import (
    TournamentFormat,
    TournamentMatch,
    TournamentParticipant,
    TournamentResult,
    TournamentRoundKind,
    TournamentScope,
    resolve_tournament_bracket,
    resolve_tournament_match,
)


def _participant(name: str, sect: str, power: float, eloquence: float = 50.0, morale: float = 0.0) -> TournamentParticipant:
    return TournamentParticipant(
        sect_id=uuid.uuid4(),
        sect_name=sect,
        champion_agent_id=uuid.uuid4(),
        champion_name=name,
        realm_tier=CultivationRealmTier.FOUNDATION_ESTABLISHMENT,
        base_combat_power=power,
        debate_eloquence=eloquence,
        traditions=("sword", "fire"),
        morale_bonus=morale,
    )


def test_resolve_tournament_match_normal_victory():
    p1 = _participant("Li Wei", "Cloud Peak Sect", power=300.0)
    p2 = _participant("Zhang Chen", "Iron Lotus Sect", power=200.0)

    match = resolve_tournament_match(
        match_id=uuid.uuid4(),
        round_kind=TournamentRoundKind.FINAL,
        participant_a=p1,
        participant_b=p2,
        tournament_format=TournamentFormat.MARTIAL_CIRCUIT,
    )

    assert isinstance(match, TournamentMatch)
    assert match.winner.champion_name == "Li Wei"
    assert match.loser.champion_name == "Zhang Chen"
    assert match.is_upset is False
    assert "Cloud Peak Sect" in match.narrative
    assert "decisive martial intent" in match.narrative


def test_resolve_tournament_match_upset():
    # p1 has lower power (100 vs 200), but has massive morale bonus + roll
    p1 = _participant("Xiao Fan", "Humble Reed Sect", power=100.0, morale=1.5)
    p2 = _participant("Gao Feng", "Azure Pavilion", power=200.0)

    match = resolve_tournament_match(
        match_id=uuid.uuid4(),
        round_kind=TournamentRoundKind.SEMI_FINAL,
        participant_a=p1,
        participant_b=p2,
        seeded_roll_a=0.05,
        seeded_roll_b=-0.05,
    )

    assert match.winner.champion_name == "Xiao Fan"
    assert match.is_upset is True
    assert "upset" in match.narrative.lower()


def test_resolve_tournament_bracket_4_participants():
    p1 = _participant("Champion A", "Sect Alpha", power=400.0)
    p2 = _participant("Champion B", "Sect Beta", power=250.0)
    p3 = _participant("Champion C", "Sect Gamma", power=350.0)
    p4 = _participant("Champion D", "Sect Delta", power=200.0)

    result = resolve_tournament_bracket(
        name="Autumn Sword Gathering",
        tournament_format=TournamentFormat.MARTIAL_CIRCUIT,
        scope=TournamentScope.REGIONAL,
        participants=[p1, p2, p3, p4],
    )

    assert isinstance(result, TournamentResult)
    assert len(result.rounds) == 2  # Semi-finals + Finals
    assert len(result.rounds[0]) == 2  # 2 Semi-final matches
    assert len(result.rounds[1]) == 1  # 1 Final match

    assert result.champion.champion_name == "Champion A"
    assert result.runner_up.champion_name == "Champion C"
    assert result.prestige_gains[p1.sect_id] == 375.0  # 150 * 2.5
    assert result.prestige_gains[p3.sect_id] == 187.5  # 75 * 2.5
    assert len(result.social_consequences) == 3
    assert "glory for Sect Alpha" in result.chronicle_summary


def test_resolve_tournament_bracket_doctrine_debate():
    p1 = _participant("Scholar Lin", "Clear Wind Academy", power=100.0, eloquence=85.0)
    p2 = _participant("Monk Yuan", "Silent Temple", power=150.0, eloquence=60.0)

    result = resolve_tournament_bracket(
        name="Great Dao Discourse",
        tournament_format=TournamentFormat.DOCTRINE_DEBATE,
        scope=TournamentScope.LOCAL,
        participants=[p1, p2],
    )

    assert result.champion.champion_name == "Scholar Lin"
    assert len(result.rounds) == 1
    assert "doctrinal premises" in result.rounds[0][0].narrative
