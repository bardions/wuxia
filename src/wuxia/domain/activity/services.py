"""Activity service — pure Qi conversion logic. No I/O."""

from wuxia.core.config import settings
from wuxia.domain.activity.models import Activity, ActivityType

# Multipliers are data-driven constants; balance-tuning only.
_MULTIPLIERS: dict[ActivityType, float] = {
    ActivityType.STEPS: 1.0,
    ActivityType.MEDITATION: 2.5,
    ActivityType.TRAINING: 1.8,
}


def calculate_raw_qi(activity_type: ActivityType, magnitude: float) -> float:
    """Convert a physical magnitude to raw Qi. Pure function — no I/O."""
    multiplier = _MULTIPLIERS.get(activity_type, 1.0)
    return round(settings.base_qi_per_activity * multiplier * magnitude, 4)


def apply_qi(activity: Activity) -> Activity:
    """Return a new Activity with raw_qi populated."""
    from dataclasses import replace

    qi = calculate_raw_qi(activity.activity_type, activity.magnitude)
    return replace(activity, raw_qi=qi)
