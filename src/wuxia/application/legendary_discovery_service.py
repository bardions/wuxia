"""Materialize history-derived legendary interpretations from cited canonical events."""

from __future__ import annotations

import json
import re
import uuid
from collections import defaultdict
from datetime import UTC, date, datetime
from hashlib import sha256

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.domain.discoveries.legendary import (
    LegendaryCandidate,
    LegendaryConcept,
    LegendaryDiscovery,
    LegendaryDiscoveryResolver,
    LegendaryEvaluation,
    LegendaryEvidence,
    LegendaryEvidenceKind,
    LegendaryPolarity,
    LegendaryStatus,
)
from wuxia.domain.event_sourcing.events import (
    RECORD_REVIEW_EVENT_KINDS,
    EventMetadata,
    LegendaryDiscoveryEvaluatedEvent,
)
from wuxia.domain.events.models import RECORD_REVIEW_EVENT_TYPES, EventType
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.legendary_discoveries import (
    LegendaryDiscoveryORM,
    LegendaryEvaluationORM,
    LegendaryEvidenceORM,
)
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.world_events import WorldEventORM
from wuxia.infrastructure.event_sourcing.outbox import EventOutbox
from wuxia.infrastructure.event_sourcing.postgres_event_store import PostgresEventStore

_COUNTEREVIDENCE_KEY = re.compile(r"^[a-z][a-z0-9_.-]{0,79}$")


class LegendaryDiscoveryService:
    """The caller supplies source event IDs; only exact structured facts are considered."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._resolver = LegendaryDiscoveryResolver()
        self._event_store = PostgresEventStore(
            lambda: session,
            outbox=EventOutbox(lambda: session),
        )

    async def evaluate_history(
        self,
        *,
        sect_id: uuid.UUID,
        source_event_ids: tuple[uuid.UUID, ...],
    ) -> tuple[LegendaryEvaluation, ...]:
        if len(set(source_event_ids)) != len(source_event_ids):
            raise ValueError("legendary source event IDs must be unique")
        if len(source_event_ids) > 512:
            raise ValueError("legendary evidence round exceeds the 512-source bound")
        sect = await self._session.get(SectORM, sect_id)
        if sect is None:
            raise ValueError("legendary evaluation requires an existing sect")
        if not source_event_ids:
            return ()

        world_rows = (
            await self._session.scalars(
                select(WorldEventORM).where(WorldEventORM.event_id.in_(source_event_ids))
            )
        ).all()
        narrative_rows = (
            await self._session.scalars(select(EventORM).where(EventORM.id.in_(source_event_ids)))
        ).all()
        source_by_id: dict[uuid.UUID, tuple[str, WorldEventORM | EventORM]] = {
            row.event_id: ("world", row) for row in world_rows
        }
        source_by_id.update({row.id: ("event", row) for row in narrative_rows})

        missing = set(source_event_ids) - set(source_by_id)
        if missing:
            raise ValueError("legendary evidence must cite persisted canonical events")
        evidence_by_concept: dict[LegendaryConcept, dict[uuid.UUID, LegendaryEvidence]] = (
            defaultdict(dict)
        )
        generic_scars: dict[uuid.UUID, LegendaryEvidence] = {}
        simulation_date_by_source: dict[uuid.UUID, date] = {}
        for event_id in sorted(set(source_event_ids), key=str):
            source_type, source = source_by_id[event_id]
            if source_type == "world":
                if not isinstance(source, WorldEventORM):
                    raise TypeError("world source must be a WorldEventORM")
                if source.kind in {kind.value for kind in RECORD_REVIEW_EVENT_KINDS}:
                    continue
                payload = source.payload
            else:
                if not isinstance(source, EventORM):
                    raise TypeError("event source must be an EventORM")
                if source.event_type in RECORD_REVIEW_EVENT_TYPES:
                    continue
                payload = source.context
            source_sect_id = source.sect_id
            if source_sect_id != sect_id:
                raise ValueError("legendary evidence must come from the evaluated sect")
            if source.simulation_date is None:
                raise ValueError("legendary evidence source requires canonical simulation_date")
            simulation_date_by_source[event_id] = source.simulation_date
            declarations = payload.get("legendary_evidence") if isinstance(payload, dict) else None
            if not isinstance(declarations, list):
                continue
            for declaration in declarations:
                parsed = self._parse_declaration(
                    declaration,
                    source_type=source_type,
                    source=source,
                    sect_id=sect_id,
                )
                if parsed is None:
                    continue
                concept, evidence = parsed
                if concept is None:
                    generic_scars[evidence.id] = evidence
                else:
                    evidence_by_concept[concept][evidence.id] = evidence

        for concept_evidence in evidence_by_concept.values():
            concept_evidence.update(generic_scars)

        candidates = tuple(
            LegendaryCandidate.create(
                sect_id=sect_id,
                concept=concept,
                evidence=tuple(
                    sorted(
                        evidence.values(),
                        key=lambda item: (
                            str(item.generation_id),
                            str(item.source_event_id),
                            item.evidence_kind.value,
                        ),
                    )
                ),
            )
            for concept, evidence in sorted(
                evidence_by_concept.items(), key=lambda item: item[0].value
            )
        )
        evaluations = self._resolver.evaluate_history(candidates)
        if not evaluations:
            return ()

        evaluated_at_simulation_date = max(
            simulation_date_by_source[event_id]
            for evaluation in evaluations
            for event_id in evaluation.evidence_event_ids
        )
        evaluated_at = max(
            self._aware_utc(source_by_id[event_id][1].occurred_at)
            for evaluation in evaluations
            for event_id in evaluation.evidence_event_ids
        )
        for evaluation in evaluations:
            await self._persist_evaluation(
                evaluation,
                evaluated_at=evaluated_at,
                evaluated_at_simulation_date=evaluated_at_simulation_date,
                actor_id=sect.player_id,
            )
        await self._session.flush()
        return evaluations

    def _parse_declaration(
        self,
        declaration: object,
        *,
        source_type: str,
        source: WorldEventORM | EventORM,
        sect_id: uuid.UUID,
    ) -> tuple[LegendaryConcept | None, LegendaryEvidence] | None:
        if not isinstance(declaration, dict):
            return None
        try:
            raw_concept = str(declaration["concept"])
            concept = None if raw_concept == "*" else LegendaryConcept(raw_concept)
            generation_id = uuid.UUID(str(declaration["generation_id"]))
            evidence_kind = LegendaryEvidenceKind(str(declaration["evidence_kind"]))
            polarity = LegendaryPolarity(str(declaration["polarity"]))
            raw_weight = declaration.get("weight", 1)
            if not isinstance(raw_weight, int) or isinstance(raw_weight, bool):
                return None
            weight = raw_weight
        except (KeyError, TypeError, ValueError):
            return None
        if concept is None and evidence_kind is not LegendaryEvidenceKind.HISTORICAL_SCAR:
            return None
        if not self._source_qualifies(
            evidence_kind=evidence_kind,
            polarity=polarity,
            source_type=source_type,
            source=source,
            declaration=declaration,
        ):
            return None
        return concept, LegendaryEvidence.create(
            source_event_id=source.event_id if isinstance(source, WorldEventORM) else source.id,
            generation_id=generation_id,
            evidence_kind=evidence_kind,
            polarity=polarity,
            weight=weight,
        )

    @staticmethod
    def _source_qualifies(
        *,
        evidence_kind: LegendaryEvidenceKind,
        polarity: LegendaryPolarity,
        source_type: str,
        source: WorldEventORM | EventORM,
        declaration: dict[str, object],
    ) -> bool:
        if source_type == "world":
            if not isinstance(source, WorldEventORM) or source.kind in {
                kind.value for kind in RECORD_REVIEW_EVENT_KINDS
            }:
                return False
        elif source_type == "event":
            if not isinstance(source, EventORM) or source.event_type in RECORD_REVIEW_EVENT_TYPES:
                return False
        else:
            return False
        if evidence_kind is LegendaryEvidenceKind.COUNTER_EVIDENCE:
            basis_key = declaration.get("counterevidence_basis")
            return (
                polarity is LegendaryPolarity.CONTRADICTS
                and isinstance(basis_key, str)
                and _COUNTEREVIDENCE_KEY.fullmatch(basis_key) is not None
                and isinstance(source, WorldEventORM | EventORM)
            )
        if polarity is not LegendaryPolarity.SUPPORTS:
            return False
        if evidence_kind is LegendaryEvidenceKind.HISTORICAL_SCAR:
            if (
                source_type != "world"
                or not isinstance(source, WorldEventORM)
                or source.kind != "world.disaster.archive_destroyed"
            ):
                return False
            payload = source.payload if isinstance(source.payload, dict) else {}
            disaster = payload.get("disaster")
            impact = payload.get("archive_impact")
            if not isinstance(disaster, dict) or not isinstance(impact, dict):
                return False
            loss_profile = impact.get("knowledge_loss_profile")
            lost_discoveries = (
                loss_profile.get("discoveries_lost", []) if isinstance(loss_profile, dict) else []
            )
            try:
                records_lost = int(impact.get("records_lost", 0))
            except (TypeError, ValueError):
                return False
            return disaster.get("impact_state") == "committed" and (
                records_lost > 0 or bool(lost_discoveries)
            )
        if source_type != "event" or not isinstance(source, EventORM):
            return False
        context = source.context if isinstance(source.context, dict) else {}
        if evidence_kind is LegendaryEvidenceKind.TRADITION:
            return (
                source.event_type.value == "discovery"
                and context.get("system") == "tradition"
                and context.get("stage") in {"emerging", "established"}
            )
        if evidence_kind is LegendaryEvidenceKind.DISCOVERY:
            return source.event_type.value == "discovery" and (
                context.get("system") == "sect_evolution"
                and context.get("stage") in {"discovered", "established"}
                and not context.get("is_drift", False)
                or context.get("system") == "lost_discovery_lifecycle"
                and context.get("to_state") in {"discovery", "tradition", "legacy", "rediscovered"}
            )
        return False

    async def _persist_evaluation(
        self,
        evaluation: LegendaryEvaluation,
        *,
        evaluated_at: datetime,
        evaluated_at_simulation_date: date,
        actor_id: uuid.UUID,
    ) -> None:
        discovery = LegendaryDiscovery.from_evaluation(evaluation)
        await self._session.execute(
            insert(LegendaryDiscoveryORM)
            .values(
                id=discovery.id,
                sect_id=discovery.sect_id,
                concept=discovery.concept.value,
                status=discovery.status.value,
                evaluation_event_id=evaluation.id,
                generation_ids=[str(value) for value in evaluation.generation_ids],
                advantage_key=discovery.tradeoff.advantage_key if discovery.tradeoff else None,
                vulnerability_key=discovery.tradeoff.vulnerability_key
                if discovery.tradeoff
                else None,
                updated_at=evaluated_at,
            )
            .on_conflict_do_update(
                constraint="uq_legendary_discovery_sect_concept",
                set_={
                    "status": discovery.status.value,
                    "evaluation_event_id": evaluation.id,
                    "generation_ids": [str(value) for value in evaluation.generation_ids],
                    "advantage_key": discovery.tradeoff.advantage_key
                    if discovery.tradeoff
                    else None,
                    "vulnerability_key": discovery.tradeoff.vulnerability_key
                    if discovery.tradeoff
                    else None,
                    "updated_at": evaluated_at,
                },
            )
        )
        for evidence in evaluation.evidence:
            await self._session.execute(
                insert(LegendaryEvidenceORM)
                .values(
                    id=uuid.uuid5(discovery.id, f"legendary-evidence-link-v1:{evidence.id}"),
                    legendary_discovery_id=discovery.id,
                    source_event_id=evidence.source_event_id,
                    generation_id=evidence.generation_id,
                    evidence_kind=evidence.evidence_kind.value,
                    polarity=evidence.polarity.value,
                    weight=evidence.weight,
                )
                .on_conflict_do_nothing(constraint="uq_legendary_discovery_evidence")
            )
        existing = await self._session.get(LegendaryEvaluationORM, evaluation.id)
        if existing is not None:
            return
        self._session.add(
            LegendaryEvaluationORM(
                event_id=evaluation.id,
                legendary_discovery_id=discovery.id,
                evidence_digest=self._digest(evaluation),
                status=evaluation.status.value,
                support_score=evaluation.support_score,
                counter_score=evaluation.counter_score,
                evidence_event_ids=[str(value) for value in evaluation.evidence_event_ids],
                generation_ids=[str(value) for value in evaluation.generation_ids],
                tradeoff=(
                    {
                        "advantage_key": evaluation.tradeoff.advantage_key,
                        "vulnerability_key": evaluation.tradeoff.vulnerability_key,
                    }
                    if evaluation.tradeoff
                    else None
                ),
                ruleset_version=evaluation.ruleset_version,
                occurred_at=evaluated_at,
            )
        )
        payload = {
            "legendary_discovery_id": str(discovery.id),
            "concept": evaluation.concept.value,
            "status": evaluation.status.value,
            "support_score": evaluation.support_score,
            "counter_score": evaluation.counter_score,
            "net_score": evaluation.net_score,
            "generation_ids": [str(value) for value in evaluation.generation_ids],
            "tradition_generation_ids": [
                str(value) for value in evaluation.tradition_generation_ids
            ],
            "discovery_generation_ids": [
                str(value) for value in evaluation.discovery_generation_ids
            ],
            "historical_scar_source_event_ids": [
                str(value) for value in evaluation.scar_source_event_ids
            ],
            "counter_evidence_source_event_ids": [
                str(value) for value in evaluation.counter_source_event_ids
            ],
            "evidence_event_ids": [str(value) for value in evaluation.evidence_event_ids],
            "advantage_key": evaluation.tradeoff.advantage_key if evaluation.tradeoff else None,
            "vulnerability_key": evaluation.tradeoff.vulnerability_key
            if evaluation.tradeoff
            else None,
            "ruleset_version": evaluation.ruleset_version,
        }
        self._session.add(
            EventORM(
                id=evaluation.id,
                sect_id=evaluation.sect_id,
                event_type=EventType.DISCOVERY,
                severity=0.82 if evaluation.status is LegendaryStatus.EMERGENT else 0.72,
                context={"system": "legendary_discovery", **payload},
                occurred_at=evaluated_at,
                simulation_date=evaluated_at_simulation_date,
            )
        )
        first_source_id = evaluation.evidence_event_ids[0]
        await self._event_store.append_many_in_session(
            self._session,
            [
                LegendaryDiscoveryEvaluatedEvent(
                    meta=EventMetadata(
                        event_id=evaluation.id,
                        stream_id=evaluation.sect_id,
                        actor_id=actor_id,
                        sect_id=evaluation.sect_id,
                        occurred_at=evaluated_at,
                        simulation_date=evaluated_at_simulation_date,
                        causation_id=first_source_id,
                    ),
                    payload=payload,
                )
            ],
        )

    @staticmethod
    def _aware_utc(value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)

    @staticmethod
    def _digest(evaluation: LegendaryEvaluation) -> str:
        payload = {
            "id": str(evaluation.id),
            "concept": evaluation.concept.value,
            "status": evaluation.status.value,
            "evidence_event_ids": [str(value) for value in evaluation.evidence_event_ids],
            "generation_ids": [str(value) for value in evaluation.generation_ids],
            "support_score": evaluation.support_score,
            "counter_score": evaluation.counter_score,
            "ruleset_version": evaluation.ruleset_version,
        }
        return sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
