"""Unit tests for Qi behaviour on the Sect aggregate."""

import uuid
from datetime import UTC, datetime

import pytest

from wuxia.core.exceptions import DomainError, InsufficientQiError
from wuxia.domain.sect.models import (
    MasteryEvolutionTier,
    Sect,
    SectEvolutionStage,
    SectMasteryKind,
    SectSpecialization,
    SectSpecializationTier,
    SectTier,
)


def _sect(qi: float = 100.0) -> Sect:
    now = datetime.now(UTC)
    return Sect(
        id=uuid.uuid4(),
        player_id=uuid.uuid4(),
        name="Iron Fist Sect",
        tier=SectTier.MORTAL,
        qi_current=qi,
        qi_lifetime_total=qi,
        qi_last_updated=now,
        created_at=now,
    )


def test_add_qi_increases_balance():
    sect = _sect(50.0)
    sect.add_qi(25.0)
    assert sect.qi_current == 75.0
    assert sect.qi_lifetime_total == 75.0


def test_add_qi_rejects_negative():
    sect = _sect()
    with pytest.raises(DomainError):
        sect.add_qi(-10.0)


def test_spend_qi_decreases_balance():
    sect = _sect(100.0)
    sect.spend_qi(40.0)
    assert sect.qi_current == 60.0


def test_spend_qi_raises_when_insufficient():
    sect = _sect(10.0)
    with pytest.raises(InsufficientQiError):
        sect.spend_qi(50.0)


def test_apply_decay_reduces_balance():
    sect = _sect(100.0)
    sect.apply_decay(elapsed_seconds=1.0)
    assert sect.qi_current < 100.0


def test_apply_decay_never_goes_negative():
    sect = _sect(0.001)
    sect.apply_decay(elapsed_seconds=1_000_000.0)
    assert sect.qi_current >= 0.0


def test_advance_tier_progresses():
    sect = _sect()
    assert sect.tier == SectTier.MORTAL
    sect.advance_tier()
    assert sect.tier == SectTier.EARTH


def test_advance_tier_raises_at_max():
    sect = _sect()
    for _ in range(3):  # MORTAL → EARTH → SKY → IMMORTAL
        sect.advance_tier()
    with pytest.raises(DomainError):
        sect.advance_tier()


def test_momentum_budget_is_capped_and_spendable():
    sect = _sect(100.0)
    sect.add_momentum(25.0)
    assert sect.momentum_current == 25.0

    sect.add_momentum(90.0)
    assert sect.momentum_current == 100.0

    sect.spend_momentum(35.0)
    assert sect.momentum_current == 65.0


def test_default_specialization_is_balanced():
    sect = _sect()
    assert sect.specialization == SectSpecialization.BALANCED
    assert sect.specialization_tier == SectSpecializationTier.FOUNDER


def test_can_assign_specialization_and_upgrade_tier():
    sect = _sect()
    sect.set_specialization(SectSpecialization.MARTIAL)
    assert sect.specialization == SectSpecialization.MARTIAL
    assert sect.specialization_tier == SectSpecializationTier.FOUNDER

    sect.upgrade_specialization()
    assert sect.specialization_tier == SectSpecializationTier.ESTABLISHED


def test_specialization_change_requires_history_or_clear_evidence():
    sect = _sect()
    with pytest.raises(DomainError, match="specialization"):
        sect.change_specialization(SectSpecialization.SHADOW, reason="new idea")

    sect.set_specialization(SectSpecialization.DIPLOMATIC)
    sect.change_specialization(
        SectSpecialization.SHADOW, reason="covert pressure and hidden rivalry"
    )
    assert sect.specialization == SectSpecialization.SHADOW


def test_mastery_progress_updates_identity_summary():
    sect = _sect()

    sword = sect.record_mastery_progress(SectMasteryKind.SWORD, delta=45.0)
    fire = sect.record_mastery_progress(SectMasteryKind.FIRE, delta=45.0)

    assert sword.stage == SectEvolutionStage.STRONG
    assert fire.stage == SectEvolutionStage.STRONG
    assert sword.evolution_tier == MasteryEvolutionTier.SCHOOL
    assert fire.evolution_tier == MasteryEvolutionTier.SCHOOL
    assert sect.identity_summary.composite_identity == "Blazing Blade Sect"
    assert sect.identity_summary.stage == SectEvolutionStage.STRONG
    assert sect.identity_summary.mastery_focus_tier == MasteryEvolutionTier.SCHOOL
    assert sect.identity_summary.dominant_masteries[:2] == (
        SectMasteryKind.SWORD,
        SectMasteryKind.FIRE,
    )
