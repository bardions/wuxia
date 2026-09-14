"""
Unit tests for inter-sect diplomacy treaties, lifecycle state machine, and regional influence engine (ALPHA-24).
"""
import uuid
from datetime import UTC, datetime

import pytest

from wuxia.domain.diplomacy import (
    RegionalInfluenceMap,
    RegionalLandmark,
    TreatyKind,
    TreatySpec,
    TreatyStatus,
    calculate_regional_influence,
    evaluate_treaty_breach,
    evaluate_treaty_lifecycle,
    propose_treaty,
)
from wuxia.domain.sect.models import SectMasteryKind


def test_propose_treaty_trust_validation():
    s1 = uuid.uuid4()
    s2 = uuid.uuid4()
    now = datetime(2026, 9, 14, 12, 0, tzinfo=UTC)

    # Defensive alliance requires trust >= 45. Failing when trust = 20
    with pytest.raises(ValueError, match="requires trust >= 45"):
        propose_treaty(
            kind=TreatyKind.DEFENSIVE_ALLIANCE,
            initiator_sect_id=s1,
            target_sect_id=s2,
            current_trust=20,
            now=now,
        )

    # Non-aggression pact allows trust >= -10
    treaty = propose_treaty(
        kind=TreatyKind.NON_AGGRESSION_PACT,
        initiator_sect_id=s1,
        target_sect_id=s2,
        current_trust=0,
        now=now,
        duration_days=30,
    )
    assert treaty.status == TreatyStatus.ACTIVE
    assert treaty.duration_days == 30
    assert treaty.expires_at > now


def test_evaluate_treaty_breach_applies_penalties():
    s1 = uuid.uuid4()
    s2 = uuid.uuid4()
    now = datetime(2026, 9, 14, 12, 0, tzinfo=UTC)

    treaty = propose_treaty(
        kind=TreatyKind.TRADE_AGREEMENT,
        initiator_sect_id=s1,
        target_sect_id=s2,
        current_trust=20,
        now=now,
    )

    breach_time = datetime(2026, 9, 20, 12, 0, tzinfo=UTC)
    result = evaluate_treaty_breach(
        treaty,
        aggressor_sect_id=s2,
        hostile_event_type="espionage",
        occurred_at=breach_time,
    )

    assert result.status_changed is True
    assert result.treaty.status == TreatyStatus.BREACHED
    assert result.treaty.breached_by_sect_id == s2
    assert result.trust_delta == -50
    assert result.prestige_delta == -50.0
    assert "breached" in result.narrative.lower()


def test_evaluate_treaty_lifecycle_clean_fulfillment():
    s1 = uuid.uuid4()
    s2 = uuid.uuid4()
    t0 = datetime(2026, 9, 1, 0, 0, tzinfo=UTC)

    treaty = propose_treaty(
        kind=TreatyKind.RESEARCH_UNION,
        initiator_sect_id=s1,
        target_sect_id=s2,
        current_trust=30,
        now=t0,
        duration_days=30,
        shared_mastery=SectMasteryKind.ALCHEMY,
    )

    # 1. During active period (Day 15) -> no change
    t_mid = datetime(2026, 9, 15, 0, 0, tzinfo=UTC)
    res_mid = evaluate_treaty_lifecycle(treaty, now=t_mid)
    assert res_mid.status_changed is False
    assert res_mid.treaty.status == TreatyStatus.ACTIVE

    # 2. After duration (Day 31) -> clean fulfillment
    t_end = datetime(2026, 10, 2, 0, 0, tzinfo=UTC)
    res_end = evaluate_treaty_lifecycle(treaty, now=t_end)
    assert res_end.status_changed is True
    assert res_end.treaty.status == TreatyStatus.FULFILLED
    assert res_end.trust_delta == 15
    assert res_end.prestige_delta == 75.0
    assert "honorable conclusion" in res_end.narrative.lower()


def test_calculate_regional_influence_dominant_and_contested():
    s1 = uuid.uuid4()
    s2 = uuid.uuid4()
    now = datetime(2026, 9, 14, 12, 0, tzinfo=UTC)

    landmark = RegionalLandmark(
        id=uuid.uuid4(),
        name="Jade Dragon Summit",
        region_name="Northern Mist Plateau",
        dominant_affinity=SectMasteryKind.SWORD,
    )

    # Case 1: s1 has massive prestige + tournament wins -> Dominant
    map_dominant = calculate_regional_influence(
        landmark=landmark,
        sect_prestige={s1: 1500.0, s2: 200.0},
        tournament_wins={s1: 2, s2: 0},
        now=now,
    )
    assert map_dominant.status == "dominant"
    assert map_dominant.dominant_sect_id == s1
    assert map_dominant.sect_influence_shares[s1] > 70.0

    # Case 2: Closely matched sects -> Contested
    map_contested = calculate_regional_influence(
        landmark=landmark,
        sect_prestige={s1: 500.0, s2: 450.0},
        now=now,
    )
    assert map_contested.status == "contested"
    assert map_contested.dominant_sect_id is None
