"""Pydantic schemas for the public FastAPI backend."""
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from wuxia.domain.agents.models import CultivationStage, RelationshipType
from wuxia.domain.agents.relationship_interactions import RelationshipInteractionKind
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.domain.sect.models import SectTier


class SectSummary(BaseModel):
    """Legacy Qi values are retained for compatibility only. Momentum is the primary budget."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    tier: SectTier
    qi_current: float = Field(
        ...,
        description="Legacy compatibility value; Momentum is the primary sect budget.",
        deprecated=True,
    )
    qi_lifetime_total: float = Field(
        ...,
        description="Legacy cumulative Qi total kept for compatibility only.",
        deprecated=True,
    )
    momentum_current: float = Field(
        default=0.0,
        description="Primary runtime sect budget used for action costs and spending.",
    )
    momentum_cap: float = Field(
        default=100.0,
        description="Hard cap for the current Momentum budget.",
    )


class PlayerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    username: str
    email: str
    created_at: datetime
    last_active_at: datetime
    sects: list[SectSummary] = Field(default_factory=list)


class AgentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    sect_id: uuid.UUID
    name: str
    cultivation_stage: CultivationStage
    qi_affinity: float
    loyalty: float
    traits: list[dict] = Field(default_factory=list)
    goals: list[dict] = Field(default_factory=list)
    created_at: datetime


class EventParticipantRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    agent_id: uuid.UUID
    role: EventParticipantRole


class EventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    sect_id: uuid.UUID
    event_type: EventType
    severity: float
    context: dict
    occurred_at: datetime
    story_id: uuid.UUID | None = None
    participants: list[EventParticipantRead] = Field(default_factory=list)


class ChronicleEventSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    event_type: EventType
    severity: float
    occurred_at: datetime


class ChronicleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    event_id: uuid.UUID
    sect_id: uuid.UUID
    narrative: str
    prompt_tokens: int
    completion_tokens: int
    model_deployment: str
    generated_at: datetime
    event: ChronicleEventSummary | None = None


class StepSubmissionRequest(BaseModel):
    sect_id: uuid.UUID
    steps: int = Field(gt=0)
    recorded_at: datetime | None = None


class StepSubmissionResponse(BaseModel):
    """Legacy Qi values remain for compatibility; Momentum is the active player-facing resource."""

    activity_id: uuid.UUID
    player_id: uuid.UUID
    sect_id: uuid.UUID
    steps: int
    raw_qi: float = Field(
        ...,
        description="Legacy Qi earned from step activity; retained for compatibility only.",
        deprecated=True,
    )
    sect_qi_current: float = Field(
        ...,
        description="Legacy sect Qi value retained for compatibility only.",
        deprecated=True,
    )
    momentum_current: float = Field(
        default=0.0,
        description="Primary runtime momentum value used for sect action budgets.",
    )
    momentum_cap: float = Field(
        default=100.0,
        description="Hard cap for the current Momentum budget.",
    )
    recorded_at: datetime


class QiAllocationRequest(BaseModel):
    """Legacy Qi allocation schema, kept only for backward compatibility. Momentum is the active sect budget."""

    sect_id: uuid.UUID
    reserve_qi: float = Field(
        ge=0,
        description="Legacy Qi allocation bucket retained for compatibility only.",
        deprecated=True,
    )
    operations_qi: float = Field(
        ge=0,
        description="Legacy Qi allocation bucket retained for compatibility only.",
        deprecated=True,
    )
    development_qi: float = Field(
        ge=0,
        description="Legacy Qi allocation bucket retained for compatibility only.",
        deprecated=True,
    )
    agent_pool_qi: float = Field(
        ge=0,
        description="Legacy Qi allocation bucket retained for compatibility only.",
        deprecated=True,
    )
    emergency_qi: float = Field(
        ge=0,
        description="Legacy Qi allocation bucket retained for compatibility only.",
        deprecated=True,
    )
    note: str | None = Field(default=None, max_length=255)
    allocated_at: datetime | None = None


class SectActionRequest(BaseModel):
    sect_id: uuid.UUID
    action: str = Field(min_length=1)
    sect_size: int = Field(default=1, ge=1)
    efficiency_bonus: float = Field(default=0.0, ge=0.0, le=0.35)
    occurred_at: datetime | None = None


class SectActionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    sect_id: uuid.UUID
    player_id: uuid.UUID
    action: str
    cost: float
    momentum_before: float
    momentum_after: float
    qi_current: float
    momentum_current: float
    occurred_at: datetime


class QiAllocationRead(BaseModel):
    """Legacy Qi allocation read model. Momentum is the primary sect budget for current gameplay."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    sect_id: uuid.UUID
    qi_before: float = Field(
        ...,
        description="Legacy compatibility value. Momentum is the active sect budget.",
        deprecated=True,
    )
    qi_after: float = Field(
        ...,
        description="Legacy compatibility value. Momentum is the active sect budget.",
        deprecated=True,
    )
    reserve_qi: float = Field(
        ...,
        description="Legacy compatibility allocation. Momentum is the current action budget.",
        deprecated=True,
    )
    operations_qi: float = Field(
        ...,
        description="Legacy compatibility allocation. Momentum is the current action budget.",
        deprecated=True,
    )
    development_qi: float = Field(
        ...,
        description="Legacy compatibility allocation. Momentum is the current action budget.",
        deprecated=True,
    )
    agent_pool_qi: float = Field(
        ...,
        description="Legacy compatibility allocation. Momentum is the current action budget.",
        deprecated=True,
    )
    emergency_qi: float = Field(
        ...,
        description="Legacy compatibility allocation. Momentum is the current action budget.",
        deprecated=True,
    )
    note: str | None = None
    allocated_at: datetime


class RelationshipInteractionRequest(BaseModel):
    sect_id: uuid.UUID
    source_agent_id: uuid.UUID
    target_agent_id: uuid.UUID
    interaction_kind: RelationshipInteractionKind
    occurred_at: datetime | None = None


class RelationshipBondRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    sect_id: uuid.UUID
    source_agent_id: uuid.UUID
    target_agent_id: uuid.UUID
    relationship_type: RelationshipType
    score: int
    previous_type: RelationshipType | None = None
    last_event_id: uuid.UUID | None = None
    updated_at: datetime


class RelationshipHistoryEntryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    sect_id: uuid.UUID
    source_agent_id: uuid.UUID
    target_agent_id: uuid.UUID
    relationship_event_id: uuid.UUID
    interaction_kind: str
    score_before: int
    score_after: int
    delta: int
    old_type: str
    new_type: str
    story_hook: str
    occurred_at: datetime


class RelationshipOpportunityRead(BaseModel):
    source_agent_id: uuid.UUID
    target_agent_id: uuid.UUID
    old_type: RelationshipType
    new_type: RelationshipType
    score_before: int
    score_after: int
    delta: int
    hook: str


class RelationshipInteractionResponse(BaseModel):
    event_id: uuid.UUID
    opportunities: list[RelationshipOpportunityRead]