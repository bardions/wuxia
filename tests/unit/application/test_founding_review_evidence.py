from __future__ import annotations

import uuid
from datetime import date

import pytest

from wuxia.application.founding_review_evidence import EvidenceValidator
from wuxia.application.founding_situation_contract import EvidenceCandidateV1
from wuxia.domain.events.models import EventType
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.world_events import WorldEventORM


class _Session:
    def __init__(
        self, *, events: dict[uuid.UUID, EventORM], world_events: dict[uuid.UUID, WorldEventORM]
    ):
        self.events = events
        self.world_events = world_events
        self.agent_ids = set()
        self.root_agent_ids = set()
        self.participants = {}
        for event in events.values():
            situation = (event.context or {}).get("founding_situation")
            if not isinstance(situation, dict):
                continue
            people = {
                uuid.UUID(situation["claimant_agent_id"]),
                uuid.UUID(situation["elder_agent_id"]),
            }
            self.agent_ids.update(people)
            self.root_agent_ids.update(people)
            self.participants[event.id] = [
                (uuid.UUID(situation["claimant_agent_id"]), "target"),
                (uuid.UUID(situation["elder_agent_id"]), "initiator"),
            ]

    async def get(self, model, event_id):
        return self.events.get(event_id) if model is EventORM else None

    async def scalar(self, statement):
        model = statement.column_descriptions[0]["entity"]
        event_id = statement._where_criteria[0].right.value
        return self.world_events.get(event_id) if model is WorldEventORM else None

    async def scalars(self, statement):
        class _Rows:
            def __init__(self, rows):
                self.rows = rows

            def all(self):
                return self.rows

        entity = statement.column_descriptions[0]["entity"]
        if entity is AgentORM:
            if " IN " in str(statement):
                return _Rows(self.root_agent_ids)
            actor_id = statement._where_criteria[0].right.value
            return _Rows({actor_id} if actor_id in self.agent_ids else set())
        if entity is EventParticipantORM:
            event_id = statement._where_criteria[0].right.value
            return _Rows(
                [
                    agent_id
                    for agent_id, role in self.participants.get(event_id, [])
                    if role == "initiator"
                ]
            )
        return _Rows([])

    async def execute(self, statement):
        class _Result:
            def __init__(self, rows):
                self.rows = rows

            def all(self):
                return self.rows

        event_id = statement._where_criteria[0].right.value
        return _Result(self.participants.get(event_id, []))


def _founding_chain(*, sect_id: uuid.UUID | None = None):
    sect_id = sect_id or uuid.uuid4()
    root_id, defer_id, source_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    source_actor_id = uuid.uuid4()
    root = EventORM(
        id=root_id,
        sect_id=sect_id,
        event_type=EventType.RITUAL,
        simulation_date=date(2026, 11, 3),
        context={
            "system": "founding_era",
            "founding_situation": {
                "schema_version": 1,
                "situation_key": "founding.courtyard_record.v1",
                "record_key": "courtyard_drill_record",
                "claimant_agent_id": str(uuid.uuid4()),
                "elder_agent_id": str(uuid.uuid4()),
                "claim_kind": "important_detail_omitted",
                "elder_position": "review_before_amendment",
                "unresolved_question": "Should the shared courtyard account include the disciple's "
                'correction?',
                "follow_up_policy": "claimant_requests_review_once",
                "follow_up_policy_version": 1,
            },
        },
    )
    deferred = EventORM(
        id=defer_id,
        sect_id=sect_id,
        event_type=EventType.CONFLICT,
        simulation_date=date(2026, 11, 3),
        context={
            "founding_situation_root_event_id": str(root_id),
            "founding_situation_response": {
                "response_kind": "defer_for_review",
                "situation_key": "founding.courtyard_record.v1",
            },
        },
    )
    source = WorldEventORM(
        event_id=source_id,
        actor_id=source_actor_id,
        sect_id=sect_id,
        kind="discovery.verified",
        simulation_date=date(2026, 11, 4),
        payload={
            "founding_situation_root_event_id": str(root_id),
            "evidence_types": ["knowledge"],
            "evidence_qualifier": "research",
        },
        metadata_json={},
    )
    session = _Session(
        events={root_id: root, defer_id: deferred},
        world_events={source_id: source},
    )
    session.agent_ids.add(source_actor_id)
    session.participants[source_id] = [(source_actor_id, "initiator")]
    candidate = EvidenceCandidateV1(
        source_event_ids=(source_id,),
        predicate_id="discovery_evidence_v1",
        predicate_version=1,
    )
    return session, candidate, sect_id, root_id, defer_id, source_id


@pytest.mark.asyncio
async def test_evidence_validator_rejects_discovery_without_owned_initiator():
    session, candidate, sect_id, root_id, defer_id, source_id = _founding_chain()
    session.participants[source_id] = []

    with pytest.raises(ValueError, match="registered predicate"):
        await EvidenceValidator(session).validate_candidate(
            candidate,
            sect_id=sect_id,
            root_event_id=root_id,
            deferred_response_event_id=defer_id,
            request_event_id=None,
            completion_event_id=uuid.uuid4(),
            simulation_date=date(2026, 11, 5),
        )


@pytest.mark.asyncio
async def test_evidence_validator_derives_stable_certificate_from_canonical_lineage():
    session, candidate, sect_id, root_id, defer_id, source_id = _founding_chain()
    validator = EvidenceValidator(session)  # type: ignore[arg-type]
    inputs = dict(
        sect_id=sect_id,
        root_event_id=root_id,
        deferred_response_event_id=defer_id,
        request_event_id=None,
        completion_event_id=uuid.uuid4(),
        simulation_date=date(2026, 11, 5),
    )

    first = await validator.validate_candidate(candidate, **inputs)
    replay = await validator.validate_candidate(candidate, **inputs)

    assert first == replay
    assert first.source_event_ids == (source_id,)
    assert first.source_families == ("discovery.verified",)
    assert first.root_event_id == root_id
    assert first.deferred_response_event_id == defer_id


@pytest.mark.asyncio
async def test_evidence_certificate_verifies_against_persisted_completion_payload():
    session, candidate, sect_id, root_id, defer_id, _ = _founding_chain()
    completion_id = uuid.uuid4()
    simulation_date = date(2026, 11, 5)
    validator = EvidenceValidator(session)  # type: ignore[arg-type]
    certificate = await validator.validate_candidate(
        candidate,
        sect_id=sect_id,
        root_event_id=root_id,
        deferred_response_event_id=defer_id,
        request_event_id=None,
        completion_event_id=completion_id,
        simulation_date=simulation_date,
    )
    root = session.events[root_id]
    situation = root.context["founding_situation"]
    completion = EventORM(
        id=completion_id,
        sect_id=sect_id,
        event_type=EventType.RECORD_REVIEW_COMPLETED,
        simulation_date=simulation_date,
        context={
            "record_review_lifecycle": {
                "schema_version": 1,
                "event_type": EventType.RECORD_REVIEW_COMPLETED.value,
                "root_event_id": str(root_id),
                "deferred_response_event_id": str(defer_id),
                "request_event_id": None,
                "situation_key": "founding.courtyard_record.v1",
                "policy_version": 1,
                "simulation_date": simulation_date.isoformat(),
                "claimant_agent_id": situation["claimant_agent_id"],
                "elder_agent_id": situation["elder_agent_id"],
                "validated_evidence": certificate.model_dump(mode="json"),
            }
        },
    )
    session.events[completion_id] = completion

    assert await validator.verify_certificate(certificate)
    tampered = certificate.model_copy(update={"validation_digest": "f" * 64})
    assert not await validator.verify_certificate(tampered)


@pytest.mark.asyncio
async def test_certificate_identity_is_independent_of_candidate_source_order():
    session, candidate, sect_id, root_id, defer_id, source_id = _founding_chain()
    second_source_id = uuid.uuid4()
    source = session.world_events[source_id]
    session.world_events[second_source_id] = WorldEventORM(
        event_id=second_source_id,
        actor_id=source.actor_id,
        sect_id=sect_id,
        kind=source.kind,
        simulation_date=source.simulation_date,
        payload=dict(source.payload),
        metadata_json={},
    )
    session.participants[second_source_id] = session.participants[source_id]
    validator = EvidenceValidator(session)  # type: ignore[arg-type]
    context = dict(
        sect_id=sect_id,
        root_event_id=root_id,
        deferred_response_event_id=defer_id,
        request_event_id=None,
        completion_event_id=uuid.uuid4(),
        simulation_date=date(2026, 11, 5),
    )
    ordered = EvidenceCandidateV1(
        source_event_ids=(source_id, second_source_id),
        predicate_id=candidate.predicate_id,
        predicate_version=candidate.predicate_version,
    )
    reversed_candidate = EvidenceCandidateV1(
        source_event_ids=(second_source_id, source_id),
        predicate_id=candidate.predicate_id,
        predicate_version=candidate.predicate_version,
    )

    first = await validator.validate_candidate(ordered, **context)
    replay = await validator.validate_candidate(reversed_candidate, **context)

    assert first == replay


@pytest.mark.asyncio
async def test_evidence_validator_rejects_missing_sources_and_foreign_sects():
    session, candidate, sect_id, root_id, defer_id, _ = _founding_chain()
    validator = EvidenceValidator(session)  # type: ignore[arg-type]
    inputs = dict(
        sect_id=sect_id,
        root_event_id=root_id,
        deferred_response_event_id=defer_id,
        request_event_id=None,
        completion_event_id=uuid.uuid4(),
        simulation_date=date(2026, 11, 5),
    )

    session.world_events.clear()
    with pytest.raises(ValueError, match="does not exist"):
        await validator.validate_candidate(candidate, **inputs)

    session, candidate, sect_id, root_id, defer_id, source_id = _founding_chain()
    session.world_events[source_id].sect_id = uuid.uuid4()
    with pytest.raises(ValueError, match="another sect"):
        await EvidenceValidator(session).validate_candidate(
            candidate,
            **{
                **inputs,
                "sect_id": sect_id,
                "root_event_id": root_id,
                "deferred_response_event_id": defer_id,
                "completion_event_id": uuid.uuid4(),
            },
        )


@pytest.mark.asyncio
async def test_evidence_validator_rejects_missing_lineage_dates_and_review_sources():
    session, candidate, sect_id, root_id, defer_id, source_id = _founding_chain()
    session.world_events[source_id].payload.pop("founding_situation_root_event_id")
    session.world_events[source_id].metadata_json = {}
    with pytest.raises(ValueError, match="no canonical lineage"):
        await EvidenceValidator(session).validate_candidate(
            candidate,
            sect_id=sect_id,
            root_event_id=root_id,
            deferred_response_event_id=defer_id,
            request_event_id=None,
            completion_event_id=uuid.uuid4(),
            simulation_date=date(2026, 11, 5),
        )

    session, candidate, sect_id, root_id, defer_id, source_id = _founding_chain()
    session.world_events[source_id].simulation_date = None
    with pytest.raises(ValueError, match="chronology is missing"):
        await EvidenceValidator(session).validate_candidate(
            candidate,
            sect_id=sect_id,
            root_event_id=root_id,
            deferred_response_event_id=defer_id,
            request_event_id=None,
            completion_event_id=uuid.uuid4(),
            simulation_date=date(2026, 11, 5),
        )

    session, candidate, sect_id, root_id, defer_id, source_id = _founding_chain()
    session.world_events[source_id].kind = "founding.record_review.requested"
    with pytest.raises(ValueError, match="cannot be evidence sources"):
        await EvidenceValidator(session).validate_candidate(
            candidate,
            sect_id=sect_id,
            root_event_id=root_id,
            deferred_response_event_id=defer_id,
            request_event_id=None,
            completion_event_id=uuid.uuid4(),
            simulation_date=date(2026, 11, 5),
        )
