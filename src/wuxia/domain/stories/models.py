"""Story domain — narrative text derived from events."""
import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Story:
    id: uuid.UUID
    event_id: uuid.UUID
    sect_id: uuid.UUID
    narrative: str          # LLM-generated prose
    prompt_tokens: int
    completion_tokens: int
    model_deployment: str
    generated_at: datetime
