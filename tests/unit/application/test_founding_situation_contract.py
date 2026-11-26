from __future__ import annotations

import uuid

import pytest
from pydantic import ValidationError

from wuxia.application.founding_situation_contract import (
    EvidenceCandidateV1,
    FoundingSituationResponse,
    FoundingSituationRoot,
    RecordReviewLifecyclePayload,
    ValidatedEvidenceV1,
)
from wuxia.application.founding_situation_service import founding_response_facts
from wuxia.domain.event_sourcing.events import EventKind
from wuxia.domain.events.models import EventType


def _root() -> FoundingSituationRoot:
    return FoundingSituationRoot(
        schema_version=1,
        situation_key="founding.courtyard_record.v1",
        record_key="courtyard_drill_record",
        claimant_agent_id=uuid.uuid4(),
        elder_agent_id=uuid.uuid4(),
        claim_kind="important_detail_omitted",
        elder_position="review_before_amendment",
        unresolved_question="Should the shared courtyard account include the disciple's "
        'correction?',
    )


def test_root_is_versioned_and_requires_two_distinct_people() -> None:
    root = _root()

    assert root.claimant_agent_id != root.elder_agent_id
    with pytest.raises(ValidationError, match="different people"):
        FoundingSituationRoot(
            **{
                **root.model_dump(),
                "elder_agent_id": root.claimant_agent_id,
            }
        )


def test_initial_response_cannot_claim_review_or_truth() -> None:
    response = FoundingSituationResponse(
        schema_version=1,
        situation_key="founding.courtyard_record.v1",
        root_event_id=uuid.uuid4(),
        response_kind="record_both_accounts",
    )

    assert response.review_disposition is None


@pytest.mark.parametrize("response_kind", ["record_both_accounts", "defer_for_review"])
def test_initial_responses_reject_review_disposition(response_kind: str) -> None:
    with pytest.raises(ValidationError, match="review completion may declare"):
        FoundingSituationResponse(
            schema_version=1,
            situation_key="founding.courtyard_record.v1",
            root_event_id=uuid.uuid4(),
            response_kind=response_kind,
            review_disposition="dispute_preserved",
        )


def test_contract_rejects_unsupported_corroboration_outcome() -> None:
    with pytest.raises(ValidationError, match="Input should be"):
        FoundingSituationResponse(
            schema_version=1,
            situation_key="founding.courtyard_record.v1",
            root_event_id=uuid.uuid4(),
            response_kind="complete_review",
            review_disposition="correction_corroborated",
        )


def test_review_completion_can_be_independent_of_dispute_disposition() -> None:
    response = FoundingSituationResponse(
        schema_version=1,
        situation_key="founding.courtyard_record.v1",
        root_event_id=uuid.uuid4(),
        response_kind="complete_review",
    )

    assert response.review_disposition is None


def test_dispute_preservation_can_be_independent_of_review_completion() -> None:
    response = FoundingSituationResponse(
        schema_version=1,
        situation_key="founding.courtyard_record.v1",
        root_event_id=uuid.uuid4(),
        response_kind="dispute_preserved",
    )

    assert response.response_kind == "dispute_preserved"


def test_evidence_candidate_is_not_a_validated_certificate() -> None:
    candidate = EvidenceCandidateV1(
        source_event_ids=(uuid.uuid4(),),
        predicate_id="discovery_evidence_v1",
        predicate_version=1,
    )

    assert not hasattr(candidate, "source_family")
    assert not hasattr(candidate, "validated_at_simulation_date")


def test_validated_evidence_accepts_canonical_event_store_source_family() -> None:
    evidence = ValidatedEvidenceV1(
        evidence_id=uuid.uuid4(),
        sect_id=uuid.uuid4(),
        root_event_id=uuid.uuid4(),
        deferred_response_event_id=uuid.uuid4(),
        completion_event_id=uuid.uuid4(),
        source_event_ids=(uuid.uuid4(),),
        source_families=(EventKind.SITE_CREATED.value,),
        predicate_id="historical_site_origin_v1",
        predicate_version=1,
        validator_version=1,
        validated_at_simulation_date="2026-11-05",
        validation_digest="a" * 64,
    )

    assert evidence.source_families == (EventKind.SITE_CREATED.value,)


def test_validated_evidence_is_allowed_only_on_completed_lifecycle_payload() -> None:
    evidence = ValidatedEvidenceV1(
        evidence_id=uuid.uuid4(),
        sect_id=uuid.uuid4(),
        root_event_id=uuid.uuid4(),
        deferred_response_event_id=uuid.uuid4(),
        completion_event_id=uuid.uuid4(),
        source_event_ids=(uuid.uuid4(),),
        source_families=(EventType.DISCOVERY.value,),
        predicate_id="discovery_evidence_v1",
        predicate_version=1,
        validator_version=1,
        validated_at_simulation_date="2026-11-05",
        validation_digest="b" * 64,
    )
    root_event_id = uuid.uuid4()
    deferred_response_event_id = uuid.uuid4()
    claimant_agent_id = uuid.uuid4()
    elder_agent_id = uuid.uuid4()

    completed = RecordReviewLifecyclePayload(
        event_type=EventType.RECORD_REVIEW_COMPLETED,
        root_event_id=root_event_id,
        deferred_response_event_id=deferred_response_event_id,
        situation_key="founding.courtyard_record.v1",
        policy_version=1,
        simulation_date="2026-11-05",
        claimant_agent_id=claimant_agent_id,
        elder_agent_id=elder_agent_id,
        validated_evidence=evidence,
    )

    assert completed.validated_evidence == evidence
    with pytest.raises(ValidationError, match="only to review completion"):
        RecordReviewLifecyclePayload(
            event_type=EventType.RECORD_REVIEW_REQUESTED,
            root_event_id=root_event_id,
            deferred_response_event_id=deferred_response_event_id,
            situation_key="founding.courtyard_record.v1",
            policy_version=1,
            simulation_date="2026-11-05",
            claimant_agent_id=claimant_agent_id,
            elder_agent_id=elder_agent_id,
            validated_evidence=evidence,
        )


def test_immediate_completion_payload_can_omit_daily_request() -> None:
    payload = RecordReviewLifecyclePayload(
        event_type=EventType.RECORD_REVIEW_COMPLETED,
        root_event_id=uuid.uuid4(),
        deferred_response_event_id=uuid.uuid4(),
        situation_key="founding.courtyard_record.v1",
        policy_version=1,
        simulation_date="2026-11-05",
        claimant_agent_id=uuid.uuid4(),
        elder_agent_id=uuid.uuid4(),
    )

    assert payload.request_event_id is None


def test_blocked_lifecycle_payload_requires_request() -> None:
    with pytest.raises(ValidationError, match="blocked lifecycle event requires"):
        RecordReviewLifecyclePayload(
            event_type=EventType.RECORD_REVIEW_BLOCKED,
            root_event_id=uuid.uuid4(),
            deferred_response_event_id=uuid.uuid4(),
            situation_key="founding.courtyard_record.v1",
            policy_version=1,
            simulation_date="2026-11-05",
            claimant_agent_id=uuid.uuid4(),
            elder_agent_id=uuid.uuid4(),
            blocker_code="required_source_unavailable",
        )


@pytest.mark.parametrize(
    ("response_kind", "review_disposition", "expected_status", "expected_phrase"),
    [
        ("record_both_accounts", None, "disputed_accounts_preserved", "neither claim is confirmed"),
        ("defer_for_review", None, "correction_pending_review", "it is not rejected"),
        (
            "complete_review",
            "dispute_preserved",
            "review_completed",
            "disagreement remains unresolved",
        ),
    ],
)
def test_record_response_facts_preserve_uncertainty(
    response_kind: str,
    review_disposition: str | None,
    expected_status: str,
    expected_phrase: str,
) -> None:
    response = FoundingSituationResponse(
        schema_version=1,
        situation_key="founding.courtyard_record.v1",
        root_event_id=uuid.uuid4(),
        response_kind=response_kind,
        review_disposition=review_disposition,
    )

    facts = founding_response_facts(response, claimant_name="Mei")

    assert facts["record_status"] == expected_status
    assert expected_phrase in facts["consequence"].lower()
