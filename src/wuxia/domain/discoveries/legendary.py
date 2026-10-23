"""History-derived legendary interpretations with bounded evidence and counterplay."""

from __future__ import annotations

import hashlib
import json
import uuid
from collections import defaultdict
from dataclasses import dataclass
from enum import StrEnum

LEGENDARY_RULESET_VERSION = 1
MIN_GENERATIONS = 3
MIN_TRADITION_GENERATIONS = 2
MIN_DISCOVERY_GENERATIONS = 2
MIN_SCAR_SOURCES = 1
MIN_COUNTER_EVIDENCE_SOURCES = 1
MAX_EVIDENCE_ITEMS = 48
MAX_EVIDENCE_WEIGHT = 2
MAX_WEIGHT_PER_GENERATION_KIND = 4


class LegendaryConcept(StrEnum):
    CREATION = "creation"
    PARADOX = "paradox"
    FATE = "fate"
    INFINITY = "infinity"
    ORIGIN = "origin"
    OBLIVION = "oblivion"
    REBIRTH = "rebirth"


class LegendaryEvidenceKind(StrEnum):
    TRADITION = "tradition"
    DISCOVERY = "discovery"
    HISTORICAL_SCAR = "historical_scar"
    COUNTER_EVIDENCE = "counter_evidence"


class LegendaryPolarity(StrEnum):
    SUPPORTS = "supports"
    CONTRADICTS = "contradicts"


class LegendaryStatus(StrEnum):
    INSUFFICIENT = "insufficient"
    EMERGENT = "emergent"
    CONTESTED = "contested"


_CONCEPT_TRADEOFFS: dict[LegendaryConcept, tuple[str, str]] = {
    LegendaryConcept.CREATION: (
        "restore_lost_knowledge_with_verified_sources",
        "restoration_exposes_unresolved_source_conflicts",
    ),
    LegendaryConcept.PARADOX: (
        "preserve_multiple_supported_readings",
        "contradictions_prevent_consensus_without_new_evidence",
    ),
    LegendaryConcept.FATE: (
        "anticipate_repeated_historical_pressures",
        "novel_events_can_invalidate_historical_expectations",
    ),
    LegendaryConcept.INFINITY: (
        "extend_search_across_independent_generations",
        "larger_evidence_horizons_raise_verification_cost",
    ),
    LegendaryConcept.ORIGIN: (
        "trace_practices_to_verified_source_lineage",
        "loss_of_origin_records_weakens_current_claims",
    ),
    LegendaryConcept.OBLIVION: (
        "protect_restricted_historical_records",
        "restricted_records_are_harder_to_recover_and_verify",
    ),
    LegendaryConcept.REBIRTH: (
        "reconstruct_lost_traditions_from_verified_fragments",
        "reconstructed_traditions_remain_vulnerable_to_counterevidence",
    ),
}


@dataclass(frozen=True)
class LegendaryEvidence:
    id: uuid.UUID
    source_event_id: uuid.UUID
    generation_id: uuid.UUID
    evidence_kind: LegendaryEvidenceKind
    polarity: LegendaryPolarity
    weight: int = 1

    def __post_init__(self) -> None:
        if (
            not isinstance(self.weight, int)
            or isinstance(self.weight, bool)
            or not 1 <= self.weight <= MAX_EVIDENCE_WEIGHT
        ):
            raise ValueError("legendary evidence weight must be between 1 and 2")
        if self.evidence_kind is LegendaryEvidenceKind.COUNTER_EVIDENCE and (
            self.polarity is not LegendaryPolarity.CONTRADICTS
        ):
            raise ValueError("counter-evidence must contradict the interpretation")
        if (
            self.evidence_kind is not LegendaryEvidenceKind.COUNTER_EVIDENCE
            and self.polarity is not LegendaryPolarity.SUPPORTS
        ):
            raise ValueError(
                "tradition, discovery and scar evidence must support the interpretation"
            )

    @classmethod
    def create(
        cls,
        *,
        source_event_id: uuid.UUID,
        generation_id: uuid.UUID,
        evidence_kind: LegendaryEvidenceKind,
        polarity: LegendaryPolarity,
        weight: int = 1,
    ) -> LegendaryEvidence:
        evidence_id = uuid.uuid5(
            source_event_id,
            f"legendary-evidence-v1:{generation_id}:{evidence_kind.value}:{polarity.value}",
        )
        return cls(evidence_id, source_event_id, generation_id, evidence_kind, polarity, weight)


@dataclass(frozen=True)
class LegendaryCandidate:
    id: uuid.UUID
    sect_id: uuid.UUID
    concept: LegendaryConcept
    evidence: tuple[LegendaryEvidence, ...]

    def __post_init__(self) -> None:
        generation_by_source: dict[uuid.UUID, uuid.UUID] = {}
        polarity_by_source: dict[uuid.UUID, LegendaryPolarity] = {}
        for item in self.evidence:
            prior_generation = generation_by_source.setdefault(
                item.source_event_id,
                item.generation_id,
            )
            if prior_generation != item.generation_id:
                raise ValueError("one canonical source event cannot claim multiple generations")
            prior_polarity = polarity_by_source.setdefault(item.source_event_id, item.polarity)
            if prior_polarity is not item.polarity:
                raise ValueError(
                    "one canonical source event cannot both support and contradict a candidate"
                )

    @classmethod
    def create(
        cls,
        *,
        sect_id: uuid.UUID,
        concept: LegendaryConcept,
        evidence: tuple[LegendaryEvidence, ...],
    ) -> LegendaryCandidate:
        candidate_id = uuid.uuid5(sect_id, f"legendary-candidate-v1:{concept.value}")
        ordered = tuple(
            sorted(evidence, key=lambda item: (str(item.source_event_id), str(item.id)))
        )
        return cls(candidate_id, sect_id, concept, ordered)


@dataclass(frozen=True)
class LegendaryTradeoff:
    advantage_key: str
    vulnerability_key: str


@dataclass(frozen=True)
class LegendaryEvaluation:
    id: uuid.UUID
    sect_id: uuid.UUID
    candidate_id: uuid.UUID
    concept: LegendaryConcept
    status: LegendaryStatus
    support_score: int
    counter_score: int
    net_score: int
    generation_ids: tuple[uuid.UUID, ...]
    tradition_generation_ids: tuple[uuid.UUID, ...]
    discovery_generation_ids: tuple[uuid.UUID, ...]
    scar_source_event_ids: tuple[uuid.UUID, ...]
    counter_source_event_ids: tuple[uuid.UUID, ...]
    evidence_event_ids: tuple[uuid.UUID, ...]
    evidence: tuple[LegendaryEvidence, ...]
    tradeoff: LegendaryTradeoff | None
    ruleset_version: int = LEGENDARY_RULESET_VERSION


@dataclass(frozen=True)
class LegendaryDiscovery:
    """Current interpretation record; it has no authority beyond its cited history."""

    id: uuid.UUID
    sect_id: uuid.UUID
    concept: LegendaryConcept
    status: LegendaryStatus
    evaluation_id: uuid.UUID
    tradeoff: LegendaryTradeoff | None

    @classmethod
    def from_evaluation(cls, evaluation: LegendaryEvaluation) -> LegendaryDiscovery:
        discovery_id = uuid.uuid5(
            evaluation.sect_id,
            f"legendary-discovery-v1:{evaluation.concept.value}",
        )
        return cls(
            id=discovery_id,
            sect_id=evaluation.sect_id,
            concept=evaluation.concept,
            status=evaluation.status,
            evaluation_id=evaluation.id,
            tradeoff=evaluation.tradeoff,
        )


class LegendaryDiscoveryResolver:
    """Evaluate all concepts without a tree, rarity roll, or automatic winner."""

    def evaluate_candidate(self, candidate: LegendaryCandidate) -> LegendaryEvaluation:
        if len(candidate.evidence) > MAX_EVIDENCE_ITEMS:
            raise ValueError("legendary evidence exceeds the per-candidate bound")
        if len({item.id for item in candidate.evidence}) != len(candidate.evidence):
            raise ValueError("legendary evidence IDs must be unique")

        per_generation_kind: dict[tuple[uuid.UUID, LegendaryEvidenceKind], int] = defaultdict(int)
        for item in candidate.evidence:
            bucket = (item.generation_id, item.evidence_kind)
            per_generation_kind[bucket] = min(
                MAX_WEIGHT_PER_GENERATION_KIND,
                per_generation_kind[bucket] + min(MAX_EVIDENCE_WEIGHT, item.weight),
            )

        kinds_by_generation: dict[uuid.UUID, set[LegendaryEvidenceKind]] = defaultdict(set)
        for evidence in candidate.evidence:
            kinds_by_generation[evidence.generation_id].add(evidence.evidence_kind)
        generations = tuple(sorted(kinds_by_generation, key=str))
        tradition_generations = tuple(
            sorted(
                {
                    item.generation_id
                    for item in candidate.evidence
                    if item.evidence_kind is LegendaryEvidenceKind.TRADITION
                },
                key=str,
            )
        )
        discovery_generations = tuple(
            sorted(
                {
                    item.generation_id
                    for item in candidate.evidence
                    if item.evidence_kind is LegendaryEvidenceKind.DISCOVERY
                },
                key=str,
            )
        )
        scar_sources = tuple(
            sorted(
                {
                    item.source_event_id
                    for item in candidate.evidence
                    if item.evidence_kind is LegendaryEvidenceKind.HISTORICAL_SCAR
                },
                key=str,
            )
        )
        counter_sources = tuple(
            sorted(
                {
                    item.source_event_id
                    for item in candidate.evidence
                    if item.evidence_kind is LegendaryEvidenceKind.COUNTER_EVIDENCE
                },
                key=str,
            )
        )
        support_score = sum(
            weight
            for (generation_id, kind), weight in per_generation_kind.items()
            if kind is not LegendaryEvidenceKind.COUNTER_EVIDENCE
        )
        counter_score = sum(
            weight
            for (generation_id, kind), weight in per_generation_kind.items()
            if kind is LegendaryEvidenceKind.COUNTER_EVIDENCE
        )
        eligible = (
            len(generations) >= MIN_GENERATIONS
            and len(tradition_generations) >= MIN_TRADITION_GENERATIONS
            and len(discovery_generations) >= MIN_DISCOVERY_GENERATIONS
            and len(scar_sources) >= MIN_SCAR_SOURCES
            and len(counter_sources) >= MIN_COUNTER_EVIDENCE_SOURCES
            and support_score > counter_score
        )
        tradeoff = None
        if eligible:
            advantage, vulnerability = _CONCEPT_TRADEOFFS[candidate.concept]
            tradeoff = LegendaryTradeoff(advantage, vulnerability)
        evidence_event_ids = tuple(
            sorted({item.source_event_id for item in candidate.evidence}, key=str)
        )
        evidence_digest = hashlib.sha256(
            json.dumps(
                [
                    (
                        str(item.id),
                        str(item.generation_id),
                        item.evidence_kind.value,
                        item.polarity.value,
                        item.weight,
                    )
                    for item in candidate.evidence
                ],
                separators=(",", ":"),
            ).encode()
        ).hexdigest()
        evaluation_id = uuid.uuid5(
            candidate.sect_id,
            f"legendary-evaluation-v1:{candidate.concept.value}:{evidence_digest}",
        )
        return LegendaryEvaluation(
            id=evaluation_id,
            sect_id=candidate.sect_id,
            candidate_id=candidate.id,
            concept=candidate.concept,
            status=LegendaryStatus.EMERGENT if eligible else LegendaryStatus.INSUFFICIENT,
            support_score=support_score,
            counter_score=counter_score,
            net_score=support_score - counter_score,
            generation_ids=generations,
            tradition_generation_ids=tradition_generations,
            discovery_generation_ids=discovery_generations,
            scar_source_event_ids=scar_sources,
            counter_source_event_ids=counter_sources,
            evidence_event_ids=evidence_event_ids,
            evidence=tuple(candidate.evidence),
            tradeoff=tradeoff,
        )

    def evaluate_history(
        self,
        candidates: tuple[LegendaryCandidate, ...],
    ) -> tuple[LegendaryEvaluation, ...]:
        evaluations = tuple(self.evaluate_candidate(candidate) for candidate in candidates)
        eligible_count = sum(item.status is LegendaryStatus.EMERGENT for item in evaluations)
        if eligible_count <= 1:
            return evaluations
        return tuple(
            LegendaryEvaluation(
                id=item.id,
                sect_id=item.sect_id,
                candidate_id=item.candidate_id,
                concept=item.concept,
                status=LegendaryStatus.CONTESTED
                if item.status is LegendaryStatus.EMERGENT
                else item.status,
                support_score=item.support_score,
                counter_score=item.counter_score,
                net_score=item.net_score,
                generation_ids=item.generation_ids,
                tradition_generation_ids=item.tradition_generation_ids,
                discovery_generation_ids=item.discovery_generation_ids,
                scar_source_event_ids=item.scar_source_event_ids,
                counter_source_event_ids=item.counter_source_event_ids,
                evidence_event_ids=item.evidence_event_ids,
                evidence=item.evidence,
                tradeoff=item.tradeoff,
                ruleset_version=item.ruleset_version,
            )
            for item in evaluations
        )
