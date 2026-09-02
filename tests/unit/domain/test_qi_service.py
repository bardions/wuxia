"""Unit tests for Qi behaviour on the Sect aggregate."""
import pytest
import uuid
from datetime import datetime

from wuxia.domain.sect.models import Sect, SectTier
from wuxia.core.exceptions import InsufficientQiError, DomainError


def _sect(qi: float = 100.0) -> Sect:
    now = datetime.utcnow()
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
    for _ in range(3):          # MORTAL → EARTH → SKY → IMMORTAL
        sect.advance_tier()
    with pytest.raises(DomainError):
        sect.advance_tier()

