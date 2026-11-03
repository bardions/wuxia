"""Unit tests for Activity domain service."""

import uuid
from datetime import UTC, datetime

from wuxia.domain.activity.models import Activity, ActivityType
from wuxia.domain.activity.services import apply_qi, calculate_raw_qi


def test_calculate_raw_qi_steps():
    qi = calculate_raw_qi(ActivityType.STEPS, magnitude=1000)
    assert qi > 0


def test_calculate_raw_qi_meditation_has_higher_multiplier():
    steps_qi = calculate_raw_qi(ActivityType.STEPS, magnitude=100)
    meditation_qi = calculate_raw_qi(ActivityType.MEDITATION, magnitude=100)
    assert meditation_qi > steps_qi


def test_apply_qi_populates_raw_qi():
    activity = Activity(
        id=uuid.uuid4(),
        player_id=uuid.uuid4(),
        sect_id=uuid.uuid4(),
        activity_type=ActivityType.TRAINING,
        magnitude=30.0,
        recorded_at=datetime.now(UTC),
        raw_qi=0.0,
    )
    result = apply_qi(activity)
    assert result.raw_qi > 0.0
    # Original must be unchanged (frozen dataclass)
    assert activity.raw_qi == 0.0
