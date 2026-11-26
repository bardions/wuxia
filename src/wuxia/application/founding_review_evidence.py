"""Validate evidence candidates against committed canonical founding history."""

from __future__ import annotations

import hashlib
import json
import re
import uuid
from contextlib import suppress
from dataclasses import dataclass
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.application.founding_situation_contract import (
    EvidenceCandidateV1,
    EvidencePredicateId,
    FoundingSituationRoot,
    RecordReviewLifecyclePayload,
    ValidatedEvidenceV1,
)
from wuxia.application.legendary_discovery_service import LegendaryDiscoveryService
from wuxia.application.world_history_engine import WorldHistoryEngine
from wuxia.domain.discoveries.contests import EvidencePolarity, InterpretationEvidenceKind
from wuxia.domain.discoveries.legendary import LegendaryEvidenceKind, LegendaryPolarity
from wuxia.domain.event_sourcing.events import RECORD_REVIEW_EVENT_KINDS
from wuxia.domain.events.models import (
    RECORD_REVIEW_EVENT_TYPES,
    EventParticipantRole,
    EventType,
)
from wuxia.domain.history.engine import HistoryEvidenceKind, HistoryPolarity
from wuxia.domain.sect.evidence import EvidenceKind
from wuxia.domain.sites.lifecycle import SiteLifecycle, SiteOriginFacts, SiteOriginFamily
from wuxia.domain.sites.source_predicates import VisibilityScope
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.world_events import WorldEventORM

VALIDATOR_VERSION = 1
MAX_LINEAGE_HOPS = 16
_QUALIFIER = re.compile(r"^[a-z][a-z0-9_]{0,39}$")
_REVIEW_EVENT_FAMILIES = {
    *(event_type.value for event_type in RECORD_REVIEW_EVENT_TYPES),
    *(event_kind.value for event_kind in RECORD_REVIEW_EVENT_KINDS),
}
_PREDICATE_SOURCE_FAMILIES: dict[EvidencePredicateId, frozenset[str]] = {
    "discovery_evidence_v1": frozenset(
        {
            EventType.DISCOVERY.value,
            "discovery.verified",
            "discovery.rediscovered",
            "discovery.recovery.evidence",
        }
    ),
    "discovery_contest_v1": frozenset(
        {"discovery.contest.candidate", "discovery.contest.resolved"}
    ),
    "historical_site_origin_v1": frozenset(
        {
            "world.disaster.occurred",
            "discovery.verified",
            "sect.collapse",
            "war.resolved",
            "migration.settled",
        }
    ),
    "tradition_evidence_v1": frozenset({EventType.DISCOVERY.value}),
    "sect_evolution_v1": frozenset({EventType.DISCOVERY.value}),
    "legendary_evidence_v1": frozenset(
        {EventType.DISCOVERY.value, "world.disaster.archive_destroyed"}
    ),
    "world_history_evidence_v1": frozenset(
        {
            "world.disaster.occurred",
            "world.disaster.archive_destroyed",
            "historical_site.created",
            "historical_site.evolved",
            "legendary_discovery.evaluated",
        }
    ),
}
_SITE_ORIGIN_EVENT_KIND = {
    "disaster": "world.disaster.occurred",
    "discovery": "historical_site.origin.discovery",
    "collapse": "historical_site.origin.collapse",
    "war": "historical_site.origin.war",
    "migration": "historical_site.origin.migration",
}


@dataclass(frozen=True)
class _CanonicalSource:
    event_id: uuid.UUID
    sect_id: uuid.UUID
    simulation_date: date | None
    source_family: str
    payload: dict[str, Any]
    parent_event_ids: tuple[uuid.UUID, ...]
    row: EventORM | WorldEventORM


class EvidenceValidator:
    """The only constructor path for a trusted founding-review evidence certificate."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def validate_candidate(
        self,
        candidate: EvidenceCandidateV1,
        *,
        sect_id: uuid.UUID,
        root_event_id: uuid.UUID,
        deferred_response_event_id: uuid.UUID,
        request_event_id: uuid.UUID | None,
        completion_event_id: uuid.UUID,
        simulation_date: date,
    ) -> ValidatedEvidenceV1:
        if candidate.predicate_version != 1:
            raise ValueError("unsupported evidence predicate version")
        if len(candidate.source_event_ids) > 32:
            raise ValueError("evidence candidate exceeds the source bound")

        root = await self._session.get(EventORM, root_event_id)
        deferred = await self._session.get(EventORM, deferred_response_event_id)
        if root is None or deferred is None:
            raise ValueError("evidence lineage root and defer response must exist")
        if root.sect_id != sect_id or deferred.sect_id != sect_id:
            raise ValueError("evidence lineage must belong to the reviewed sect")
        if (
            root.event_type is not EventType.RITUAL
            or (root.context or {}).get("system") != "founding_era"
        ):
            raise ValueError("evidence lineage root is not the canonical founding situation")
        declaration = FoundingSituationRoot.model_validate(
            (root.context or {}).get("founding_situation")
        )
        if declaration.follow_up_policy != "claimant_requests_review_once":
            raise ValueError("evidence validation requires the versioned founding review policy")
        root_agent_ids = set(
            (
                await self._session.scalars(
                    select(AgentORM.id).where(
                        AgentORM.sect_id == sect_id,
                        AgentORM.id.in_(
                            [declaration.claimant_agent_id, declaration.elder_agent_id]
                        ),
                    )
                )
            ).all()
        )
        root_roles = {
            agent_id: role
            for agent_id, role in (
                await self._session.execute(
                    select(EventParticipantORM.agent_id, EventParticipantORM.role).where(
                        EventParticipantORM.event_id == root_event_id,
                        EventParticipantORM.agent_id.in_(
                            [declaration.claimant_agent_id, declaration.elder_agent_id]
                        ),
                    )
                )
            ).all()
        }
        if root_agent_ids != {declaration.claimant_agent_id, declaration.elder_agent_id}:
            raise ValueError("founding participants are not owned by the reviewed sect")
        if root_roles != {
            declaration.claimant_agent_id: "target",
            declaration.elder_agent_id: "initiator",
        }:
            raise ValueError("founding root participant roles do not match the reviewed situation")
        defer_context = deferred.context if isinstance(deferred.context, dict) else {}
        defer_response = defer_context.get("founding_situation_response")
        if (
            defer_context.get("founding_situation_root_event_id") != str(root_event_id)
            or not isinstance(defer_response, dict)
            or defer_response.get("response_kind") != "defer_for_review"
            or defer_response.get("situation_key") != declaration.situation_key
        ):
            raise ValueError("evidence lineage does not contain the exact committed defer response")
        if root.simulation_date is None or deferred.simulation_date is None:
            raise ValueError("evidence lineage events require canonical simulation dates")
        if deferred.simulation_date < root.simulation_date:
            raise ValueError("defer response predates its founding root")
        if simulation_date < deferred.simulation_date:
            raise ValueError("completion cannot predate the deferred response")

        if request_event_id is not None:
            request = await self._session.get(EventORM, request_event_id)
            if request is None or request.sect_id != sect_id:
                raise ValueError("evidence request event must exist in the reviewed sect")
            if (
                request.event_type not in RECORD_REVIEW_EVENT_TYPES
                or request.event_type != EventType.RECORD_REVIEW_REQUESTED
            ):
                raise ValueError("evidence request reference is not a review request")
            request_payload = RecordReviewLifecyclePayload.model_validate(
                (request.context or {}).get("record_review_lifecycle")
            )
            if (
                request_payload.event_type != EventType.RECORD_REVIEW_REQUESTED
                or request_payload.root_event_id != root_event_id
                or request_payload.deferred_response_event_id != deferred_response_event_id
                or request_payload.claimant_agent_id != declaration.claimant_agent_id
                or request_payload.elder_agent_id != declaration.elder_agent_id
            ):
                raise ValueError("evidence request lineage does not match the reviewed root")
            roles = {
                agent_id: role
                for agent_id, role in (
                    await self._session.execute(
                        select(EventParticipantORM.agent_id, EventParticipantORM.role).where(
                            EventParticipantORM.event_id == request_event_id
                        )
                    )
                ).all()
            }
            if roles != {
                declaration.claimant_agent_id: "initiator",
                declaration.elder_agent_id: "target",
            }:
                raise ValueError("evidence request roles do not match the founding participants")
            if request.simulation_date is None or request.simulation_date > simulation_date:
                raise ValueError("request chronology is missing or after completion")
            if request_payload.simulation_date != request.simulation_date:
                raise ValueError("request payload date differs from its canonical event date")
        else:
            existing_requests = (
                await self._session.scalars(
                    select(EventORM).where(
                        EventORM.sect_id == sect_id,
                        EventORM.event_type == EventType.RECORD_REVIEW_REQUESTED,
                    )
                )
            ).all()
            if any(
                (event.context or {}).get("record_review_lifecycle", {}).get("root_event_id")
                == str(root_event_id)
                for event in existing_requests
            ):
                raise ValueError("candidate omits the canonical request for this review root")

        existing_completion = await self._session.get(EventORM, completion_event_id)
        if existing_completion is not None:
            if (
                existing_completion.sect_id != sect_id
                or existing_completion.event_type is not EventType.RECORD_REVIEW_COMPLETED
            ):
                raise ValueError("completion event identity is already used by another event")
            completion_payload = RecordReviewLifecyclePayload.model_validate(
                (existing_completion.context or {}).get("record_review_lifecycle")
            )
            if (
                completion_payload.root_event_id != root_event_id
                or completion_payload.deferred_response_event_id != deferred_response_event_id
                or completion_payload.request_event_id != request_event_id
                or completion_payload.simulation_date != simulation_date
                or existing_completion.simulation_date != simulation_date
            ):
                raise ValueError("completion event identity has mismatched review lineage/date")

        sources = [
            await self._load_source(source_event_id)
            for source_event_id in sorted(candidate.source_event_ids, key=str)
        ]
        source_families: list[str] = []
        anchors = {root_event_id, deferred_response_event_id, completion_event_id}
        if request_event_id is not None:
            anchors.add(request_event_id)
        for source in sources:
            if source.sect_id != sect_id:
                raise ValueError("evidence source belongs to another sect")
            if source.event_id in anchors or source.source_family in _REVIEW_EVENT_FAMILIES:
                raise ValueError("review lifecycle events cannot be evidence sources")
            if source.simulation_date is None or source.simulation_date > simulation_date:
                raise ValueError("evidence source chronology is missing or after completion")
            if source.source_family not in _PREDICATE_SOURCE_FAMILIES[candidate.predicate_id]:
                raise ValueError("source family is not registered for this evidence predicate")
            if not await self._predicate_matches(candidate.predicate_id, source):
                raise ValueError("source does not satisfy the registered predicate declaration")
            if not await self._traces_to_review(source, anchors, sect_id):
                raise ValueError("evidence source has no canonical lineage to the reviewed root")
            source_families.append(source.source_family)

        digest_payload = {
            "schema_version": 1,
            "sect_id": str(sect_id),
            "root_event_id": str(root_event_id),
            "deferred_response_event_id": str(deferred_response_event_id),
            "request_event_id": str(request_event_id) if request_event_id else None,
            "completion_event_id": str(completion_event_id),
            "source_event_ids": [str(source.event_id) for source in sources],
            "source_families": source_families,
            "predicate_id": candidate.predicate_id,
            "predicate_version": candidate.predicate_version,
            "validator_version": VALIDATOR_VERSION,
            "simulation_date": simulation_date.isoformat(),
        }
        digest = hashlib.sha256(
            json.dumps(digest_payload, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        return ValidatedEvidenceV1(
            evidence_id=uuid.uuid5(completion_event_id, f"founding-evidence-v1:{digest}"),
            sect_id=sect_id,
            root_event_id=root_event_id,
            deferred_response_event_id=deferred_response_event_id,
            request_event_id=request_event_id,
            completion_event_id=completion_event_id,
            source_event_ids=tuple(source.event_id for source in sources),
            source_families=tuple(source_families),
            predicate_id=candidate.predicate_id,
            predicate_version=candidate.predicate_version,
            validator_version=VALIDATOR_VERSION,
            validated_at_simulation_date=simulation_date,
            validation_digest=digest,
        )

    async def verify_certificate(self, certificate: ValidatedEvidenceV1) -> bool:
        candidate = EvidenceCandidateV1(
            source_event_ids=certificate.source_event_ids,
            predicate_id=certificate.predicate_id,
            predicate_version=certificate.predicate_version,
        )
        try:
            completion = await self._session.get(EventORM, certificate.completion_event_id)
            if (
                completion is None
                or completion.sect_id != certificate.sect_id
                or completion.event_type is not EventType.RECORD_REVIEW_COMPLETED
            ):
                return False
            stored = (
                (completion.context or {})
                .get("record_review_lifecycle", {})
                .get("validated_evidence")
            )
            if stored != certificate.model_dump(mode="json"):
                return False
            recomputed = await self.validate_candidate(
                candidate,
                sect_id=certificate.sect_id,
                root_event_id=certificate.root_event_id,
                deferred_response_event_id=certificate.deferred_response_event_id,
                request_event_id=certificate.request_event_id,
                completion_event_id=certificate.completion_event_id,
                simulation_date=certificate.validated_at_simulation_date,
            )
        except (ValueError, KeyError, TypeError):
            return False
        return recomputed == certificate

    async def _load_source(self, event_id: uuid.UUID) -> _CanonicalSource:
        world = await self._session.scalar(
            select(WorldEventORM).where(WorldEventORM.event_id == event_id)
        )
        narrative = await self._session.get(EventORM, event_id)
        if world is None and narrative is None:
            raise ValueError("evidence source event does not exist")
        if world is not None and narrative is not None:
            if (
                world.sect_id != narrative.sect_id
                or world.simulation_date != narrative.simulation_date
            ):
                raise ValueError(
                    "event-store and narrative projections disagree on source ownership/date"
                )
            payload = world.payload if isinstance(world.payload, dict) else {}
            return _CanonicalSource(
                event_id=event_id,
                sect_id=world.sect_id,
                simulation_date=world.simulation_date,
                source_family=world.kind,
                payload=payload,
                parent_event_ids=self._parent_ids(
                    payload,
                    world.metadata_json if isinstance(world.metadata_json, dict) else {},
                ),
                row=world,
            )
        if world is not None:
            payload = world.payload if isinstance(world.payload, dict) else {}
            metadata = world.metadata_json if isinstance(world.metadata_json, dict) else {}
            return _CanonicalSource(
                event_id=event_id,
                sect_id=world.sect_id,
                simulation_date=world.simulation_date,
                source_family=world.kind,
                payload=payload,
                parent_event_ids=self._parent_ids(payload, metadata),
                row=world,
            )
        if narrative is None:
            raise ValueError("evidence source event does not exist")
        context = narrative.context if isinstance(narrative.context, dict) else {}
        return _CanonicalSource(
            event_id=event_id,
            sect_id=narrative.sect_id,
            simulation_date=narrative.simulation_date,
            source_family=narrative.event_type.value,
            payload=context,
            parent_event_ids=self._parent_ids(context, {}),
            row=narrative,
        )

    async def _traces_to_review(
        self,
        source: _CanonicalSource,
        anchors: set[uuid.UUID],
        sect_id: uuid.UUID,
    ) -> bool:
        pending = list(source.parent_event_ids)
        visited: set[uuid.UUID] = set()
        for _ in range(MAX_LINEAGE_HOPS):
            if not pending:
                return False
            current_id = pending.pop(0)
            if current_id in anchors:
                return True
            if current_id in visited:
                continue
            visited.add(current_id)
            try:
                parent = await self._load_source(current_id)
            except ValueError:
                return False
            if parent.sect_id != sect_id:
                return False
            pending.extend(parent.parent_event_ids)
        return False

    @staticmethod
    def _parent_ids(payload: dict[str, Any], metadata: dict[str, Any]) -> tuple[uuid.UUID, ...]:
        result: set[uuid.UUID] = set()
        for key in (
            "root_event_id",
            "source_event_id",
            "founding_situation_root_event_id",
            "deferred_response_event_id",
            "request_event_id",
        ):
            value = payload.get(key)
            if value is not None:
                try:
                    result.add(uuid.UUID(str(value)))
                except (TypeError, ValueError):
                    continue
        causation_id = metadata.get("causation_id")
        if causation_id is not None:
            with suppress(TypeError, ValueError):
                result.add(uuid.UUID(str(causation_id)))
        return tuple(sorted(result, key=str))

    async def _predicate_matches(
        self,
        predicate_id: EvidencePredicateId,
        source: _CanonicalSource,
    ) -> bool:
        payload = source.payload
        if predicate_id == "discovery_evidence_v1":
            evidence_types = payload.get("evidence_types")
            qualifier = payload.get("evidence_qualifier")
            if (
                not isinstance(evidence_types, list)
                or not 0 < len(evidence_types) <= 8
                or not isinstance(qualifier, str)
                or _QUALIFIER.fullmatch(qualifier) is None
            ):
                return False
            if not all(
                isinstance(value, str) and value in {item.value for item in EvidenceKind}
                for value in evidence_types
            ):
                return False
            actor_id = getattr(source.row, "actor_id", None)
            if actor_id is None:
                initiator_ids = (
                    await self._session.scalars(
                        select(EventParticipantORM.agent_id).where(
                            EventParticipantORM.event_id == source.event_id,
                            EventParticipantORM.role == EventParticipantRole.INITIATOR,
                        )
                    )
                ).all()
                if len(initiator_ids) != 1:
                    return False
                actor_id = initiator_ids[0]
            owned_actor_ids = (
                await self._session.scalars(
                    select(AgentORM.id).where(
                        AgentORM.id == actor_id,
                        AgentORM.sect_id == source.sect_id,
                    )
                )
            ).all()
            initiator_ids = (
                await self._session.scalars(
                    select(EventParticipantORM.agent_id).where(
                        EventParticipantORM.event_id == source.event_id,
                        EventParticipantORM.role == EventParticipantRole.INITIATOR,
                    )
                )
            ).all()
            return actor_id in owned_actor_ids and actor_id in initiator_ids
        if predicate_id == "discovery_contest_v1":
            declarations = payload.get("interpretation_evidence")
            if not isinstance(declarations, list) or not declarations:
                return False
            return all(
                isinstance(item, dict)
                and _is_uuid(item.get("discovery_id"))
                and isinstance(item.get("candidate_key"), str)
                and bool(item["candidate_key"].strip())
                and item.get("evidence_kind")
                in {value.value for value in InterpretationEvidenceKind}
                and item.get("polarity") in {value.value for value in EvidencePolarity}
                for item in declarations
            )
        if predicate_id == "historical_site_origin_v1":
            facts = payload.get("site_origin_facts")
            if not isinstance(facts, dict):
                return False
            try:
                origin = SiteOriginFacts(
                    source_event_id=source.event_id,
                    source_event_kind=_SITE_ORIGIN_EVENT_KIND[str(facts["family"])],
                    family=SiteOriginFamily(str(facts["family"])),
                    subject_id=uuid.UUID(str(facts["subject_id"])),
                    region_id=uuid.UUID(str(facts["region_id"])),
                    origin_sect_id=uuid.UUID(str(facts["origin_sect_id"]))
                    if facts.get("origin_sect_id")
                    else None,
                    visibility_scope=VisibilityScope(str(facts["visibility_scope"])),
                    source_facts=facts,
                    public_exposure=facts.get("public_exposure") is True,
                )
            except (KeyError, TypeError, ValueError):
                return False
            return SiteLifecycle.evaluate_origin(origin).qualifies
        if predicate_id == "tradition_evidence_v1":
            return payload.get("system") == "tradition" and payload.get("stage") in {
                "emerging",
                "established",
            }
        if predicate_id == "sect_evolution_v1":
            return (
                payload.get("system") == "sect_evolution"
                and payload.get("stage") in {"discovered", "established"}
                and payload.get("is_drift") is not True
            )
        if predicate_id == "legendary_evidence_v1":
            declarations = payload.get("legendary_evidence")
            if not isinstance(declarations, list) or not declarations:
                return False
            for item in declarations:
                if not isinstance(item, dict) or not _is_uuid(item.get("generation_id")):
                    continue
                try:
                    evidence_kind = LegendaryEvidenceKind(str(item.get("evidence_kind")))
                    polarity = LegendaryPolarity(str(item.get("polarity")))
                except ValueError:
                    continue
                if LegendaryDiscoveryService._source_qualifies(
                    evidence_kind=evidence_kind,
                    polarity=polarity,
                    source_type="world" if isinstance(source.row, WorldEventORM) else "event",
                    source=source.row,
                    declaration=item,
                ):
                    return True
            return False
        if predicate_id == "world_history_evidence_v1":
            declarations = payload.get("world_history_evidence")
            if not isinstance(declarations, list) or not declarations:
                return False
            engine = WorldHistoryEngine(self._session)
            for item in declarations:
                if not isinstance(item, dict):
                    continue
                try:
                    entity_id = uuid.UUID(str(item["entity_id"]))
                    generation_id = uuid.UUID(str(item["generation_id"]))
                    kind = HistoryEvidenceKind(str(item["evidence_kind"]))
                    history_polarity = HistoryPolarity(str(item["polarity"]))
                    weight = int(item.get("weight", 1))
                except (KeyError, TypeError, ValueError):
                    continue
                if await engine._source_qualifies(
                    source=source.row,
                    source_type="world" if isinstance(source.row, WorldEventORM) else "event",
                    entity_id=entity_id,
                    evidence_kind=kind,
                    polarity=history_polarity,
                    generation_id=generation_id,
                    weight=weight,
                ):
                    return True
            return False
        return False


def _is_uuid(value: object) -> bool:
    try:
        uuid.UUID(str(value))
    except (TypeError, ValueError):
        return False
    return True
