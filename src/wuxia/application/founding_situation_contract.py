from __future__ import annotations

import uuid
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, model_validator

from wuxia.domain.event_sourcing.events import RECORD_REVIEW_EVENT_KINDS
from wuxia.domain.events.models import RECORD_REVIEW_EVENT_TYPES, EventType

SituationKey = Literal["founding.courtyard_record.v1"]
FoundingResponseKind = Literal[
    "record_both_accounts",
    "defer_for_review",
    "complete_review",
    "dispute_preserved",
    "abandon_review",
]
ReviewDisposition = Literal["dispute_preserved",]
RecordReviewEventType = Literal[
    EventType.RECORD_REVIEW_REQUESTED,
    EventType.RECORD_REVIEW_COMPLETED,
    EventType.RECORD_REVIEW_BLOCKED,
    EventType.RECORD_REVIEW_ABANDONED,
]
EvidencePredicateId = Literal[
    "discovery_evidence_v1",
    "discovery_contest_v1",
    "historical_site_origin_v1",
    "tradition_evidence_v1",
    "sect_evolution_v1",
    "legendary_evidence_v1",
    "world_history_evidence_v1",
]
ReviewBlockerCode = Literal["required_source_unavailable"]
_REVIEW_EVENT_FAMILIES = RECORD_REVIEW_EVENT_TYPES | RECORD_REVIEW_EVENT_KINDS


class FoundingSituationRoot(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: StrictInt = Field(ge=1, le=1)
    situation_key: SituationKey
    record_key: Literal["courtyard_drill_record"]
    claimant_agent_id: uuid.UUID
    elder_agent_id: uuid.UUID
    claim_kind: Literal["important_detail_omitted"]
    elder_position: Literal["review_before_amendment"]
    unresolved_question: Literal[
        "Should the shared courtyard account include the disciple's correction?"
    ]
    follow_up_policy: Literal["claimant_requests_review_once"] | None = None
    follow_up_policy_version: StrictInt | None = Field(default=None, ge=1, le=1)

    @model_validator(mode="after")
    def validate_people(self) -> FoundingSituationRoot:
        if self.claimant_agent_id == self.elder_agent_id:
            raise ValueError("The claimant and elder must be different people.")
        if (self.follow_up_policy is None) != (self.follow_up_policy_version is None):
            raise ValueError("A follow-up policy and its version must be declared together.")
        return self


class FoundingSituationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: StrictInt = Field(ge=1, le=1)
    situation_key: SituationKey
    root_event_id: uuid.UUID
    response_kind: FoundingResponseKind
    review_disposition: ReviewDisposition | None = None

    @model_validator(mode="after")
    def validate_review(self) -> FoundingSituationResponse:
        if self.review_disposition is not None and self.response_kind != "complete_review":
            raise ValueError("Only an explicit review completion may declare a disposition.")
        return self


class EvidenceCandidateV1(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal[1] = 1
    source_event_ids: tuple[uuid.UUID, ...] = Field(min_length=1, max_length=32)
    predicate_id: EvidencePredicateId
    predicate_version: StrictInt = Field(ge=1)

    @model_validator(mode="after")
    def validate_sources(self) -> EvidenceCandidateV1:
        if len(set(self.source_event_ids)) != len(self.source_event_ids):
            raise ValueError("Evidence candidate source event IDs must be unique.")
        return self


class ValidatedEvidenceV1(BaseModel):
    """Validator-issued certificate; never accept this model from an API request."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal[1] = 1
    evidence_id: uuid.UUID
    sect_id: uuid.UUID
    root_event_id: uuid.UUID
    deferred_response_event_id: uuid.UUID
    request_event_id: uuid.UUID | None = None
    completion_event_id: uuid.UUID
    source_event_ids: tuple[uuid.UUID, ...] = Field(min_length=1, max_length=32)
    source_families: tuple[str, ...] = Field(min_length=1, max_length=32)
    predicate_id: EvidencePredicateId
    predicate_version: StrictInt = Field(ge=1)
    validator_version: StrictInt = Field(ge=1)
    validated_at_simulation_date: date
    validation_digest: str = Field(pattern=r"^[0-9a-f]{64}$")

    @model_validator(mode="after")
    def validate_certificate_shape(self) -> ValidatedEvidenceV1:
        if len(set(self.source_event_ids)) != len(self.source_event_ids):
            raise ValueError("Validated evidence source event IDs must be unique.")
        if len(self.source_families) != len(self.source_event_ids):
            raise ValueError("Validated evidence must name each resolved source family.")
        if any(
            family in {item.value for item in _REVIEW_EVENT_FAMILIES}
            for family in self.source_families
        ):
            raise ValueError("Review lifecycle events cannot be evidence source families.")
        return self


class RecordReviewLifecyclePayload(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal[1] = 1
    event_type: RecordReviewEventType
    root_event_id: uuid.UUID
    deferred_response_event_id: uuid.UUID
    request_event_id: uuid.UUID | None = None
    situation_key: SituationKey
    policy_version: StrictInt = Field(ge=1)
    simulation_date: date
    claimant_agent_id: uuid.UUID
    elder_agent_id: uuid.UUID
    blocker_code: ReviewBlockerCode | None = None
    validated_evidence: ValidatedEvidenceV1 | None = None

    @model_validator(mode="after")
    def validate_transition_payload(self) -> RecordReviewLifecyclePayload:
        is_request = self.event_type == EventType.RECORD_REVIEW_REQUESTED
        is_blocked = self.event_type == EventType.RECORD_REVIEW_BLOCKED
        is_completed = self.event_type == EventType.RECORD_REVIEW_COMPLETED
        if is_request and self.request_event_id is not None:
            raise ValueError("A request event cannot cite a prior request event ID.")
        if is_blocked and self.request_event_id is None:
            raise ValueError("A blocked lifecycle event requires a request event ID.")
        if is_blocked != (self.blocker_code is not None):
            raise ValueError("Only blocked review events require a blocker code.")
        if not is_completed and self.validated_evidence is not None:
            raise ValueError("Validated evidence may be attached only to review completion.")
        if self.claimant_agent_id == self.elder_agent_id:
            raise ValueError("The claimant and elder must be different people.")
        return self
