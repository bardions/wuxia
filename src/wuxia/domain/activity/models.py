"""Activity domain — player actions that convert real-world effort into raw Qi."""
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum


class ActivityType(StrEnum):
    STEPS = "steps"
    MEDITATION = "meditation"
    TRAINING = "training"


@dataclass(frozen=True)
class Activity:
    id: uuid.UUID
    player_id: uuid.UUID
    sect_id: uuid.UUID
    activity_type: ActivityType
    magnitude: float          # e.g. step count, minutes, reps
    recorded_at: datetime
    raw_qi: float = field(default=0.0)
