"""Sect evidence: history, not final capability totals, determines interpretations."""

from __future__ import annotations

import uuid
from dataclasses import replace
from datetime import UTC, datetime

from wuxia.application.backend_services import (
    _deserialize_identity_summary,
    _serialize_identity_summary,
)
from wuxia.domain.events.models import RECORD_REVIEW_EVENT_TYPES, EventType
from wuxia.domain.sect.evidence import (
    MAX_EVIDENCE_RECORDS,
    ConfirmedMentorship,
    ConfirmedSectDiscovery,
    ConfirmedTreatyFulfillment,
    EvidenceKind,
    EvidenceRecord,
    InterpretationStatus,
    append_evidence,
    build_sect_evolution_profile,
    evaluate_memory_interpretation,
    evidence_digest,
    extract_event_evidence,
)
from wuxia.domain.sect.models import SectIdentitySummary

WHEN = datetime(2026, 10, 1, tzinfo=UTC)
ACTORS = tuple(uuid.UUID(int=i) for i in range(1, 5))


def _evidence(
    event: int,
    actor: int,
    kind: EvidenceKind,
    qualifier: str = "",
    contribution: int = 1,
) -> EvidenceRecord:
    event_id = str(uuid.UUID(int=100 + event))
    actor_id = str(ACTORS[actor - 1])
    return EvidenceRecord(
        evidence_id=f"e{event}-{actor}-{kind.value}-{qualifier}",
        kind=kind,
        event_id=event_id,
        actor_id=actor_id,
        actor_role="actor",
        qualifier=qualifier,
        contribution=contribution,
        occurred_at=WHEN.isoformat(),
    )


def living_legacy_history() -> tuple[EvidenceRecord, ...]:
    return (
        _evidence(1, 1, EvidenceKind.LOSS, "founder_death", 2),
        _evidence(2, 1, EvidenceKind.PRESERVATION, "archive_sealed", 2),
        _evidence(3, 2, EvidenceKind.KNOWLEDGE, "recovered", 2),
        _evidence(4, 2, EvidenceKind.MEMORY, "recalled_journal", 2),
        _evidence(5, 3, EvidenceKind.MEMORY, "mentorship", 1),
    )


def open_knowledge_history() -> tuple[EvidenceRecord, ...]:
    return (
        _evidence(11, 1, EvidenceKind.KNOWLEDGE, "public", 2),
        _evidence(12, 2, EvidenceKind.KNOWLEDGE, "debate", 2),
        _evidence(13, 3, EvidenceKind.MEMORY, "shared_record", 2),
        _evidence(14, 4, EvidenceKind.KNOWLEDGE, "teaching", 1),
    )


def test_record_review_lifecycle_types_never_become_sect_history_evidence():
    agent_id = uuid.uuid4()
    for index, event_type in enumerate(
        sorted(RECORD_REVIEW_EVENT_TYPES, key=lambda item: item.value)
    ):
        evidence = extract_event_evidence(
            event_id=uuid.UUID(int=800 + index),
            event_type=event_type.value,
            context={"evidence_types": ["knowledge"], "evidence_qualifier": "research"},
            participant_ids=((agent_id, "initiator"),),
            memory_sources=((agent_id, "procedural", 0.9),),
            occurred_at=WHEN,
        )

        assert evidence == ()


def test_equal_capability_scores_do_not_collapse_distinct_histories() -> None:
    # Capability is intentionally equal; interpretation consumes evidence, not this profile.
    final_capabilities_a = {"knowledge": 70, "mastery": 65}
    final_capabilities_b = {"knowledge": 70, "mastery": 65}
    assert final_capabilities_a == final_capabilities_b

    legacy = evaluate_memory_interpretation(living_legacy_history(), evaluated_at=WHEN)
    open_knowledge = evaluate_memory_interpretation(open_knowledge_history(), evaluated_at=WHEN)

    assert legacy.status is InterpretationStatus.SINGLE
    assert legacy.selected_key == "living_legacy"
    assert open_knowledge.status is InterpretationStatus.SINGLE
    assert open_knowledge.selected_key == "open_knowledge"


def test_partial_profile_counts_only_initiated_committed_research_evidence():
    first = replace(
        _evidence(20, 1, EvidenceKind.KNOWLEDGE, "research"),
        actor_role="initiator",
    )
    second = replace(
        _evidence(21, 2, EvidenceKind.KNOWLEDGE, "research", contribution=3),
        actor_role="initiator",
    )
    target_only = replace(
        _evidence(22, 3, EvidenceKind.KNOWLEDGE, "research"),
        actor_role="target",
    )
    other_knowledge = replace(
        _evidence(23, 4, EvidenceKind.KNOWLEDGE, "archive_recovered"),
        actor_role="initiator",
    )
    sect_id = uuid.UUID(int=500)

    profile = build_sect_evolution_profile(
        sect_id,
        (other_knowledge, target_only, second, first, first),
    )

    metric = profile.research_profile["investigations_completed"]
    assert profile.sect_id == str(sect_id)
    assert profile.source_scope == "bounded_evidence_ledger"
    assert metric.value == 2
    assert metric.unit == "committed_research_events"
    assert [source.source_id for source in metric.sources] == [first.event_id, second.event_id]
    assert all(
        source.profile_field == "research_profile.investigations_completed"
        for source in metric.sources
    )
    assert "relationship_profile.internal_conflict" in profile.unavailable_fields
    assert (
        profile.to_dict()
        == build_sect_evolution_profile(
            sect_id, (first, second, target_only, other_knowledge)
        ).to_dict()
    )


def test_empty_profile_has_no_generated_wall_clock_timestamp():
    profile = build_sect_evolution_profile(uuid.UUID(int=501), ())
    assert profile.as_of is None
    assert profile.research_profile["investigations_completed"].value == 0
    assert profile.research_profile["investigations_completed"].sources == ()


def test_profile_counts_distinct_confirmed_mentorship_pairs_with_provenance():
    sect_id = uuid.UUID(int=600)
    event_id = uuid.UUID(int=601)
    mentor_id = uuid.UUID(int=602)
    disciple_id = uuid.UUID(int=603)
    mentorship = ConfirmedMentorship(
        relationship_id=uuid.UUID(int=604),
        source_event_id=event_id,
        mentor_id=mentor_id,
        disciple_id=disciple_id,
        occurred_at=WHEN.isoformat(),
    )

    profile = build_sect_evolution_profile(
        sect_id,
        (),
        confirmed_mentorships=(mentorship, mentorship),
    )

    metric = profile.relationship_profile["mentorship_density"]
    assert metric.value == 1
    assert metric.unit == "confirmed_mentor_disciple_pairs"
    assert metric.sources[0].source_id == str(mentorship.relationship_id)
    assert metric.sources[0].source_event_id == str(event_id)
    assert metric.sources[0].actor_id == str(mentor_id)
    assert metric.sources[0].related_actor_ids == (str(disciple_id),)


def test_profile_counts_only_allowlisted_nondrift_sect_discovery_transitions():
    source_event_id = uuid.UUID(int=701)
    valid = ConfirmedSectDiscovery(
        event_id=uuid.UUID(int=702),
        source_event_id=source_event_id,
        discovery_type="hall",
        stage="discovered",
        is_drift=False,
        occurred_at=WHEN.isoformat(),
    )
    candidates = (
        valid,
        replace(
            valid, event_id=uuid.UUID(int=703), discovery_type="composite", stage="established"
        ),
        replace(valid, event_id=uuid.UUID(int=704), discovery_type="mastery_drift", is_drift=True),
        replace(valid, event_id=uuid.UUID(int=705), discovery_type="arrival", is_drift=False),
        replace(valid, event_id=uuid.UUID(int=706), stage="latent"),
        valid,
    )
    sect_id = uuid.UUID(int=700)

    profile = build_sect_evolution_profile(sect_id, (), sect_discoveries=candidates)
    metric = profile.discovery_profile["discoveries_made"]
    assert metric.value == 2
    assert [source.source_id for source in metric.sources] == [
        str(valid.event_id),
        str(uuid.UUID(int=703)),
    ]
    assert all(source.source_type == "sect_evolution_discovery" for source in metric.sources)
    assert all(source.source_event_id == str(source_event_id) for source in metric.sources)
    assert metric.breakdown == {"composite.established": 1, "hall.discovered": 1}
    assert metric.sources[0].attributes == {"discovery_type": "hall", "stage": "discovered"}
    assert "discovery_profile.rediscoveries" in profile.unavailable_fields
    assert profile == build_sect_evolution_profile(
        sect_id, (), sect_discoveries=reversed(candidates)
    )


def test_discovery_profile_is_bounded_to_latest_256_sources():
    discoveries = tuple(
        ConfirmedSectDiscovery(
            event_id=uuid.UUID(int=10_000 + index),
            source_event_id=uuid.UUID(int=20_000 + index),
            discovery_type="hall",
            stage="discovered",
            is_drift=False,
            occurred_at=datetime.fromtimestamp(index, tz=UTC).isoformat(),
        )
        for index in range(257)
    )
    profile = build_sect_evolution_profile(uuid.UUID(int=999), (), sect_discoveries=discoveries)
    metric = profile.discovery_profile["discoveries_made"]
    assert metric.value == 256
    assert len(metric.sources) == 256
    assert metric.sources[0].source_id == str(uuid.UUID(int=10_001))
    assert metric.sources[-1].source_id == str(uuid.UUID(int=10_256))
    assert profile.source_scope == "bounded_sect_discovery_events"


def test_profile_counts_only_owned_supported_treaty_fulfillments_once():
    sect_id = uuid.UUID(int=1001)
    counterpart_id = uuid.UUID(int=1002)
    treaty_id = uuid.UUID(int=1003)
    event_id = uuid.UUID(int=1004)
    fulfilled = ConfirmedTreatyFulfillment(
        treaty_id=treaty_id,
        event_id=event_id,
        sect_id=sect_id,
        counterpart_sect_id=counterpart_id,
        treaty_kind="research_union",
        occurred_at=WHEN.isoformat(),
    )
    wrong_owner = replace(fulfilled, treaty_id=uuid.UUID(int=1005), sect_id=uuid.UUID(int=1006))
    unsupported = replace(fulfilled, treaty_id=uuid.UUID(int=1007), treaty_kind="invented_treaty")

    profile = build_sect_evolution_profile(
        sect_id,
        (),
        treaty_fulfillments=(fulfilled, fulfilled, wrong_owner, unsupported),
    )

    metric = profile.diplomacy_profile["treaties_fulfilled"]
    assert metric.value == 1
    assert metric.unit == "fulfilled_treaties"
    assert metric.breakdown == {"research_union": 1}
    assert metric.sources[0].source_id == str(treaty_id)
    assert metric.sources[0].source_event_id == str(event_id)
    assert metric.sources[0].related_actor_ids == (str(counterpart_id),)
    changed_event = replace(fulfilled, event_id=uuid.UUID(int=1008))
    changed_profile = build_sect_evolution_profile(
        sect_id,
        (),
        treaty_fulfillments=(changed_event,),
    )
    assert changed_profile.source_digest != profile.source_digest


def test_history_support_is_auditable_by_event_and_character() -> None:
    outcome = evaluate_memory_interpretation(living_legacy_history(), evaluated_at=WHEN)
    (candidate,) = outcome.candidates
    assert candidate.supporting_event_ids == tuple(
        str(uuid.UUID(int=n)) for n in (101, 102, 103, 104, 105)
    )
    assert candidate.supporting_character_ids == tuple(str(actor) for actor in ACTORS[:3])
    assert set(candidate.evidence_kinds) == {kind.value for kind in EvidenceKind}


def test_conflicting_histories_preserve_both_interpretations_as_contested() -> None:
    records = (*living_legacy_history(), *open_knowledge_history())
    outcome = evaluate_memory_interpretation(records, evaluated_at=WHEN)

    assert outcome.status is InterpretationStatus.CONTESTED
    assert outcome.selected_key is None
    assert {candidate.key for candidate in outcome.candidates} == {
        "living_legacy",
        "open_knowledge",
    }
    open_candidate = next(c for c in outcome.candidates if c.key == "open_knowledge")
    assert set(open_candidate.contradicting_event_ids) == {
        str(uuid.UUID(int=101)),
        str(uuid.UUID(int=102)),
    }


def test_missing_evidence_does_not_make_an_interpretation() -> None:
    outcome = evaluate_memory_interpretation(
        (_evidence(1, 1, EvidenceKind.KNOWLEDGE, "public"),), evaluated_at=WHEN
    )
    assert outcome.status is InterpretationStatus.NONE
    assert outcome.candidates == ()


def test_event_evidence_ids_are_stable_and_tags_are_allowlisted() -> None:
    event_id = uuid.UUID(int=777)
    args = dict(
        event_id=event_id,
        event_type=EventType.DEATH.value,
        context={
            "evidence_types": ["preservation", "knowledge", "invented_concept"],
            "evidence_qualifier": "archive_recovered",
        },
        participant_ids=tuple((actor, "witness") for actor in ACTORS[:2]),
        memory_sources=((ACTORS[1], "revelation", 0.8),),
        occurred_at=WHEN,
    )
    first = extract_event_evidence(**args)
    replay = extract_event_evidence(**args)
    assert first == replay
    assert {item.kind for item in first} == {
        EvidenceKind.LOSS,
        EvidenceKind.PRESERVATION,
        EvidenceKind.KNOWLEDGE,
        EvidenceKind.MEMORY,
    }
    assert all(item.event_id == str(event_id) for item in first)
    assert all(item.actor_id in {str(a) for a in ACTORS[:2]} for item in first)
    role_evidence = extract_event_evidence(
        event_id=event_id,
        event_type=EventType.DEATH.value,
        context=None,
        participant_ids=((ACTORS[0], "target"),),
        occurred_at=WHEN,
    )
    assert role_evidence[0].kind is EvidenceKind.LOSS
    assert role_evidence[0].actor_id is None
    assert role_evidence[0].actor_role == "record"


def test_generic_discovery_events_do_not_create_knowledge_evidence() -> None:
    records = extract_event_evidence(
        event_id=uuid.UUID(int=780),
        event_type=EventType.DISCOVERY.value,
        context={"system": "arrival", "arrival_kind": "visitor"},
        participant_ids=((ACTORS[0], "witness"),),
        occurred_at=WHEN,
    )

    assert records == ()


def test_scheduled_expedition_metadata_does_not_create_knowledge_evidence() -> None:
    records = extract_event_evidence(
        event_id=uuid.UUID(int=783),
        event_type=EventType.DISCOVERY.value,
        context={
            "system": "sect_action_lifecycle",
            "action": "grouped_expedition",
            "resolution_mode": "scheduled",
            "consequence": "The expedition returned to the sect.",
        },
        participant_ids=((ACTORS[0], "initiator"),),
        occurred_at=WHEN,
    )

    assert records == ()


def test_death_evidence_uses_witness_not_deceased_target() -> None:
    records = extract_event_evidence(
        event_id=uuid.UUID(int=782),
        event_type=EventType.DEATH.value,
        context=None,
        participant_ids=(
            (ACTORS[0], "target"),
            (ACTORS[1], "witness"),
        ),
        occurred_at=WHEN,
    )

    assert len(records) == 1
    assert records[0].kind is EvidenceKind.LOSS
    assert records[0].actor_id == str(ACTORS[1])
    assert records[0].actor_role == "witness"


def test_explicit_knowledge_tag_requires_structured_producer_fields() -> None:
    records = extract_event_evidence(
        event_id=uuid.UUID(int=781),
        event_type=EventType.DISCOVERY.value,
        context={
            "system": "sect_research",
            "evidence_types": ["knowledge"],
            "evidence_qualifier": "archive_research",
        },
        participant_ids=((ACTORS[0], "initiator"),),
        occurred_at=WHEN,
    )

    assert len(records) == 1
    assert records[0].kind is EvidenceKind.KNOWLEDGE
    assert records[0].qualifier == "archive_research"
    assert records[0].actor_id == str(ACTORS[0])


def test_event_evidence_rejects_malformed_producer_payloads() -> None:
    event_id = uuid.UUID(int=778)
    records = extract_event_evidence(
        event_id=event_id,
        event_type=EventType.DISCOVERY.value,
        context={
            "knowledge_mode": "the elders discovered an ancient secret",
            "evidence_types": ["knowledge", "loss"],
            "evidence_qualifier": "the archive was recovered by brave disciples",
        },
        participant_ids=(
            (ACTORS[0], "invented_role"),
            (ACTORS[1], "initiator"),
        ),
        memory_sources=(
            (ACTORS[2], "model_generated_memory", 0.9),
            (ACTORS[3], "revelation", float("nan")),
        ),
        occurred_at=WHEN,
    )

    assert records == ()


def test_evidence_tags_require_json_array_and_bounded_cardinality() -> None:
    event_id = uuid.UUID(int=779)
    common = {
        "event_id": event_id,
        "event_type": EventType.RITUAL.value,
        "participant_ids": ((ACTORS[0], "witness"),),
        "occurred_at": WHEN,
    }

    scalar = extract_event_evidence(
        **common,
        context={"evidence_types": "loss", "evidence_qualifier": "ritual"},
    )
    oversized = extract_event_evidence(
        **common,
        context={
            "evidence_types": ["loss"] * 9,
            "evidence_qualifier": "ritual",
        },
    )

    assert scalar == ()
    assert oversized == ()


def test_evidence_merge_is_idempotent_sorted_and_bounded() -> None:
    original = living_legacy_history()
    merged = append_evidence(original, (*original, _evidence(6, 4, EvidenceKind.MEMORY)))
    assert merged == append_evidence(merged, original)
    assert tuple(r.evidence_id for r in merged) == tuple(
        r.evidence_id for r in sorted(merged, key=lambda r: (r.occurred_at, r.evidence_id))
    )
    assert evidence_digest(merged) == evidence_digest(tuple(reversed(merged)))
    many = tuple(_evidence(index, (index % 4) + 1, EvidenceKind.MEMORY) for index in range(1, 300))
    bounded = append_evidence((), many)
    assert len(bounded) == MAX_EVIDENCE_RECORDS
    assert bounded == tuple(
        sorted(many, key=lambda r: (r.occurred_at, r.evidence_id))[-MAX_EVIDENCE_RECORDS:]
    )


def test_identity_json_round_trip_and_legacy_defaults() -> None:
    records = living_legacy_history()
    interpretation = evaluate_memory_interpretation(records, evaluated_at=WHEN)
    summary = SectIdentitySummary(
        evidence_records=records,
        memory_interpretation=interpretation,
    )

    restored = _deserialize_identity_summary(_serialize_identity_summary(summary))
    legacy = _deserialize_identity_summary({"stage": "latent"})

    assert restored.evidence_records == records
    assert restored.memory_interpretation == interpretation
    assert legacy.evidence_records == ()
    assert legacy.memory_interpretation is None
