"""Pydantic schemas for the public FastAPI backend."""

import uuid
from collections.abc import Sequence
from datetime import UTC, date, datetime, timedelta
from typing import TYPE_CHECKING, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from wuxia.application.founding_situation_contract import FoundingSituationResponse
from wuxia.domain.agents.character_development import MAX_ATTRIBUTE_VALUE
from wuxia.domain.agents.models import CultivationStage, MemoryType, RelationshipType
from wuxia.domain.agents.relationship_interactions import RelationshipInteractionKind
from wuxia.domain.agents.research_focus import ResearchFocus
from wuxia.domain.agents.research_timing import ResearchTimingEffect
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.domain.sect.evidence import (
    ConfirmedMentorship,
    ConfirmedSectDiscovery,
    ConfirmedTreatyFulfillment,
    EvidenceRecord,
    build_sect_evolution_profile,
)
from wuxia.domain.sect.models import (
    MasteryEvolutionTier,
    SectEvolutionStage,
    SectMasteryKind,
    SectTier,
)

if TYPE_CHECKING:
    from wuxia.infrastructure.database.orm.events import EventORM
    from wuxia.infrastructure.database.orm.player_notifications import PlayerNotificationORM
    from wuxia.infrastructure.database.orm.sects import SectORM


class SectMasteryStateRead(BaseModel):
    kind: SectMasteryKind
    score: float
    stage: SectEvolutionStage
    evolution_tier: MasteryEvolutionTier = MasteryEvolutionTier.INDIVIDUAL
    last_reinforced_at: datetime | None = None


class MemoryInterpretationCandidateRead(BaseModel):
    key: str
    score: int
    supporting_event_ids: list[uuid.UUID] = Field(default_factory=list)
    contradicting_event_ids: list[uuid.UUID] = Field(default_factory=list)
    supporting_character_ids: list[uuid.UUID] = Field(default_factory=list)
    evidence_kinds: list[str] = Field(default_factory=list)


class MemoryInterpretationRead(BaseModel):
    concept_key: str
    status: str
    selected_key: str | None = None
    candidates: list[MemoryInterpretationCandidateRead] = Field(default_factory=list)
    evaluated_at: datetime
    schema_version: int = 1


class SectIdentitySummaryRead(BaseModel):
    dominant_masteries: list[SectMasteryKind] = Field(default_factory=list)
    composite_identity: str | None = None
    stage: SectEvolutionStage = SectEvolutionStage.LATENT
    identity_key: str | None = None
    identity_kind: str | None = None
    identity_name: str | None = None
    tradition_score: float = 0.0
    support_masteries: list[SectMasteryKind] = Field(default_factory=list)
    tradition_scores: dict[str, float] = Field(default_factory=dict)
    mastery_focus_tier: MasteryEvolutionTier = MasteryEvolutionTier.INDIVIDUAL
    discovered_halls: list[str] = Field(default_factory=list)
    hall_history: dict[str, int] = Field(default_factory=dict)
    discovered_schools: list[str] = Field(default_factory=list)
    school_history: dict[str, int] = Field(default_factory=dict)
    discovered_traditions: list[str] = Field(default_factory=list)
    memory_interpretation: MemoryInterpretationRead | None = None


class ProfileContributionRead(BaseModel):
    profile_field: str
    source_type: str
    source_id: uuid.UUID
    actor_id: uuid.UUID | None = None
    related_actor_ids: list[uuid.UUID] = Field(default_factory=list)
    source_event_id: uuid.UUID | None = None
    attributes: dict[str, str] = Field(default_factory=dict)
    contribution: int
    occurred_at: datetime
    simulation_date: date | None = None


class ProfileMetricRead(BaseModel):
    value: int
    unit: str
    sources: list[ProfileContributionRead] = Field(default_factory=list)
    breakdown: dict[str, int] = Field(default_factory=dict)


class SectEvolutionProfileRead(BaseModel):
    sect_id: uuid.UUID
    profile_version: int
    as_of: datetime | None = None
    as_of_simulation_date: date | None = None
    source_scope: str
    source_digest: str
    research_profile: dict[str, ProfileMetricRead] = Field(default_factory=dict)
    relationship_profile: dict[str, ProfileMetricRead] = Field(default_factory=dict)
    discovery_profile: dict[str, ProfileMetricRead] = Field(default_factory=dict)
    diplomacy_profile: dict[str, ProfileMetricRead] = Field(default_factory=dict)
    unavailable_fields: list[str] = Field(default_factory=list)


class SectIdentityTrendRead(BaseModel):
    direction: str
    headline: str
    source: str
    stage: SectEvolutionStage
    latest_event_at: datetime | None = None


class SectEvolutionRead(BaseModel):
    sect_id: uuid.UUID
    mastery_states: list[SectMasteryStateRead] = Field(default_factory=list)
    identity_summary: SectIdentitySummaryRead = Field(default_factory=SectIdentitySummaryRead)
    profile: SectEvolutionProfileRead
    identity_trend: SectIdentityTrendRead = Field(
        default_factory=lambda: SectIdentityTrendRead(
            direction="latent",
            headline="No sect identity pattern has surfaced yet.",
            source="summary",
            stage=SectEvolutionStage.LATENT,
        )
    )
    recent_discoveries: list["SectEvolutionDiscoveryRead"] = Field(default_factory=list)
    recent_identity_events: list["SectEvolutionDiscoveryRead"] = Field(default_factory=list)


class SectEvolutionDiscoveryRead(BaseModel):
    event_id: uuid.UUID
    occurred_at: datetime
    stage: SectEvolutionStage
    prior_stage: SectEvolutionStage | None = None
    discovery_type: str
    is_drift: bool = False
    mastery: str | None = None
    composite_identity: str | None = None
    identity_key: str | None = None
    identity_kind: str | None = None
    identity_name: str | None = None
    tradition_score: float = 0.0
    mastery_tier: MasteryEvolutionTier = MasteryEvolutionTier.INDIVIDUAL
    prior_mastery_tier: MasteryEvolutionTier | None = None
    hall_key: str | None = None
    hall_name: str | None = None
    milestone_event: str | None = None
    school_key: str | None = None
    school_name: str | None = None
    tradition_key: str | None = None
    tradition_name: str | None = None
    summary: str


class SectSummary(BaseModel):
    """Legacy Qi values are retained for compatibility only. Momentum is the primary budget."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    tier: SectTier
    sect_age: int | None = Field(default=None, ge=1)
    founding_responses_completed: int | None = Field(default=None, ge=0)
    prestige: float | None = None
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
    identity_summary: SectIdentitySummaryRead = Field(default_factory=SectIdentitySummaryRead)
    identity_trend: SectIdentityTrendRead = Field(
        default_factory=lambda: SectIdentityTrendRead(
            direction="latent",
            headline="No sect identity pattern has surfaced yet.",
            source="summary",
            stage=SectEvolutionStage.LATENT,
        )
    )


class PlayerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    username: str
    email: str
    created_at: datetime
    last_active_at: datetime
    arrival_letter_completed_at: datetime | None = None
    sects: list[SectSummary] = Field(default_factory=list)


class ArrivalLetterCompletionRead(BaseModel):
    completed_at: datetime


class PlayerNotificationRead(BaseModel):
    notification_id: uuid.UUID | None = None
    event_id: uuid.UUID
    sect_id: uuid.UUID
    sect_name: str
    occurred_at: datetime
    stage: SectEvolutionStage
    prior_stage: SectEvolutionStage | None = None
    notification_kind: str
    is_drift: bool = False
    path_label: str | None = None
    headline: str
    summary: str
    acknowledged_at: datetime | None = None
    dismissed_at: datetime | None = None
    unread: bool = True


class PlayerNotificationSummaryRead(BaseModel):
    unread_count: int


class PlayerNotificationStateMutationRead(BaseModel):
    event_id: uuid.UUID
    acknowledged_at: datetime | None = None
    dismissed_at: datetime | None = None


class PlayerNotificationBatchStateMutationRequest(BaseModel):
    event_ids: list[uuid.UUID] = Field(min_length=1, max_length=200)


class PlayerNotificationBatchStateMutationRead(BaseModel):
    requested_count: int
    updated_count: int
    missing_count: int
    updated: list[PlayerNotificationStateMutationRead] = Field(default_factory=list)
    missing_event_ids: list[uuid.UUID] = Field(default_factory=list)


class AgentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    sect_id: uuid.UUID
    name: str
    cultivation_stage: CultivationStage
    qi_affinity: float
    loyalty: float
    traits: list[dict[str, object]] = Field(default_factory=list)
    goals: list[dict[str, object]] = Field(default_factory=list)
    created_at: datetime


class AgentAttributeGrowthRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    previous_value: int = Field(strict=True, ge=0, lt=MAX_ATTRIBUTE_VALUE)
    gained_value: int = Field(strict=True, gt=0, le=MAX_ATTRIBUTE_VALUE)
    new_value: int = Field(strict=True, ge=1, le=MAX_ATTRIBUTE_VALUE)
    source_event_id: uuid.UUID
    source_occurred_at: datetime
    ruleset_version: str = Field(min_length=1)
    research_focus: ResearchFocus | None = None

    @model_validator(mode="after")
    def validate_value_transition(self) -> Self:
        if self.new_value != self.previous_value + self.gained_value:
            raise ValueError("Growth new_value must equal previous_value plus gained_value.")
        return self


class AgentAttributeStatusRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["not_started", "available"]
    value: int | None = Field(strict=True, ge=0, le=MAX_ATTRIBUTE_VALUE)
    max_value: Literal[100] = 100
    recent_changes: list[AgentAttributeGrowthRead] = Field(default_factory=list)
    history_truncated: bool = False

    @model_validator(mode="after")
    def validate_status_value(self) -> Self:
        if (self.status == "not_started") != (self.value is None):
            raise ValueError("Attribute value must be null exactly when status is not_started.")
        return self


class AgentWisdomRead(AgentAttributeStatusRead):
    pass


class AgentDiscoveryRead(AgentAttributeStatusRead):
    pass


class AgentExplorationRead(AgentAttributeStatusRead):
    pass


class AgentSurvivalRead(AgentAttributeStatusRead):
    pass


class AgentPerceptionRead(AgentAttributeStatusRead):
    pass


class AgentStrengthRead(AgentAttributeStatusRead):
    pass


class AgentDevelopmentRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    wisdom: AgentWisdomRead
    discovery: AgentDiscoveryRead
    exploration: AgentExplorationRead = Field(
        default_factory=lambda: AgentExplorationRead(status="not_started", value=None)
    )
    survival: AgentSurvivalRead = Field(
        default_factory=lambda: AgentSurvivalRead(status="not_started", value=None)
    )
    perception: AgentPerceptionRead = Field(
        default_factory=lambda: AgentPerceptionRead(status="not_started", value=None)
    )
    strength: AgentStrengthRead = Field(
        default_factory=lambda: AgentStrengthRead(status="not_started", value=None)
    )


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
    context: dict[str, object]
    occurred_at: datetime
    stream_id: uuid.UUID | None = None
    stream_version: int | None = None
    simulation_date: date | None = None
    story_id: uuid.UUID | None = None
    participants: list[EventParticipantRead] = Field(default_factory=list)

    @field_validator("occurred_at")
    @classmethod
    def explicit_utc_timestamp(cls, value: datetime) -> datetime:
        # EventORM deliberately exposes naive UTC; the public wire format must
        # still identify the instant explicitly for offset-validating readers.
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)


class StoryIssueThreadRead(BaseModel):
    thread_id: uuid.UUID
    status: str
    root_event_id: uuid.UUID
    source_event_ids: list[uuid.UUID] = Field(default_factory=list)
    participant_ids: list[uuid.UUID] = Field(default_factory=list)
    unresolved_question: str | None = None
    unresolved_consequence_event_id: uuid.UUID | None = None
    latest_event_id: uuid.UUID
    latest_event_type: EventType
    occurred_at: datetime


class StoryIssueCharacterUpdateRead(BaseModel):
    agent_id: uuid.UUID
    source_event_id: uuid.UUID
    occurred_at: datetime


class StoryIssueRead(BaseModel):
    snapshot_id: uuid.UUID
    policy_version: str
    as_of_simulation_date: date | None = None
    main_story: StoryIssueThreadRead | None = None
    secondary_stories: list[StoryIssueThreadRead] = Field(default_factory=list)
    character_updates: list[StoryIssueCharacterUpdateRead] = Field(default_factory=list)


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
    generation_mode: str | None = None
    used_fallback: bool | None = None
    prompt_tokens: int
    completion_tokens: int
    model_deployment: str
    generated_at: datetime
    event: ChronicleEventSummary | None = None


class AgentJournalRead(BaseModel):
    agent_id: uuid.UUID
    agent_name: str
    text: str
    linked_event_id: uuid.UUID | None = None


class DailyChronicleRead(BaseModel):
    id: uuid.UUID
    sect_id: uuid.UUID
    simulation_date: date
    narrative: str
    generation_mode: str
    used_fallback: bool
    generated_at: datetime
    journals: list[AgentJournalRead] = Field(default_factory=list)


class DailyChronicleSourceRead(BaseModel):
    chronicle: DailyChronicleRead
    source_event_ids: list[uuid.UUID] = Field(default_factory=list)


class AgentMemoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    agent_id: uuid.UUID
    summary: str
    memory_type: MemoryType
    importance: float
    emotional_weight: float
    event_id: uuid.UUID | None = None
    source_event_id: uuid.UUID | None = None
    simulation_date: date | None = None
    created_at: datetime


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
    (
        'Legacy Qi allocation schema, kept only for backward compatib'
        'ility. Momentum is the active sect budget.'
    )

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
    target_agent_id: uuid.UUID | None = None
    acting_agent_id: uuid.UUID | None = None
    research_focus: ResearchFocus | None = None
    response_kind: str | None = Field(default=None, min_length=1, max_length=40)
    occurred_at: datetime | None = None


class FoundingSituationResponseRequest(FoundingSituationResponse):
    sect_id: uuid.UUID


class SectActionPreviewRequest(BaseModel):
    action: str = Field(min_length=1)
    sect_size: int = Field(default=1, ge=1)
    efficiency_bonus: float = Field(default=0.0, ge=0.0, le=0.35)


class SectActionPreviewRead(BaseModel):
    sect_id: uuid.UUID
    action: str
    cost: float | None = None
    momentum_before: float
    momentum_after: float | None = None
    can_execute: bool
    blocking_reason: str | None = None
    timing_era: str
    estimated_return_at: datetime | None = None
    expected_outcomes: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    impacted_factions: list[str] = Field(default_factory=list)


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
    action_id: uuid.UUID | None = None
    event_id: uuid.UUID | None = None
    target_agent_id: uuid.UUID | None = None
    acting_agent_id: uuid.UUID | None = None
    research_focus: ResearchFocus | None = None
    research_timing_effect: ResearchTimingEffect | None = None
    consequence: str | None = None
    what_changed: str | None = None
    who_changed: str | None = None
    why_it_matters: str | None = None
    what_happens_next: str | None = None
    actor_reaction: str | None = None
    witness_reaction: str | None = None
    social_pressure: str | None = None
    future_hook: str | None = None
    status: str = "committed"
    timing_era: str = "developing_sect"
    expected_return_at: datetime | None = None
    completed_at: datetime | None = None
    response_kind: str | None = None
    relationship_event_id: uuid.UUID | None = None
    relationship_consequence: str | None = None

    @model_validator(mode="after")
    def valid_research_timing(self) -> "SectActionRead":
        audit = self.research_timing_effect
        if audit is not None:
            if self.action != "research" or audit.researcher_id != self.acting_agent_id:
                raise ValueError("Research timing does not match the action assignment.")
            if self.expected_return_at is None or self.expected_return_at - self.occurred_at != (
                timedelta(seconds=audit.effective_duration_seconds)
            ):
                raise ValueError("Research timing does not match the eligibility timestamp.")
        return self


class SectActionLifecycleRead(BaseModel):
    id: uuid.UUID
    sect_id: uuid.UUID
    action: str
    status: str
    timing_era: str
    submitted_at: datetime
    expected_return_at: datetime
    completed_at: datetime | None = None
    target_agent_id: uuid.UUID | None = None
    acting_agent_id: uuid.UUID | None = None
    research_focus: ResearchFocus | None = None
    research_timing_effect: ResearchTimingEffect | None = None
    event_id: uuid.UUID | None = None
    consequence: str | None = None

    @model_validator(mode="after")
    def valid_research_timing(self) -> "SectActionLifecycleRead":
        audit = self.research_timing_effect
        if audit is not None and (
            self.action != "research" or audit.researcher_id != self.acting_agent_id
        ):
            raise ValueError("Research timing does not match the action assignment.")
        if audit is not None and self.expected_return_at - self.submitted_at != timedelta(
            seconds=audit.effective_duration_seconds
        ):
            raise ValueError("Research timing does not match the eligibility timestamp.")
        return self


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
    simulation_date: date | None = None


class RelationshipOpportunityRead(BaseModel):
    source_agent_id: uuid.UUID
    target_agent_id: uuid.UUID
    old_type: RelationshipType
    new_type: RelationshipType
    score_before: int
    score_after: int
    delta: int
    hook: str


class EventConsequencesRead(BaseModel):
    event: EventRead
    linked_events: list[EventRead]
    relationships: list[RelationshipHistoryEntryRead]
    memories: list[AgentMemoryRead]
    chronicles: list[ChronicleRead]
    daily_chronicles: list[DailyChronicleSourceRead] = Field(default_factory=list)
    journals: list[AgentJournalRead]
    truncated: bool = False


class RelationshipInteractionResponse(BaseModel):
    event_id: uuid.UUID
    opportunities: list[RelationshipOpportunityRead]


def build_sect_identity_summary(raw_summary: object) -> SectIdentitySummaryRead:
    if not isinstance(raw_summary, dict):
        return SectIdentitySummaryRead()

    stage = _parse_stage(raw_summary.get("stage"))
    dominant_masteries: list[SectMasteryKind] = []
    for item in raw_summary.get("dominant_masteries", []):
        try:
            dominant_masteries.append(SectMasteryKind(item))
        except (TypeError, ValueError):
            continue

    composite_identity = raw_summary.get("composite_identity")
    support_masteries: list[SectMasteryKind] = []
    for item in raw_summary.get("support_masteries", []):
        try:
            support_masteries.append(SectMasteryKind(item))
        except (TypeError, ValueError):
            continue

    memory_interpretation = _build_memory_interpretation_read(
        raw_summary.get("memory_interpretation")
    )

    tradition_scores: dict[str, float] = {}
    raw_tradition_scores = raw_summary.get("tradition_scores", {})
    if isinstance(raw_tradition_scores, dict):
        for key, value in raw_tradition_scores.items():
            try:
                tradition_scores[str(key)] = float(value)
            except (TypeError, ValueError):
                continue
    return SectIdentitySummaryRead(
        dominant_masteries=dominant_masteries,
        composite_identity=composite_identity if isinstance(composite_identity, str) else None,
        stage=stage,
        identity_key=raw_summary.get("identity_key")
        if isinstance(raw_summary.get("identity_key"), str)
        else None,
        identity_kind=raw_summary.get("identity_kind")
        if isinstance(raw_summary.get("identity_kind"), str)
        else None,
        identity_name=raw_summary.get("identity_name")
        if isinstance(raw_summary.get("identity_name"), str)
        else None,
        tradition_score=float(raw_summary.get("tradition_score", 0.0) or 0.0),
        support_masteries=support_masteries,
        tradition_scores=tradition_scores,
        mastery_focus_tier=_parse_mastery_evolution_tier(raw_summary.get("mastery_focus_tier")),
        discovered_halls=[
            item for item in raw_summary.get("discovered_halls", []) if isinstance(item, str)
        ]
        if isinstance(raw_summary.get("discovered_halls", []), list)
        else [],
        hall_history={
            str(key): int(value)
            for key, value in (raw_summary.get("hall_history", {}) or {}).items()
            if isinstance(key, str) and isinstance(value, int) and value >= 0
        }
        if isinstance(raw_summary.get("hall_history", {}), dict)
        else {},
        discovered_schools=[
            item for item in raw_summary.get("discovered_schools", []) if isinstance(item, str)
        ]
        if isinstance(raw_summary.get("discovered_schools", []), list)
        else [],
        school_history={
            str(key): int(value)
            for key, value in (raw_summary.get("school_history", {}) or {}).items()
            if isinstance(key, str) and isinstance(value, int) and value >= 0
        }
        if isinstance(raw_summary.get("school_history", {}), dict)
        else {},
        discovered_traditions=[
            item for item in raw_summary.get("discovered_traditions", []) if isinstance(item, str)
        ]
        if isinstance(raw_summary.get("discovered_traditions", []), list)
        else [],
        memory_interpretation=memory_interpretation,
    )


def _build_memory_interpretation_read(raw: object) -> MemoryInterpretationRead | None:
    if not isinstance(raw, dict):
        return None
    status = raw.get("status")
    concept_key = raw.get("concept_key")
    evaluated_at = _parse_datetime(raw.get("evaluated_at"))
    if (
        not isinstance(status, str)
        or status not in {"none", "single", "contested"}
        or not isinstance(concept_key, str)
        or evaluated_at is None
    ):
        return None

    raw_candidates = raw.get("candidates", [])
    if not isinstance(raw_candidates, list):
        raw_candidates = []
    candidates: list[MemoryInterpretationCandidateRead] = []
    for item in raw_candidates[:2]:
        if not isinstance(item, dict) or item.get("key") not in {"living_legacy", "open_knowledge"}:
            continue
        try:
            score = int(item.get("score", 0))
        except (TypeError, ValueError, OverflowError):
            continue
        candidates.append(
            MemoryInterpretationCandidateRead(
                key=item["key"],
                score=score,
                supporting_event_ids=_parse_uuid_list(item.get("supporting_event_ids")),
                contradicting_event_ids=_parse_uuid_list(item.get("contradicting_event_ids")),
                supporting_character_ids=_parse_uuid_list(item.get("supporting_character_ids")),
                evidence_kinds=_bounded_strings(item.get("evidence_kinds"), limit=4),
            )
        )
    selected_key = candidates[0].key if status == "single" and len(candidates) == 1 else None
    return MemoryInterpretationRead(
        concept_key=concept_key,
        status=status,
        selected_key=selected_key if isinstance(selected_key, str) else None,
        candidates=candidates,
        evaluated_at=evaluated_at,
        schema_version=_safe_int(raw.get("schema_version"), default=1),
    )


def _parse_uuid_list(raw: object) -> list[uuid.UUID]:
    if not isinstance(raw, list):
        return []
    parsed: list[uuid.UUID] = []
    for item in raw[:24]:
        try:
            parsed.append(uuid.UUID(str(item)))
        except (TypeError, ValueError, AttributeError):
            continue
    return parsed


def _bounded_strings(raw: object, *, limit: int) -> list[str]:
    if not isinstance(raw, list):
        return []
    return [value for value in raw[:limit] if isinstance(value, str)]


def _safe_int(value: object, *, default: int) -> int:
    if not isinstance(value, (int, float, str)):
        return default
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return default


def build_sect_mastery_states(raw_states: object) -> list[SectMasteryStateRead]:
    if not isinstance(raw_states, dict):
        return []

    mastery_states: list[SectMasteryStateRead] = []
    for key, payload in raw_states.items():
        if not isinstance(payload, dict):
            continue
        kind_value = payload.get("kind", key)
        if not isinstance(kind_value, str):
            continue
        try:
            kind = SectMasteryKind(kind_value)
            score = float(payload.get("score", 0.0))
        except (TypeError, ValueError):
            continue

        mastery_states.append(
            SectMasteryStateRead(
                kind=kind,
                score=score,
                stage=_parse_stage(payload.get("stage")),
                evolution_tier=_parse_mastery_evolution_tier(payload.get("evolution_tier")),
                last_reinforced_at=_parse_datetime(payload.get("last_reinforced_at")),
            )
        )

    mastery_states.sort(key=lambda item: (-item.score, item.kind.value))
    return mastery_states


def build_sect_evolution_read(
    sect: "SectORM",
    *,
    recent_discoveries: list["SectEvolutionDiscoveryRead"] | None = None,
    confirmed_mentorships: Sequence[ConfirmedMentorship] = (),
    sect_discoveries: Sequence[ConfirmedSectDiscovery] = (),
    treaty_fulfillments: Sequence[ConfirmedTreatyFulfillment] = (),
) -> SectEvolutionRead:
    recent_identity_events = recent_discoveries or []
    raw_summary = getattr(sect, "evolution_identity_summary", {}) or {}
    identity_summary = build_sect_identity_summary(raw_summary)
    profile_records: list[EvidenceRecord] = []
    if isinstance(raw_summary, dict) and isinstance(raw_summary.get("evidence_records"), list):
        for raw_record in raw_summary["evidence_records"]:
            if not isinstance(raw_record, dict):
                continue
            try:
                profile_records.append(EvidenceRecord.from_dict(raw_record))
            except (KeyError, TypeError, ValueError, OverflowError):
                continue
    profile = SectEvolutionProfileRead.model_validate(
        build_sect_evolution_profile(
            sect.id,
            profile_records,
            confirmed_mentorships=confirmed_mentorships,
            sect_discoveries=sect_discoveries,
            treaty_fulfillments=treaty_fulfillments,
        ).to_dict()
    )
    return SectEvolutionRead(
        sect_id=sect.id,
        mastery_states=build_sect_mastery_states(
            getattr(sect, "evolution_mastery_states", {}) or {}
        ),
        identity_summary=identity_summary,
        profile=profile,
        identity_trend=build_sect_identity_trend(
            identity_summary, recent_identity_events=recent_identity_events
        ),
        recent_discoveries=recent_identity_events,
        recent_identity_events=recent_identity_events,
    )


def build_sect_summary(sect: "SectORM") -> SectSummary:
    identity_summary = build_sect_identity_summary(
        getattr(sect, "evolution_identity_summary", {}) or {}
    )
    return SectSummary(
        id=sect.id,
        name=sect.name,
        tier=sect.tier,
        sect_age=(
            max(1, (datetime.now(UTC).date() - sect.created_at.date()).days + 1)
            if isinstance(getattr(sect, "created_at", None), datetime)
            else None
        ),
        founding_responses_completed=getattr(sect, "founding_responses_completed", None),
        qi_current=float(getattr(sect, "qi_current", 0.0)),
        qi_lifetime_total=float(getattr(sect, "qi_lifetime_total", 0.0)),
        momentum_current=float(getattr(sect, "momentum_current", 0.0)),
        momentum_cap=float(getattr(sect, "momentum_cap", 100.0)),
        identity_summary=identity_summary,
        identity_trend=build_sect_identity_trend(identity_summary),
    )


def build_player_notification(
    event: "EventORM",
    *,
    sect_name: str,
    notification_state: "PlayerNotificationORM | None" = None,
) -> PlayerNotificationRead:
    context = (
        getattr(event, "context", {}) if isinstance(getattr(event, "context", {}), dict) else {}
    )
    stage = _parse_stage(context.get("stage"))
    prior_stage = _parse_optional_stage(context.get("prior_stage"))
    is_drift = bool(context.get("is_drift", False))
    composite_identity = (
        context.get("composite_identity")
        if isinstance(context.get("composite_identity"), str)
        else None
    )
    mastery = context.get("mastery") if isinstance(context.get("mastery"), str) else None
    identity_name = (
        context.get("identity_name") if isinstance(context.get("identity_name"), str) else None
    )
    path_label = identity_name or composite_identity or mastery
    acknowledged_at = (
        getattr(notification_state, "acknowledged_at", None)
        if notification_state is not None
        else None
    )
    dismissed_at = (
        getattr(notification_state, "dismissed_at", None)
        if notification_state is not None
        else None
    )
    return PlayerNotificationRead(
        notification_id=getattr(notification_state, "id", None)
        if notification_state is not None
        else None,
        event_id=event.id,
        sect_id=event.sect_id,
        sect_name=sect_name,
        occurred_at=event.occurred_at,
        stage=stage,
        prior_stage=prior_stage,
        notification_kind=str(context.get("discovery_type", "discovery")),
        is_drift=is_drift,
        path_label=path_label,
        headline=_notification_headline(
            sect_name=sect_name,
            path_label=path_label,
            stage=stage,
            is_drift=is_drift,
        ),
        summary=str(context.get("summary", "Sect evolution update recorded.")),
        acknowledged_at=acknowledged_at,
        dismissed_at=dismissed_at,
        unread=acknowledged_at is None and dismissed_at is None,
    )


def build_sect_identity_trend(
    identity_summary: SectIdentitySummaryRead,
    *,
    recent_identity_events: list["SectEvolutionDiscoveryRead"] | None = None,
) -> SectIdentityTrendRead:
    events = recent_identity_events or []
    if events:
        latest = events[0]
        if latest.is_drift:
            return SectIdentityTrendRead(
                direction="drifting",
                headline=latest.summary,
                source="event",
                stage=latest.stage,
                latest_event_at=latest.occurred_at,
            )
        if latest.stage in {SectEvolutionStage.DISCOVERED, SectEvolutionStage.ESTABLISHED}:
            return SectIdentityTrendRead(
                direction="revealed",
                headline=latest.summary,
                source="event",
                stage=latest.stage,
                latest_event_at=latest.occurred_at,
            )
        return SectIdentityTrendRead(
            direction="emerging",
            headline=latest.summary,
            source="event",
            stage=latest.stage,
            latest_event_at=latest.occurred_at,
        )

    labels = [_mastery_label(mastery) for mastery in identity_summary.dominant_masteries[:2]]
    if identity_summary.stage == SectEvolutionStage.LATENT:
        return SectIdentityTrendRead(
            direction="latent",
            headline="No sect identity pattern has surfaced yet.",
            source="summary",
            stage=identity_summary.stage,
        )
    if (
        identity_summary.composite_identity
        and identity_summary.stage == SectEvolutionStage.STRONG
        and len(labels) >= 2
    ):
        return SectIdentityTrendRead(
            direction="emerging",
            headline=f"Composite identity forming around {' and '.join(labels)} traditions.",
            source="summary",
            stage=identity_summary.stage,
        )
    if identity_summary.identity_name and identity_summary.stage in {
        SectEvolutionStage.DISCOVERED,
        SectEvolutionStage.ESTABLISHED,
    }:
        return SectIdentityTrendRead(
            direction="revealed",
            headline=f"The sect is now known as {identity_summary.identity_name}.",
            source="summary",
            stage=identity_summary.stage,
        )
    if identity_summary.composite_identity and identity_summary.stage in {
        SectEvolutionStage.DISCOVERED,
        SectEvolutionStage.ESTABLISHED,
    }:
        return SectIdentityTrendRead(
            direction="revealed",
            headline=f"The sect is now known as {identity_summary.composite_identity}.",
            source="summary",
            stage=identity_summary.stage,
        )
    if labels and identity_summary.stage in {SectEvolutionStage.RISING, SectEvolutionStage.STRONG}:
        adjective = "rising" if identity_summary.stage == SectEvolutionStage.RISING else "strong"
        return SectIdentityTrendRead(
            direction="emerging",
            headline=f"A {adjective} {labels[0]} pattern is shaping the sect.",
            source="summary",
            stage=identity_summary.stage,
        )
    if labels and identity_summary.stage in {
        SectEvolutionStage.DISCOVERED,
        SectEvolutionStage.ESTABLISHED,
    }:
        return SectIdentityTrendRead(
            direction="revealed",
            headline=f"The sect is now plainly known for its {labels[0]} tradition.",
            source="summary",
            stage=identity_summary.stage,
        )
    return SectIdentityTrendRead(
        direction="latent",
        headline="No sect identity pattern has surfaced yet.",
        source="summary",
        stage=identity_summary.stage,
    )


def _mastery_label(mastery: SectMasteryKind) -> str:
    labels = {
        SectMasteryKind.SWORD: "sword",
        SectMasteryKind.FIRE: "fire",
        SectMasteryKind.BEAST: "beast",
        SectMasteryKind.SHADOW: "shadow",
        SectMasteryKind.SCHOLAR: "scholarly",
        SectMasteryKind.DIPLOMACY: "diplomatic",
        SectMasteryKind.ALCHEMY: "alchemical",
        SectMasteryKind.DEFENSE: "defensive",
    }
    return labels.get(mastery, mastery.value.replace("_", " "))


def _parse_mastery_evolution_tier(value: object) -> MasteryEvolutionTier:
    if not isinstance(value, str):
        return MasteryEvolutionTier.INDIVIDUAL
    try:
        return MasteryEvolutionTier(value)
    except (TypeError, ValueError):
        return MasteryEvolutionTier.INDIVIDUAL


def _parse_stage(value: object) -> SectEvolutionStage:
    if not isinstance(value, str):
        return SectEvolutionStage.LATENT
    try:
        return SectEvolutionStage(value)
    except (TypeError, ValueError):
        return SectEvolutionStage.LATENT


def _parse_optional_stage(value: object) -> SectEvolutionStage | None:
    if not isinstance(value, str):
        return None
    try:
        return SectEvolutionStage(value)
    except (TypeError, ValueError):
        return None


def _notification_headline(
    *,
    sect_name: str,
    path_label: str | None,
    stage: SectEvolutionStage,
    is_drift: bool,
) -> str:
    if is_drift and path_label is not None:
        return f"{sect_name} is drifting from {path_label}."
    if path_label is not None and stage in {
        SectEvolutionStage.DISCOVERED,
        SectEvolutionStage.ESTABLISHED,
    }:
        return f"{sect_name} has evolved into the {path_label} path."
    if path_label is not None:
        return f"{sect_name} is moving toward the {path_label} path."
    return f"{sect_name} has a new sect evolution update."


def _parse_datetime(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None
