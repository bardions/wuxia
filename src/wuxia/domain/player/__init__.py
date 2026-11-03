"""Player domain — the real-world user who generates activity."""

import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass
class Player:
    id: uuid.UUID
    username: str
    email: str
    created_at: datetime
    last_active_at: datetime
