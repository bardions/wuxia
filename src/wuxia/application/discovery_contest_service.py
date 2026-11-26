"""Transactional persistence for source-cited discovery contests."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from hashlib import sha256

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.domain.discoveries.contests import (
    CandidateScore,
    ContestOutcome,
    ContestResolution,
    DiscoveryContest,
    EvidencePolarity,
    InterpretationCandidate,
    InterpretationEvidence,
    InterpretationEvidenceKind,
    ResolutionEngine,
    ResolutionEvidence,
    ResolutionRejection,
)
from wuxia.domain.discoveries.lifecycle import DiscoveryLifecycleState
from wuxia.domain.event_sourcing.events import (
    RECORD_REVIEW_EVENT_KINDS,
    DiscoveryContestCandidateEvent,
    DiscoveryContestConsensusEvidenceEvent,
    DiscoveryContestDisputeEvidenceEvent,
    DiscoveryContestResolvedEvent,
    DiscoveryContestSchismEvidenceEvent,
    DiscoveryContestSynthesisEvidenceEvent,
    EventMetadata,
)
from wuxia.domain.events.models import EventType
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.discovery_contests import (
    DiscoveryContestORM,
    DiscoveryContestResolutionORM,
    InterpretationCandidateORM,
    InterpretationEvidenceORM,
)
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.lost_discoveries import LostDiscoveryORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.world_events import WorldEventORM
from wuxia.infrastructure.event_sourcing.outbox import EventOutbox
from wuxia.infrastructure.event_sourcing.postgres_event_store import PostgresEventStore

_RESOLUTION_EVIDENCE_EVENT = {
    ContestOutcome.CONSENSUS: DiscoveryContestConsensusEvidenceEvent,
    ContestOutcome.PERMANENT_DISPUTE: DiscoveryContestDisputeEvidenceEvent,
    ContestOutcome.SCHISM: DiscoveryContestSchismEvidenceEvent,
    ContestOutcome.SYNTHESIS: DiscoveryContestSynthesisEvidenceEvent,
}


class DiscoveryContestService:
    """Candidate evidence and resolution event commit atomically with their projections."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._engine = ResolutionEngine()
        self._event_store = PostgresEventStore(
            lambda: session,
            outbox=EventOutbox(lambda: session),
        )

    async def record_resolution_evidence(
        self,
        *,
        contest_id: uuid.UUID,
        actor_id: uuid.UUID,
        idempotency_key: str,
        outcome: ContestOutcome,
        candidate_keys: tuple[str, ...],
        evidence_event_ids: tuple[uuid.UUID, ...],
        occurred_at: datetime,
        component_candidate_keys: tuple[str, ...] = (),
    ) -> uuid.UUID:
        """Append a validated, explicit canonical resolution directive."""
        key = idempotency_key.strip()
        if not key or len(key) > 160:
            raise ValueError("idempotency_key must contain 1-160 characters")
        if occurred_at.tzinfo is None:
            raise ValueError("occurred_at must be timezone-aware")
        contest_row = await self._session.scalar(
            select(DiscoveryContestORM)
            .where(DiscoveryContestORM.id == contest_id)
            .with_for_update()
        )
        if contest_row is None:
            raise ValueError("only an open discovery contest may receive a resolution directive")
        sect = await self._session.get(SectORM, contest_row.sect_id)
        if sect is None:
            raise ValueError("contest sect does not exist")
        if actor_id != sect.player_id:
            actor = await self._session.scalar(
                select(AgentORM.id).where(
                    AgentORM.id == actor_id,
                    AgentORM.sect_id == contest_row.sect_id,
                )
            )
            if actor is None:
                raise PermissionError("resolution actor must belong to the contest sect")

        candidates = await self._load_candidates(contest_id)
        directive_id = uuid.uuid5(
            uuid.NAMESPACE_URL,
            f"wuxia:discovery-contest-resolution-evidence-v1:{contest_id}:{key}",
        )
        directive = ResolutionEvidence(
            source_event_id=directive_id,
            outcome=outcome,
            candidate_keys=tuple(sorted(candidate_keys)),
            evidence_event_ids=tuple(sorted(evidence_event_ids, key=str)),
            component_candidate_keys=tuple(sorted(component_candidate_keys)),
        )
        preview = self._engine.resolve(
            DiscoveryContest(
                id=contest_row.id,
                discovery_id=contest_row.discovery_id,
                sect_id=contest_row.sect_id,
                candidates=candidates,
            ),
            directive,
        )
        if isinstance(preview, ResolutionRejection):
            raise ValueError(f"resolution evidence rejected: {preview.value}")
        existing_directive = await self._session.scalar(
            select(WorldEventORM).where(WorldEventORM.event_id == directive_id)
        )
        if contest_row.status != "open" and existing_directive is None:
            raise ValueError("resolved contests cannot accept a new resolution directive")
        evidence_dates = []
        for evidence_event_id in preview.evidence_event_ids:
            cited_event = await self._require_world_event(evidence_event_id)
            if cited_event.sect_id != contest_row.sect_id:
                raise ValueError("resolution evidence must cite events in the same sect")
            if cited_event.simulation_date is None:
                raise ValueError("resolution evidence requires canonical simulation dates")
            evidence_dates.append(cited_event.simulation_date)
        resolution_date = max(evidence_dates)

        payload = {
            "resolution_kind": f"discovery.contest.resolution.{outcome.value}",
            "discovery_contest_resolution": {
                "contest_id": str(contest_id),
                "outcome": outcome.value,
                "candidate_keys": list(directive.candidate_keys),
                "component_candidate_keys": list(directive.component_candidate_keys),
                "evidence_event_ids": [str(value) for value in directive.evidence_event_ids],
                "ruleset_version": preview.ruleset_version,
            },
        }
        await self._event_store.append_many_in_session(
            self._session,
            [
                _RESOLUTION_EVIDENCE_EVENT[outcome](
                    meta=EventMetadata(
                        event_id=directive_id,
                        stream_id=contest_row.sect_id,
                        actor_id=actor_id,
                        sect_id=contest_row.sect_id,
                        occurred_at=occurred_at,
                        simulation_date=resolution_date,
                    ),
                    payload=payload,
                )
            ],
        )
        await self._session.flush()
        return directive_id

    async def record_candidate(
        self,
        *,
        discovery_id: uuid.UUID,
        candidate_key: str,
        evidence_event_ids: tuple[uuid.UUID, ...],
        synthesized_from: tuple[str, ...] = (),
    ) -> InterpretationCandidate:
        discovery = await self._session.scalar(
            select(LostDiscoveryORM).where(LostDiscoveryORM.id == discovery_id).with_for_update()
        )
        if discovery is None:
            raise ValueError("contest candidate requires a persisted discovery")
        if discovery.lifecycle_state != DiscoveryLifecycleState.DISCOVERY.value:
            raise ValueError("contests may only open for discoveries in the discovery state")
        contest_id = uuid.uuid5(discovery_id, "discovery-contest-v1")
        now = datetime.now(UTC)
        await self._session.execute(
            insert(DiscoveryContestORM)
            .values(
                id=contest_id,
                discovery_id=discovery.id,
                sect_id=discovery.sect_id,
                status="open",
                outcome=None,
                version=0,
                last_event_id=None,
                created_at=now,
                updated_at=now,
            )
            .on_conflict_do_nothing(constraint="uq_discovery_contest_discovery")
        )
        contest_row = await self._session.scalar(
            select(DiscoveryContestORM)
            .where(DiscoveryContestORM.id == contest_id)
            .with_for_update()
        )
        if contest_row is None or contest_row.sect_id != discovery.sect_id:
            raise ValueError("discovery contest ownership mismatch")
        candidate = await self._candidate_from_sources(
            contest_id=contest_id,
            discovery_id=discovery.id,
            sect_id=discovery.sect_id,
            candidate_key=candidate_key,
            evidence_event_ids=evidence_event_ids,
            synthesized_from=synthesized_from,
        )
        existing = await self._session.scalar(
            select(InterpretationCandidateORM).where(
                InterpretationCandidateORM.contest_id == contest_id,
                InterpretationCandidateORM.candidate_key == candidate.candidate_key,
            )
        )
        citation_signature = self._citation_signature(candidate.evidence)
        if existing is not None:
            stored = await self._candidate_evidence(existing.id)
            if (
                self._citation_signature(stored) != citation_signature
                or tuple(existing.synthesized_from) != candidate.synthesized_from
            ):
                raise ValueError(
                    "candidate identity is immutable; use a new key for another reading"
                )
            return candidate
        if contest_row.status != "open":
            raise ValueError("resolved contests cannot accept new candidates")

        candidate_event_id = uuid.uuid5(candidate.id, "discovery-contest-candidate-recorded-v1")
        sect = await self._session.get(SectORM, discovery.sect_id)
        if sect is None:
            raise ValueError("discovery sect no longer exists")
        await self._session.execute(
            insert(InterpretationCandidateORM)
            .values(
                id=candidate.id,
                contest_id=contest_id,
                candidate_key=candidate.candidate_key,
                synthesized_from=list(candidate.synthesized_from),
                created_event_id=candidate_event_id,
                created_at=now,
            )
            .on_conflict_do_nothing(constraint="uq_interpretation_candidate_key")
        )
        for citation in candidate.evidence:
            await self._session.execute(
                insert(InterpretationEvidenceORM)
                .values(
                    id=citation.citation_id(candidate.id),
                    candidate_id=candidate.id,
                    source_event_id=citation.source_event_id,
                    evidence_kind=citation.evidence_kind.value,
                    polarity=citation.polarity.value,
                    weight=citation.weight,
                )
                .on_conflict_do_nothing(constraint="uq_interpretation_evidence_citation")
            )

        event_payload = {
            "contest_id": str(contest_id),
            "discovery_id": str(discovery.id),
            "candidate_id": str(candidate.id),
            "candidate_key": candidate.candidate_key,
            "synthesized_from": list(candidate.synthesized_from),
            "evidence": [
                {
                    "evidence_id": str(item.citation_id(candidate.id)),
                    "source_event_id": str(item.source_event_id),
                    "evidence_kind": item.evidence_kind.value,
                    "polarity": item.polarity.value,
                    "weight": item.weight,
                }
                for item in candidate.evidence
            ],
        }
        self._session.add(
            EventORM(
                id=candidate_event_id,
                sect_id=discovery.sect_id,
                event_type=EventType.DISCOVERY,
                severity=0.45,
                context={
                    "system": "discovery_contest",
                    "kind": "candidate_recorded",
                    **event_payload,
                },
                occurred_at=now,
            )
        )
        await self._event_store.append_many_in_session(
            self._session,
            [
                DiscoveryContestCandidateEvent(
                    meta=EventMetadata(
                        event_id=candidate_event_id,
                        stream_id=discovery.sect_id,
                        actor_id=sect.player_id,
                        sect_id=discovery.sect_id,
                        occurred_at=now,
                        correlation_id=discovery_id,
                        causation_id=candidate.evidence[0].source_event_id,
                    ),
                    payload=event_payload,
                )
            ],
        )
        await self._session.flush()
        return candidate

    async def resolve(
        self, *, contest_id: uuid.UUID, source_event_id: uuid.UUID
    ) -> ContestResolution:
        source = await self._require_world_event(source_event_id)
        raw = source.payload.get("discovery_contest_resolution")
        if not isinstance(raw, dict) or raw.get("contest_id") != str(contest_id):
            raise ValueError("canonical resolution source lacks matching contest facts")
        try:
            directive = ResolutionEvidence(
                source_event_id=source.event_id,
                outcome=ContestOutcome(str(raw["outcome"])),
                candidate_keys=tuple(str(value) for value in raw["candidate_keys"]),
                evidence_event_ids=tuple(
                    uuid.UUID(str(value)) for value in raw["evidence_event_ids"]
                ),
                component_candidate_keys=tuple(
                    str(value) for value in raw.get("component_candidate_keys", [])
                ),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("invalid structured contest resolution evidence") from exc

        contest_row = await self._session.scalar(
            select(DiscoveryContestORM)
            .where(DiscoveryContestORM.id == contest_id)
            .with_for_update()
        )
        if contest_row is None or contest_row.sect_id != source.sect_id:
            raise ValueError("contest is unavailable in the resolution source sect")
        expected_source_kind = f"discovery.contest.resolution.{directive.outcome.value}"
        if (
            source.kind != expected_source_kind
            or source.payload.get("resolution_kind") != expected_source_kind
        ):
            raise ValueError("resolution source kind does not match its structured outcome")
        existing = await self._session.get(
            DiscoveryContestResolutionORM,
            uuid.uuid5(
                source.event_id,
                f"discovery-contest-resolution-v1:{contest_id}:{directive.outcome.value}",
            ),
        )
        if existing is not None:
            return self._resolution_from_row(existing)
        if contest_row.status != "open":
            raise ValueError("discovery contest is already resolved")

        candidates = await self._load_candidates(contest_id)
        contest = DiscoveryContest(
            id=contest_row.id,
            discovery_id=contest_row.discovery_id,
            sect_id=contest_row.sect_id,
            candidates=candidates,
        )
        result = self._engine.resolve(contest, directive)
        if isinstance(result, ResolutionRejection):
            raise ValueError(f"resolution rejected: {result.value}")
        for evidence_event_id in result.evidence_event_ids:
            evidence_source = await self._require_world_event(evidence_event_id)
            if evidence_source.sect_id != contest_row.sect_id:
                raise ValueError("resolution evidence must come from the same sect")

        contest_row.status = "resolved"
        contest_row.outcome = result.outcome.value
        contest_row.version += 1
        contest_row.last_event_id = result.id
        contest_row.updated_at = source.occurred_at
        scores_payload = [
            {
                "candidate_id": str(score.candidate_id),
                "candidate_key": score.candidate_key,
                "support_score": score.support_score,
                "contradiction_score": score.contradiction_score,
                "net_score": score.net_score,
                "supporting_event_ids": [str(value) for value in score.supporting_event_ids],
                "contradicting_event_ids": [str(value) for value in score.contradicting_event_ids],
                "independently_supported": score.independently_supported,
            }
            for score in result.scores
        ]
        event_payload = {
            "contest_id": str(contest_id),
            "discovery_id": str(contest_row.discovery_id),
            "source_event_id": str(source.event_id),
            "outcome": result.outcome.value,
            "candidate_keys": list(result.candidate_keys),
            "component_candidate_keys": list(result.component_candidate_keys),
            "evidence_event_ids": [str(value) for value in result.evidence_event_ids],
            "scores": scores_payload,
            "ruleset_version": result.ruleset_version,
        }
        self._session.add(
            DiscoveryContestResolutionORM(
                event_id=result.id,
                contest_id=contest_id,
                source_event_id=source.event_id,
                outcome=result.outcome.value,
                candidate_keys=list(result.candidate_keys),
                component_candidate_keys=list(result.component_candidate_keys),
                evidence_event_ids=[str(value) for value in result.evidence_event_ids],
                scores=scores_payload,
                ruleset_version=result.ruleset_version,
                occurred_at=source.occurred_at,
            )
        )
        self._session.add(
            EventORM(
                id=result.id,
                sect_id=contest_row.sect_id,
                event_type=EventType.DISCOVERY,
                severity=0.8,
                context={"system": "discovery_contest", "kind": "resolved", **event_payload},
                occurred_at=source.occurred_at,
            )
        )
        await self._event_store.append_many_in_session(
            self._session,
            [
                DiscoveryContestResolvedEvent(
                    meta=EventMetadata(
                        event_id=result.id,
                        stream_id=contest_row.sect_id,
                        actor_id=source.actor_id,
                        sect_id=contest_row.sect_id,
                        occurred_at=source.occurred_at,
                        correlation_id=source.event_id,
                        causation_id=source.event_id,
                    ),
                    payload=event_payload,
                )
            ],
        )
        await self._session.flush()
        return result

    async def _candidate_from_sources(
        self,
        *,
        contest_id: uuid.UUID,
        discovery_id: uuid.UUID,
        sect_id: uuid.UUID,
        candidate_key: str,
        evidence_event_ids: tuple[uuid.UUID, ...],
        synthesized_from: tuple[str, ...],
    ) -> InterpretationCandidate:
        normalized_key = candidate_key.strip().lower()
        if not evidence_event_ids or len(set(evidence_event_ids)) != len(evidence_event_ids):
            raise ValueError("candidate requires unique canonical evidence event IDs")
        evidence: list[InterpretationEvidence] = []
        for event_id in evidence_event_ids:
            source = await self._require_world_event(event_id)
            if source.kind in {kind.value for kind in RECORD_REVIEW_EVENT_KINDS}:
                raise ValueError("review lifecycle events cannot be discovery evidence")
            if source.sect_id != sect_id:
                raise ValueError("interpretation evidence must be from the discovery sect")
            declarations = source.payload.get("interpretation_evidence")
            matches = (
                [
                    declaration
                    for declaration in declarations
                    if isinstance(declarations, list)
                    and isinstance(declaration, dict)
                    and declaration.get("discovery_id") == str(discovery_id)
                    and declaration.get("candidate_key") == normalized_key
                ]
                if isinstance(declarations, list)
                else []
            )
            if len(matches) != 1:
                raise ValueError(
                    "source must declare exactly one matching interpretation evidence fact"
                )
            try:
                evidence.append(
                    InterpretationEvidence(
                        source_event_id=event_id,
                        evidence_kind=InterpretationEvidenceKind(matches[0]["evidence_kind"]),
                        polarity=EvidencePolarity(matches[0]["polarity"]),
                    )
                )
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(
                    "canonical interpretation evidence has invalid kind or polarity"
                ) from exc
        return InterpretationCandidate.create(
            contest_id=contest_id,
            candidate_key=normalized_key,
            evidence=tuple(evidence),
            synthesized_from=synthesized_from,
        )

    async def _load_candidates(self, contest_id: uuid.UUID) -> tuple[InterpretationCandidate, ...]:
        candidate_rows = (
            await self._session.scalars(
                select(InterpretationCandidateORM)
                .where(InterpretationCandidateORM.contest_id == contest_id)
                .order_by(InterpretationCandidateORM.candidate_key)
            )
        ).all()
        result = []
        for row in candidate_rows:
            result.append(
                InterpretationCandidate(
                    id=row.id,
                    contest_id=row.contest_id,
                    candidate_key=row.candidate_key,
                    evidence=tuple(await self._candidate_evidence(row.id)),
                    synthesized_from=tuple(row.synthesized_from or ()),
                )
            )
        return tuple(result)

    async def _candidate_evidence(
        self, candidate_id: uuid.UUID
    ) -> tuple[InterpretationEvidence, ...]:
        rows = (
            await self._session.scalars(
                select(InterpretationEvidenceORM)
                .where(InterpretationEvidenceORM.candidate_id == candidate_id)
                .order_by(InterpretationEvidenceORM.source_event_id)
            )
        ).all()
        return tuple(
            InterpretationEvidence(
                source_event_id=row.source_event_id,
                evidence_kind=InterpretationEvidenceKind(row.evidence_kind),
                polarity=EvidencePolarity(row.polarity),
            )
            for row in rows
        )

    async def _require_world_event(self, event_id: uuid.UUID) -> WorldEventORM:
        source = await self._session.scalar(
            select(WorldEventORM).where(WorldEventORM.event_id == event_id)
        )
        if source is None:
            raise ValueError("evidence must reference a canonical world event")
        return source

    @staticmethod
    def _citation_signature(evidence: tuple[InterpretationEvidence, ...]) -> str:
        serialized = [
            (str(item.source_event_id), item.evidence_kind.value, item.polarity.value)
            for item in evidence
        ]
        return sha256(json.dumps(sorted(serialized), separators=(",", ":")).encode()).hexdigest()

    @staticmethod
    def _resolution_from_row(row: DiscoveryContestResolutionORM) -> ContestResolution:
        scores = tuple(
            CandidateScore(
                candidate_id=uuid.UUID(str(item["candidate_id"])),
                candidate_key=str(item["candidate_key"]),
                support_score=int(item["support_score"]),
                contradiction_score=int(item["contradiction_score"]),
                net_score=int(item["net_score"]),
                supporting_event_ids=tuple(
                    uuid.UUID(str(value)) for value in item["supporting_event_ids"]
                ),
                contradicting_event_ids=tuple(
                    uuid.UUID(str(value)) for value in item["contradicting_event_ids"]
                ),
                independently_supported=bool(item["independently_supported"]),
            )
            for item in row.scores
        )
        return ContestResolution(
            id=row.event_id,
            contest_id=row.contest_id,
            outcome=ContestOutcome(row.outcome),
            candidate_keys=tuple(row.candidate_keys),
            component_candidate_keys=tuple(row.component_candidate_keys),
            evidence_event_ids=tuple(uuid.UUID(str(value)) for value in row.evidence_event_ids),
            scores=scores,
            ruleset_version=row.ruleset_version,
        )
