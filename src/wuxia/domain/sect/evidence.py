"""Deterministic evidence ledger for history-based sect interpretation.

Evidence comes from committed events and persisted memory hooks, never prose or model output.
The sect identity JSON is a bounded projection; canonical events remain the source of truth.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import uuid
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum
from typing import Any

from wuxia.domain.agents.models import MemoryType
from wuxia.domain.events.models import RECORD_REVIEW_EVENT_TYPES, EventParticipantRole, EventType

EVIDENCE_NAMESPACE = uuid.UUID("cc3f68e1-7c62-4ba0-9a2f-75cb0fa68c1a")
EVIDENCE_SCHEMA_VERSION = 1
MAX_EVIDENCE_RECORDS = 256
MAX_CANDIDATE_SOURCES = 24
MAX_EVENT_EVIDENCE_TAGS = 8
MIN_INDEPENDENT_ACTORS = 2
MIN_INDEPENDENT_EVENTS = 2
MAX_QUALIFIER_LENGTH = 40
_QUALIFIER_PATTERN = re.compile(r"^[a-z][a-z0-9_]{0,39}$")


class EvidenceKind(StrEnum):
    MEMORY = "memory"
    LOSS = "loss"
    PRESERVATION = "preservation"
    KNOWLEDGE = "knowledge"


class InterpretationStatus(StrEnum):
    NONE = "none"
    SINGLE = "single"
    CONTESTED = "contested"


@dataclass(frozen=True)
class EvidenceRecord:
    evidence_id: str
    kind: EvidenceKind
    event_id: str
    actor_id: str | None
    actor_role: str
    qualifier: str
    contribution: int
    occurred_at: str
    simulation_date: str | None = None

    schema_version: int = EVIDENCE_SCHEMA_VERSION

    def to_dict(self) -> dict[str, object]:
        result: dict[str, object] = {
            "evidence_id": self.evidence_id,
            "kind": self.kind.value,
            "event_id": self.event_id,
            "actor_id": self.actor_id,
            "actor_role": self.actor_role,
            "qualifier": self.qualifier,
            "contribution": self.contribution,
            "occurred_at": self.occurred_at,
            "schema_version": self.schema_version,
        }
        if self.simulation_date is not None:
            result["simulation_date"] = self.simulation_date
        return result

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> EvidenceRecord:
        return cls(
            evidence_id=str(data["evidence_id"]),
            kind=EvidenceKind(data["kind"]),
            event_id=str(data["event_id"]),
            actor_id=str(data["actor_id"]) if data.get("actor_id") else None,
            actor_role=str(data.get("actor_role", "actor")),
            qualifier=str(data.get("qualifier", "")),
            contribution=int(data.get("contribution", 1)),
            occurred_at=str(data["occurred_at"]),
            simulation_date=str(data["simulation_date"]) if data.get("simulation_date") else None,
            schema_version=int(data.get("schema_version", EVIDENCE_SCHEMA_VERSION)),
        )


@dataclass(frozen=True)
class ProfileContribution:
    profile_field: str
    source_type: str
    source_id: str
    actor_id: str | None
    contribution: int
    occurred_at: str
    simulation_date: str | None = None
    related_actor_ids: tuple[str, ...] = ()
    source_event_id: str | None = None
    attributes: Mapping[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, object]:
        result: dict[str, object] = {
            "profile_field": self.profile_field,
            "source_type": self.source_type,
            "source_id": self.source_id,
            "actor_id": self.actor_id,
            "contribution": self.contribution,
            "occurred_at": self.occurred_at,
            "related_actor_ids": list(self.related_actor_ids),
            "source_event_id": self.source_event_id,
            "attributes": dict(sorted(self.attributes.items())),
        }
        if self.simulation_date is not None:
            result["simulation_date"] = self.simulation_date
        return result


@dataclass(frozen=True)
class ProfileMetric:
    value: int
    unit: str
    sources: tuple[ProfileContribution, ...]
    breakdown: Mapping[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict[str, object]:
        return {
            "value": self.value,
            "unit": self.unit,
            "sources": [source.to_dict() for source in self.sources],
            "breakdown": dict(sorted(self.breakdown.items())),
        }


@dataclass(frozen=True)
class SectEvolutionProfile:
    sect_id: str
    profile_version: int
    as_of: str | None
    source_scope: str
    source_digest: str
    research_profile: Mapping[str, ProfileMetric]
    relationship_profile: Mapping[str, ProfileMetric]
    discovery_profile: Mapping[str, ProfileMetric]
    diplomacy_profile: Mapping[str, ProfileMetric]
    unavailable_fields: tuple[str, ...]
    as_of_simulation_date: str | None = None

    def to_dict(self) -> dict[str, object]:
        result = {
            "sect_id": self.sect_id,
            "profile_version": self.profile_version,
            "as_of": self.as_of,
            "source_scope": self.source_scope,
            "source_digest": self.source_digest,
            "research_profile": {
                key: metric.to_dict() for key, metric in sorted(self.research_profile.items())
            },
            "relationship_profile": {
                key: metric.to_dict() for key, metric in sorted(self.relationship_profile.items())
            },
            "discovery_profile": {
                key: metric.to_dict() for key, metric in sorted(self.discovery_profile.items())
            },
            "diplomacy_profile": {
                key: metric.to_dict() for key, metric in sorted(self.diplomacy_profile.items())
            },
            "unavailable_fields": list(self.unavailable_fields),
        }
        if self.as_of_simulation_date is not None:
            result["as_of_simulation_date"] = self.as_of_simulation_date
        return result


@dataclass(frozen=True)
class ConfirmedMentorship:
    relationship_id: uuid.UUID
    source_event_id: uuid.UUID
    mentor_id: uuid.UUID
    disciple_id: uuid.UUID
    occurred_at: str
    simulation_date: str | None = None


@dataclass(frozen=True)
class ConfirmedSectDiscovery:
    event_id: uuid.UUID
    source_event_id: uuid.UUID
    discovery_type: str
    stage: str
    is_drift: bool
    occurred_at: str
    simulation_date: str | None = None


@dataclass(frozen=True)
class ConfirmedTreatyFulfillment:
    treaty_id: uuid.UUID
    event_id: uuid.UUID
    sect_id: uuid.UUID
    counterpart_sect_id: uuid.UUID
    treaty_kind: str
    occurred_at: str
    simulation_date: str | None = None


SECT_PROFILE_VERSION = 1
MAX_PROFILE_DISCOVERY_SOURCES = 256
SECT_PROFILE_SOURCE_SCOPE = "bounded_evidence_ledger"
SUPPORTED_RESEARCH_PROFILE_FIELD = "investigations_completed"
SUPPORTED_DISCOVERY_TYPES = frozenset(
    {"hall", "school", "tradition", "mastery", "mastery_path", "composite", "identity"}
)
SUPPORTED_DISCOVERY_STAGES = frozenset({"discovered", "established"})
SUPPORTED_TREATY_KINDS = frozenset(
    {"non_aggression_pact", "trade_agreement", "research_union", "defensive_alliance"}
)
UNAVAILABLE_SECT_PROFILE_FIELDS = (
    "capability_profile.combat",
    "capability_profile.mentoring",
    "capability_profile.diplomacy",
    "capability_profile.investigation",
    "capability_profile.exploration",
    "capability_profile.preservation",
    "capability_profile.adaptation",
    "capability_profile.logistics",
    "capability_profile.recovery",
    "behavior_profile",
    "relationship_profile.internal_conflict",
    "relationship_profile.loyalty",
    "relationship_profile.cohesion",
    "relationship_profile.social_stability",
    "relationship_profile.succession_strength",
    "research_profile.failed_experiments",
    "research_profile.rediscoveries",
    "research_profile.external_knowledge_sources",
    "research_profile.archive_usage",
    "discovery_profile.verified_discoveries",
    "discovery_profile.rediscoveries",
    "diplomacy_profile.breaches",
    "exploration_profile",
    "combat_profile",
    "leadership_profile",
    "historical_profile",
)


def build_sect_evolution_profile(
    sect_id: uuid.UUID,
    records: Sequence[EvidenceRecord],
    *,
    confirmed_mentorships: Sequence[ConfirmedMentorship] = (),
    sect_discoveries: Sequence[ConfirmedSectDiscovery] = (),
    treaty_fulfillments: Sequence[ConfirmedTreatyFulfillment] = (),
) -> SectEvolutionProfile:
    """Build the supported research/mentorship metrics from bounded canonical sources."""
    ordered = append_evidence((), records)
    eligible: dict[str, EvidenceRecord] = {}
    for record in ordered:
        if (
            record.kind is EvidenceKind.KNOWLEDGE
            and record.qualifier == "research"
            and record.actor_role == EventParticipantRole.INITIATOR.value
            and record.actor_id is not None
        ):
            eligible.setdefault(record.event_id, record)

    contributions = tuple(
        ProfileContribution(
            profile_field="research_profile.investigations_completed",
            source_type="committed_event",
            source_id=event_id,
            actor_id=record.actor_id or "",
            contribution=1,
            occurred_at=record.occurred_at,
            simulation_date=record.simulation_date,
        )
        for event_id, record in sorted(
            eligible.items(), key=lambda item: (item[1].simulation_date or "", item[0])
        )
    )
    metric = ProfileMetric(
        value=len(contributions),
        unit="committed_research_events",
        sources=contributions,
    )
    unique_mentorships: dict[tuple[str, str, str], ConfirmedMentorship] = {}
    for mentorship in confirmed_mentorships:
        key = (
            str(mentorship.source_event_id),
            str(mentorship.mentor_id),
            str(mentorship.disciple_id),
        )
        unique_mentorships.setdefault(key, mentorship)
    mentorship_sources = tuple(
        ProfileContribution(
            profile_field="relationship_profile.mentorship_density",
            source_type="confirmed_relationship",
            source_id=str(mentorship.relationship_id),
            source_event_id=str(mentorship.source_event_id),
            actor_id=str(mentorship.mentor_id),
            related_actor_ids=(str(mentorship.disciple_id),),
            contribution=1,
            occurred_at=mentorship.occurred_at,
            simulation_date=mentorship.simulation_date,
        )
        for mentorship in sorted(
            unique_mentorships.values(),
            key=lambda item: (
                item.simulation_date or "",
                str(item.source_event_id),
                str(item.mentor_id),
                str(item.disciple_id),
            ),
        )
    )
    mentorship_metric = ProfileMetric(
        value=len(mentorship_sources),
        unit="confirmed_mentor_disciple_pairs",
        sources=mentorship_sources,
    )
    eligible_discoveries = {
        str(discovery.event_id): discovery
        for discovery in sect_discoveries
        if (
            not discovery.is_drift
            and discovery.discovery_type in SUPPORTED_DISCOVERY_TYPES
            and discovery.stage in SUPPORTED_DISCOVERY_STAGES
        )
    }
    ordered_discoveries = sorted(
        eligible_discoveries.values(),
        key=lambda item: (item.simulation_date or "", str(item.event_id)),
    )[-MAX_PROFILE_DISCOVERY_SOURCES:]
    discovery_sources = tuple(
        ProfileContribution(
            profile_field="discovery_profile.discoveries_made",
            source_type="sect_evolution_discovery",
            source_id=str(discovery.event_id),
            source_event_id=str(discovery.source_event_id),
            actor_id=None,
            contribution=1,
            occurred_at=discovery.occurred_at,
            simulation_date=discovery.simulation_date,
            attributes={
                "discovery_type": discovery.discovery_type,
                "stage": discovery.stage,
            },
        )
        for discovery in ordered_discoveries
    )
    discoveries_metric = ProfileMetric(
        value=len(discovery_sources),
        unit="sect_evolution_discovery_events",
        sources=discovery_sources,
        breakdown=dict(
            Counter(
                f"{source.attributes['discovery_type']}.{source.attributes['stage']}"
                for source in discovery_sources
            )
        ),
    )
    unique_fulfillments = {
        str(item.treaty_id): item
        for item in treaty_fulfillments
        if item.sect_id == sect_id and item.treaty_kind in SUPPORTED_TREATY_KINDS
    }
    ordered_fulfillments = sorted(
        unique_fulfillments.values(),
        key=lambda item: (item.simulation_date or "", str(item.treaty_id)),
    )[-MAX_PROFILE_DISCOVERY_SOURCES:]
    fulfillment_sources = tuple(
        ProfileContribution(
            profile_field="diplomacy_profile.treaties_fulfilled",
            source_type="canonical_treaty_fulfillment",
            source_id=str(item.treaty_id),
            source_event_id=str(item.event_id),
            actor_id=None,
            related_actor_ids=(str(item.counterpart_sect_id),),
            contribution=1,
            occurred_at=item.occurred_at,
            simulation_date=item.simulation_date,
            attributes={"treaty_kind": item.treaty_kind},
        )
        for item in ordered_fulfillments
    )
    fulfillment_metric = ProfileMetric(
        value=len(fulfillment_sources),
        unit="fulfilled_treaties",
        sources=fulfillment_sources,
        breakdown=dict(Counter(source.attributes["treaty_kind"] for source in fulfillment_sources)),
    )
    source_payload = {
        "evidence_digest": evidence_digest(ordered),
        "mentorships": [source.to_dict() for source in mentorship_sources],
        "sect_discoveries": [source.to_dict() for source in discovery_sources],
        "treaty_fulfillments": [source.to_dict() for source in fulfillment_sources],
    }
    profile_digest = hashlib.sha256(
        json.dumps(source_payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    all_times = [record.occurred_at for record in ordered]
    all_times.extend(source.occurred_at for source in mentorship_sources)
    all_times.extend(source.occurred_at for source in discovery_sources)
    all_times.extend(source.occurred_at for source in fulfillment_sources)
    as_of = max((datetime.fromisoformat(value) for value in all_times), default=None)
    simulation_dates = [
        record.simulation_date for record in ordered if record.simulation_date is not None
    ]
    simulation_dates.extend(
        source.simulation_date
        for source in (
            *contributions,
            *mentorship_sources,
            *discovery_sources,
            *fulfillment_sources,
        )
        if source.simulation_date is not None
    )
    return SectEvolutionProfile(
        sect_id=str(sect_id),
        profile_version=SECT_PROFILE_VERSION,
        as_of=as_of.isoformat() if as_of is not None else None,
        source_scope=(
            "+".join(
                scope
                for scope, present in (
                    ("bounded_evidence_ledger", bool(ordered)),
                    ("confirmed_relationships", bool(mentorship_sources)),
                    ("bounded_sect_discovery_events", bool(discovery_sources)),
                    ("bounded_treaty_fulfillment_events", bool(fulfillment_sources)),
                )
                if present
            )
            or "no_supported_sources"
        ),
        source_digest=profile_digest,
        research_profile={SUPPORTED_RESEARCH_PROFILE_FIELD: metric},
        relationship_profile={"mentorship_density": mentorship_metric},
        discovery_profile={"discoveries_made": discoveries_metric},
        diplomacy_profile={"treaties_fulfilled": fulfillment_metric},
        unavailable_fields=UNAVAILABLE_SECT_PROFILE_FIELDS,
        as_of_simulation_date=max(simulation_dates, default=None),
    )


@dataclass(frozen=True)
class InterpretationCandidate:
    key: str
    score: int
    supporting_event_ids: tuple[str, ...]
    contradicting_event_ids: tuple[str, ...]
    supporting_character_ids: tuple[str, ...]
    evidence_kinds: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "key": self.key,
            "score": self.score,
            "supporting_event_ids": list(self.supporting_event_ids),
            "contradicting_event_ids": list(self.contradicting_event_ids),
            "supporting_character_ids": list(self.supporting_character_ids),
            "evidence_kinds": list(self.evidence_kinds),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> InterpretationCandidate:
        return cls(
            key=str(data["key"]),
            score=int(data["score"]),
            supporting_event_ids=tuple(str(v) for v in data.get("supporting_event_ids", ())),
            contradicting_event_ids=tuple(str(v) for v in data.get("contradicting_event_ids", ())),
            supporting_character_ids=tuple(
                str(v) for v in data.get("supporting_character_ids", ())
            ),
            evidence_kinds=tuple(str(v) for v in data.get("evidence_kinds", ())),
        )


@dataclass(frozen=True)
class MemoryInterpretation:
    concept_key: str
    status: InterpretationStatus
    candidates: tuple[InterpretationCandidate, ...]
    evaluated_at: str
    schema_version: int = EVIDENCE_SCHEMA_VERSION

    @property
    def selected_key(self) -> str | None:
        return self.candidates[0].key if self.status is InterpretationStatus.SINGLE else None

    def to_dict(self) -> dict[str, object]:
        return {
            "concept_key": self.concept_key,
            "status": self.status.value,
            "candidates": [candidate.to_dict() for candidate in self.candidates],
            "evaluated_at": self.evaluated_at,
            "schema_version": self.schema_version,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> MemoryInterpretation:
        return cls(
            concept_key=str(data["concept_key"]),
            status=InterpretationStatus(data["status"]),
            candidates=tuple(
                InterpretationCandidate.from_dict(item) for item in data.get("candidates", ())
            ),
            evaluated_at=str(data["evaluated_at"]),
            schema_version=int(data.get("schema_version", EVIDENCE_SCHEMA_VERSION)),
        )


def _stable_id(
    event_id: uuid.UUID, kind: EvidenceKind, actor_id: uuid.UUID | None, qualifier: str
) -> str:
    identity = f"{event_id}:{kind.value}:{actor_id or ''}:{qualifier}"
    return str(uuid.uuid5(EVIDENCE_NAMESPACE, identity))


def extract_event_evidence(
    *,
    event_id: uuid.UUID,
    event_type: str,
    context: Mapping[str, Any] | None,
    participant_ids: Sequence[tuple[uuid.UUID, str]],
    memory_sources: Sequence[tuple[uuid.UUID, str, float]] = (),
    occurred_at: datetime,
    simulation_date: date | None = None,
) -> tuple[EvidenceRecord, ...]:
    """Extract only canonical event types, explicit evidence tags and materialized memories."""
    details = context if isinstance(context, Mapping) else {}
    normalized_event_type = str(event_type).strip().lower()
    if normalized_event_type in {
        *(event_type.value for event_type in RECORD_REVIEW_EVENT_TYPES),
        "founding.record_review.requested",
        "founding.record_review.completed",
        "founding.record_review.blocked",
        "founding.record_review.abandoned",
    }:
        return ()
    occurred = occurred_at.isoformat()
    records: dict[str, EvidenceRecord] = {}
    actors = tuple(
        sorted(
            {
                (agent_id, role.value if isinstance(role, EventParticipantRole) else str(role))
                for agent_id, role in participant_ids
                if isinstance(agent_id, uuid.UUID)
                and _is_participant_role(
                    role.value if isinstance(role, EventParticipantRole) else role
                )
            },
            key=lambda item: (str(item[0]), item[1]),
        )
    )

    def add(
        kind: EvidenceKind,
        actor: uuid.UUID | None,
        role: str,
        qualifier: str,
        contribution: int = 1,
    ) -> None:
        bounded = max(1, min(3, int(contribution)))
        evidence_id = _stable_id(event_id, kind, actor, qualifier)
        records[evidence_id] = EvidenceRecord(
            evidence_id=evidence_id,
            kind=kind,
            event_id=str(event_id),
            actor_id=str(actor) if actor else None,
            actor_role=role,
            qualifier=qualifier,
            contribution=bounded,
            occurred_at=occurred,
            simulation_date=simulation_date.isoformat() if simulation_date else None,
        )

    if normalized_event_type == EventType.DEATH.value:
        witnesses = [
            (actor, role) for actor, role in actors if role == EventParticipantRole.WITNESS
        ]
        if witnesses:
            for actor, role in witnesses:
                add(EvidenceKind.LOSS, actor, role, "death_event")
        else:
            add(EvidenceKind.LOSS, None, "record", "death_event")

    # Context tags are producer data, not narrative annotations.
    explicit = details.get("evidence_types", ())
    qualifier = details.get("evidence_qualifier", "event_context")
    if (
        isinstance(explicit, (list, tuple))
        and len(explicit) <= MAX_EVENT_EVIDENCE_TAGS
        and isinstance(qualifier, str)
        and _is_qualifier(qualifier)
    ):
        for raw_kind in explicit:
            if not isinstance(raw_kind, str):
                continue
            try:
                kind = EvidenceKind(raw_kind)
            except ValueError:
                continue
            for actor, role in actors:
                add(kind, actor, role, qualifier)

    for owner_id, memory_type, importance in memory_sources:
        if not isinstance(owner_id, uuid.UUID):
            continue
        try:
            normalized_memory_type = MemoryType(memory_type).value
        except (TypeError, ValueError):
            continue
        if (
            not isinstance(importance, (int, float))
            or isinstance(importance, bool)
            or not math.isfinite(importance)
        ):
            continue
        contribution = max(1, min(3, round(max(0.0, min(1.0, importance)) * 3)))
        add(EvidenceKind.MEMORY, owner_id, "recorder", normalized_memory_type, contribution)

    return tuple(records[key] for key in sorted(records))


def _is_participant_role(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        EventParticipantRole(value)
    except (TypeError, ValueError):
        return False
    return True


def _is_qualifier(value: str) -> bool:
    return len(value) <= MAX_QUALIFIER_LENGTH and _QUALIFIER_PATTERN.fullmatch(value) is not None


def append_evidence(
    existing: Sequence[EvidenceRecord], incoming: Sequence[EvidenceRecord]
) -> tuple[EvidenceRecord, ...]:
    """Idempotently merge the bounded evidence projection in stable order."""
    merged = {record.evidence_id: record for record in existing}
    merged.update({record.evidence_id: record for record in incoming})
    ordered = sorted(
        merged.values(), key=lambda record: (record.simulation_date or "", record.evidence_id)
    )
    return tuple(ordered[-MAX_EVIDENCE_RECORDS:])


def _candidate(
    *,
    key: str,
    records: Sequence[EvidenceRecord],
    positive: set[EvidenceKind],
    negative: set[EvidenceKind],
    minimum_events: int = MIN_INDEPENDENT_EVENTS,
    required_qualifier: str | None = None,
    required_kinds: set[EvidenceKind] | None = None,
) -> InterpretationCandidate | None:
    support = [
        record
        for record in records
        if record.kind in positive
        and (
            required_qualifier is None
            or record.kind is not EvidenceKind.KNOWLEDGE
            or record.qualifier in {required_qualifier, "shared", "teaching", "debate"}
        )
    ]
    opposition = [record for record in records if record.kind in negative]
    if required_kinds and not required_kinds <= {record.kind for record in support}:
        return None
    event_ids = sorted({record.event_id for record in support})
    actors = sorted({record.actor_id for record in support if record.actor_id})
    if len(event_ids) < minimum_events or len(actors) < MIN_INDEPENDENT_ACTORS:
        return None
    counts = Counter(record.kind.value for record in support)
    score = sum(record.contribution for record in support)
    return InterpretationCandidate(
        key=key,
        score=score,
        supporting_event_ids=tuple(event_ids[:MAX_CANDIDATE_SOURCES]),
        contradicting_event_ids=tuple(
            sorted({r.event_id for r in opposition})[:MAX_CANDIDATE_SOURCES]
        ),
        supporting_character_ids=tuple(actors[:MAX_CANDIDATE_SOURCES]),
        evidence_kinds=tuple(sorted(counts)),
    )


def evaluate_memory_interpretation(
    records: Sequence[EvidenceRecord], *, evaluated_at: datetime
) -> MemoryInterpretation:
    """Preserve multiple independently supported readings as contested."""
    living = _candidate(
        key="living_legacy",
        records=records,
        positive={
            EvidenceKind.MEMORY,
            EvidenceKind.LOSS,
            EvidenceKind.PRESERVATION,
            EvidenceKind.KNOWLEDGE,
        },
        negative=set(),
        minimum_events=3,
        required_kinds={
            EvidenceKind.MEMORY,
            EvidenceKind.LOSS,
            EvidenceKind.PRESERVATION,
            EvidenceKind.KNOWLEDGE,
        },
    )
    open_knowledge = _candidate(
        key="open_knowledge",
        records=records,
        positive={EvidenceKind.MEMORY, EvidenceKind.KNOWLEDGE},
        negative={EvidenceKind.LOSS, EvidenceKind.PRESERVATION},
        minimum_events=2,
        required_qualifier="public",
        required_kinds={EvidenceKind.MEMORY, EvidenceKind.KNOWLEDGE},
    )
    candidates = tuple(
        sorted((c for c in (living, open_knowledge) if c), key=lambda c: (-c.score, c.key))
    )
    status = (
        InterpretationStatus.CONTESTED
        if len(candidates) > 1
        else InterpretationStatus.SINGLE
        if candidates
        else InterpretationStatus.NONE
    )
    return MemoryInterpretation(
        concept_key="memory",
        status=status,
        candidates=candidates,
        evaluated_at=evaluated_at.isoformat(),
    )


def evidence_digest(records: Sequence[EvidenceRecord]) -> str:
    ordered = sorted(records, key=lambda record: (record.simulation_date or "", record.evidence_id))
    payload = [record.to_dict() for record in ordered]
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
