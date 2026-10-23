"""Deterministic world-history reduction and future-generation context projection."""

from __future__ import annotations

import hashlib
import json
import uuid
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum

HISTORY_RULESET_VERSION = 1
MAX_HISTORY_EVIDENCE = 2048
MAX_PER_KIND_PER_GENERATION = 24
MAX_IMPACT_SIGNALS = 16


def tradition_history_entity_id(sect_id: uuid.UUID, tradition_key: str) -> uuid.UUID:
    normalized_key = tradition_key.strip().lower()
    if not normalized_key:
        raise ValueError("tradition key must be non-empty")
    return uuid.uuid5(
        uuid.NAMESPACE_URL,
        f"wuxia:world-history-tradition-v1:{sect_id}:{normalized_key}",
    )


class HistoryEvidenceKind(StrEnum):
    SITE = "site"
    SCAR = "scar"
    FRAGMENT = "fragment"
    LEGEND = "legend"
    REDISCOVERY = "rediscovery"
    TRADITION = "tradition"
    COUNTER_EVIDENCE = "counter_evidence"


class HistoryPolarity(StrEnum):
    SUPPORTS = "supports"
    CONTRADICTS = "contradicts"


@dataclass(frozen=True)
class HistoryEvidence:
    source_event_id: uuid.UUID
    entity_id: uuid.UUID
    generation_id: uuid.UUID
    evidence_kind: HistoryEvidenceKind
    polarity: HistoryPolarity
    weight: int = 1

    def __post_init__(self) -> None:
        if not 1 <= self.weight <= 3:
            raise ValueError("history evidence weight must be between one and three")
        if self.evidence_kind is HistoryEvidenceKind.COUNTER_EVIDENCE:
            if self.polarity is not HistoryPolarity.CONTRADICTS:
                raise ValueError("counter-evidence must contradict")
        elif self.polarity is not HistoryPolarity.SUPPORTS:
            raise ValueError("historical assets must support their cited fact")

    @property
    def evidence_id(self) -> uuid.UUID:
        return uuid.uuid5(
            self.source_event_id,
            f"world-history-evidence-v1:{self.entity_id}:{self.generation_id}:{self.evidence_kind.value}:{self.polarity.value}",
        )


@dataclass(frozen=True)
class ReducedHistory:
    sect_id: uuid.UUID
    generation_id: uuid.UUID
    source_generation_ids: tuple[uuid.UUID, ...]
    evidence: tuple[HistoryEvidence, ...]
    evidence_digest: str
    sites: tuple[uuid.UUID, ...]
    scars: tuple[uuid.UUID, ...]
    fragments: tuple[uuid.UUID, ...]
    legends: tuple[uuid.UUID, ...]
    rediscoveries: tuple[uuid.UUID, ...]
    traditions: tuple[uuid.UUID, ...]
    counter_evidence: tuple[uuid.UUID, ...]
    has_independent_counter_evidence: bool
    ruleset_version: int = HISTORY_RULESET_VERSION


@dataclass(frozen=True)
class LegacyProjection:
    sect_id: uuid.UUID
    generation_id: uuid.UUID
    source_generation_ids: tuple[uuid.UUID, ...]
    history_digest: str
    sites: tuple[uuid.UUID, ...]
    scars: tuple[uuid.UUID, ...]
    fragments: tuple[uuid.UUID, ...]
    legends: tuple[uuid.UUID, ...]
    rediscoveries: tuple[uuid.UUID, ...]
    traditions: tuple[uuid.UUID, ...]
    counter_evidence: tuple[uuid.UUID, ...]
    has_independent_counter_evidence: bool
    evidence_event_ids: tuple[uuid.UUID, ...]
    ruleset_version: int = HISTORY_RULESET_VERSION


@dataclass(frozen=True)
class FutureGenerationImpact:
    generation_id: uuid.UUID
    available_options: tuple[str, ...]
    vulnerabilities: tuple[str, ...]
    source_event_ids: tuple[uuid.UUID, ...]
    history_digest: str
    ruleset_version: int = HISTORY_RULESET_VERSION


class HistoryReducer:
    """Bound, deduplicate, and order only explicitly attributed source evidence."""

    def reduce(
        self,
        *,
        sect_id: uuid.UUID,
        generation_id: uuid.UUID,
        source_generation_ids: tuple[uuid.UUID, ...] | None = None,
        evidence: Iterable[HistoryEvidence],
    ) -> ReducedHistory:
        lineage_generations = tuple(sorted(set(source_generation_ids or (generation_id,)), key=str))
        allowed = set(lineage_generations)
        rows = [item for item in evidence if item.generation_id in allowed]
        if len(rows) > MAX_HISTORY_EVIDENCE:
            rows = sorted(
                rows, key=lambda item: (str(item.source_event_id), str(item.evidence_id))
            )[:MAX_HISTORY_EVIDENCE]
        unique = {item.evidence_id: item for item in rows}
        ordered = tuple(
            sorted(
                unique.values(), key=lambda item: (str(item.source_event_id), str(item.evidence_id))
            )
        )
        per_generation_kind: dict[HistoryEvidenceKind, list[HistoryEvidence]] = defaultdict(list)
        for item in ordered:
            per_generation_kind[item.evidence_kind].append(item)
        bounded = tuple(
            sorted(
                (
                    item
                    for kind in sorted(per_generation_kind, key=lambda value: value.value)
                    for item in per_generation_kind[kind][:MAX_PER_KIND_PER_GENERATION]
                ),
                key=lambda item: (str(item.source_event_id), str(item.evidence_id)),
            )
        )
        payload = [
            (
                str(item.evidence_id),
                str(item.source_event_id),
                str(item.entity_id),
                str(item.generation_id),
                item.evidence_kind.value,
                item.polarity.value,
                item.weight,
            )
            for item in bounded
        ]
        digest = hashlib.sha256(
            json.dumps(payload, separators=(",", ":"), ensure_ascii=True).encode()
        ).hexdigest()

        def sources(kind: HistoryEvidenceKind) -> tuple[uuid.UUID, ...]:
            return tuple(
                sorted({item.entity_id for item in bounded if item.evidence_kind is kind}, key=str)
            )

        affirmative_event_ids = {
            item.source_event_id
            for item in bounded
            if item.evidence_kind is not HistoryEvidenceKind.COUNTER_EVIDENCE
        }
        counter_event_ids = {
            item.source_event_id
            for item in bounded
            if item.evidence_kind is HistoryEvidenceKind.COUNTER_EVIDENCE
        }

        return ReducedHistory(
            sect_id=sect_id,
            generation_id=generation_id,
            source_generation_ids=lineage_generations,
            evidence=bounded,
            evidence_digest=digest,
            sites=sources(HistoryEvidenceKind.SITE),
            scars=sources(HistoryEvidenceKind.SCAR),
            fragments=sources(HistoryEvidenceKind.FRAGMENT),
            legends=sources(HistoryEvidenceKind.LEGEND),
            rediscoveries=sources(HistoryEvidenceKind.REDISCOVERY),
            traditions=sources(HistoryEvidenceKind.TRADITION),
            counter_evidence=sources(HistoryEvidenceKind.COUNTER_EVIDENCE),
            has_independent_counter_evidence=bool(counter_event_ids - affirmative_event_ids),
        )


class LegacyProjector:
    """Build a stable, rebuildable legacy projection from reduced evidence."""

    def project(self, history: ReducedHistory) -> LegacyProjection:
        return LegacyProjection(
            sect_id=history.sect_id,
            generation_id=history.generation_id,
            source_generation_ids=history.source_generation_ids,
            history_digest=history.evidence_digest,
            sites=history.sites,
            scars=history.scars,
            fragments=history.fragments,
            legends=history.legends,
            rediscoveries=history.rediscoveries,
            traditions=history.traditions,
            counter_evidence=history.counter_evidence,
            has_independent_counter_evidence=history.has_independent_counter_evidence,
            evidence_event_ids=tuple(
                sorted({item.source_event_id for item in history.evidence}, key=str)
            ),
            ruleset_version=history.ruleset_version,
        )


class HistoricalImpactEngine:
    """Derive future choices/risks from legacy; never mutates gameplay state."""

    def project_for_generation(
        self,
        *,
        legacy: LegacyProjection,
        generation_id: uuid.UUID,
    ) -> FutureGenerationImpact:
        options: set[str] = set()
        risks: set[str] = set()
        if legacy.sites:
            options.add("visit_a_site_with_recorded_history")
        if legacy.fragments:
            options.add("compare_a_fragment_against_independent_records")
        if legacy.rediscoveries:
            options.add("reopen_a_verified_rediscovery_question")
        if legacy.traditions:
            options.add("continue_or_reinterpret_an_inherited_tradition")
        if legacy.legends:
            options.add("consider_a_contested_legend_with_cited_sources")
        if legacy.has_independent_counter_evidence:
            options.add("investigate_counterevidence_before_adopting_a_legacy")
        if legacy.scars:
            risks.add("historical_loss_limits_access_to_some_sources")
            risks.add("recovered_records_may_preserve_unresolved_contradictions")
        if legacy.has_independent_counter_evidence:
            risks.add("inherited_claims_remain_contestable")
        source_ids = tuple(sorted(set(legacy.evidence_event_ids), key=str))[:MAX_IMPACT_SIGNALS]
        return FutureGenerationImpact(
            generation_id=generation_id,
            available_options=tuple(sorted(options)),
            vulnerabilities=tuple(sorted(risks)),
            source_event_ids=source_ids,
            history_digest=legacy.history_digest,
            ruleset_version=legacy.ruleset_version,
        )
