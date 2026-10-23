"""Deterministic, evidence-cited discovery contests and resolution outcomes."""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from enum import StrEnum

CONTEST_RULESET_VERSION = 1
MIN_INDEPENDENT_SUPPORT_EVENTS = 2
_CANDIDATE_KEY = re.compile(r"^[a-z][a-z0-9_.-]{0,79}$")


class EvidencePolarity(StrEnum):
    SUPPORTS = "supports"
    CONTRADICTS = "contradicts"


class InterpretationEvidenceKind(StrEnum):
    PRIMARY_RECORD = "primary_record"
    VERIFIED_FRAGMENT = "verified_fragment"
    INDEPENDENT_RECORD = "independent_record"
    WITNESS_TESTIMONY = "witness_testimony"


class ContestOutcome(StrEnum):
    CONSENSUS = "consensus"
    PERMANENT_DISPUTE = "permanent_dispute"
    SCHISM = "schism"
    SYNTHESIS = "synthesis"


class ResolutionRejection(StrEnum):
    CANDIDATE_EVIDENCE_REQUIRED = "candidate_evidence_required"
    INVALID_CANDIDATE_KEY = "invalid_candidate_key"
    DUPLICATE_CITATION = "duplicate_citation"
    RESOLUTION_EVIDENCE_REQUIRED = "resolution_evidence_required"
    UNSUPPORTED_CANDIDATE_SET = "unsupported_candidate_set"
    SYNTHESIS_COMPONENTS_REQUIRED = "synthesis_components_required"
    SYNTHESIS_EVIDENCE_INCOMPLETE = "synthesis_evidence_incomplete"


_EVIDENCE_WEIGHTS = {
    InterpretationEvidenceKind.PRIMARY_RECORD: 3,
    InterpretationEvidenceKind.VERIFIED_FRAGMENT: 2,
    InterpretationEvidenceKind.INDEPENDENT_RECORD: 2,
    InterpretationEvidenceKind.WITNESS_TESTIMONY: 1,
}


@dataclass(frozen=True)
class InterpretationEvidence:
    source_event_id: uuid.UUID
    evidence_kind: InterpretationEvidenceKind
    polarity: EvidencePolarity

    @property
    def weight(self) -> int:
        return _EVIDENCE_WEIGHTS[self.evidence_kind]

    @property
    def id(self) -> uuid.UUID:
        return uuid.uuid5(
            self.source_event_id,
            f"interpretation-evidence-v1:{self.evidence_kind.value}:{self.polarity.value}",
        )

    def citation_id(self, candidate_id: uuid.UUID) -> uuid.UUID:
        return uuid.uuid5(
            candidate_id,
            f"interpretation-citation-v1:{self.source_event_id}:{self.evidence_kind.value}:{self.polarity.value}",
        )


@dataclass(frozen=True)
class InterpretationCandidate:
    id: uuid.UUID
    contest_id: uuid.UUID
    candidate_key: str
    evidence: tuple[InterpretationEvidence, ...]
    synthesized_from: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not _CANDIDATE_KEY.fullmatch(self.candidate_key):
            raise ValueError("candidate_key must be a stable lowercase identifier")
        if not self.evidence:
            raise ValueError("every interpretation candidate must cite evidence")
        citation_ids = [item.id for item in self.evidence]
        if len(citation_ids) != len(set(citation_ids)):
            raise ValueError("candidate evidence citations must be unique")
        if len(self.synthesized_from) != len(set(self.synthesized_from)):
            raise ValueError("synthesis component keys must be unique")

    @classmethod
    def create(
        cls,
        *,
        contest_id: uuid.UUID,
        candidate_key: str,
        evidence: tuple[InterpretationEvidence, ...],
        synthesized_from: tuple[str, ...] = (),
    ) -> InterpretationCandidate:
        normalized_key = candidate_key.strip().lower()
        candidate_id = uuid.uuid5(contest_id, f"interpretation-candidate-v1:{normalized_key}")
        return cls(
            id=candidate_id,
            contest_id=contest_id,
            candidate_key=normalized_key,
            evidence=evidence,
            synthesized_from=tuple(sorted(synthesized_from)),
        )


@dataclass(frozen=True)
class DiscoveryContest:
    id: uuid.UUID
    discovery_id: uuid.UUID
    sect_id: uuid.UUID
    candidates: tuple[InterpretationCandidate, ...]

    def __post_init__(self) -> None:
        if not self.candidates:
            return
        keys = [candidate.candidate_key for candidate in self.candidates]
        if len(keys) != len(set(keys)):
            raise ValueError("candidate keys must be unique within a contest")
        if any(candidate.contest_id != self.id for candidate in self.candidates):
            raise ValueError("all candidates must belong to this contest")


@dataclass(frozen=True)
class CandidateScore:
    candidate_id: uuid.UUID
    candidate_key: str
    support_score: int
    contradiction_score: int
    net_score: int
    supporting_event_ids: tuple[uuid.UUID, ...]
    contradicting_event_ids: tuple[uuid.UUID, ...]
    independently_supported: bool


@dataclass(frozen=True)
class ResolutionEvidence:
    source_event_id: uuid.UUID
    outcome: ContestOutcome
    candidate_keys: tuple[str, ...]
    evidence_event_ids: tuple[uuid.UUID, ...]
    component_candidate_keys: tuple[str, ...] = ()


@dataclass(frozen=True)
class ContestResolution:
    id: uuid.UUID
    contest_id: uuid.UUID
    outcome: ContestOutcome
    candidate_keys: tuple[str, ...]
    component_candidate_keys: tuple[str, ...]
    evidence_event_ids: tuple[uuid.UUID, ...]
    scores: tuple[CandidateScore, ...]
    ruleset_version: int = CONTEST_RULESET_VERSION


class ResolutionEngine:
    """Scores source citations deterministically; resolution requires canonical evidence."""

    def score(self, contest: DiscoveryContest) -> tuple[CandidateScore, ...]:
        results: list[CandidateScore] = []
        for candidate in sorted(contest.candidates, key=lambda item: item.candidate_key):
            support: dict[uuid.UUID, int] = {}
            contradict: dict[uuid.UUID, int] = {}
            for citation in candidate.evidence:
                target = support if citation.polarity is EvidencePolarity.SUPPORTS else contradict
                target[citation.source_event_id] = max(
                    target.get(citation.source_event_id, 0), citation.weight
                )
            support_score = sum(support.values())
            contradiction_score = sum(contradict.values())
            net_score = support_score - contradiction_score
            independently_supported = (
                len(support) >= MIN_INDEPENDENT_SUPPORT_EVENTS and net_score > 0
            )
            results.append(
                CandidateScore(
                    candidate_id=candidate.id,
                    candidate_key=candidate.candidate_key,
                    support_score=support_score,
                    contradiction_score=contradiction_score,
                    net_score=net_score,
                    supporting_event_ids=tuple(sorted(support, key=str)),
                    contradicting_event_ids=tuple(sorted(contradict, key=str)),
                    independently_supported=independently_supported,
                )
            )
        return tuple(results)

    def resolve(
        self,
        contest: DiscoveryContest,
        evidence: ResolutionEvidence | None = None,
    ) -> ContestResolution | ResolutionRejection:
        if evidence is None or not evidence.evidence_event_ids:
            return ResolutionRejection.RESOLUTION_EVIDENCE_REQUIRED
        scores = self.score(contest)
        by_key = {score.candidate_key: score for score in scores}
        supported_keys = {score.candidate_key for score in scores if score.independently_supported}
        requested = set(evidence.candidate_keys)
        components = set(evidence.component_candidate_keys)

        if evidence.outcome is ContestOutcome.CONSENSUS:
            valid = len(supported_keys) == 1 and requested == supported_keys and not components
        elif evidence.outcome is ContestOutcome.PERMANENT_DISPUTE:
            valid = len(supported_keys) >= 2 and requested == supported_keys and not components
        elif evidence.outcome is ContestOutcome.SCHISM:
            valid = len(supported_keys) >= 2 and len(requested) >= 2 and requested <= supported_keys
            valid = valid and not components
        else:
            valid = self._valid_synthesis(
                contest,
                by_key,
                supported_keys,
                requested,
                components,
            )

        if valid:
            evidence_sources = set(evidence.evidence_event_ids)
            citations_by_key = {
                score.candidate_key: set(score.supporting_event_ids) for score in scores
            }
            required_keys = requested | components
            valid = all(
                evidence_sources.intersection(citations_by_key.get(key, set()))
                for key in required_keys
            )

        if not valid:
            if evidence.outcome is ContestOutcome.SYNTHESIS:
                return ResolutionRejection.SYNTHESIS_EVIDENCE_INCOMPLETE
            return ResolutionRejection.UNSUPPORTED_CANDIDATE_SET

        candidate_keys = tuple(sorted(requested))
        component_keys = tuple(sorted(components))
        return ContestResolution(
            id=uuid.uuid5(
                evidence.source_event_id,
                f"discovery-contest-resolution-v1:{contest.id}:{evidence.outcome.value}",
            ),
            contest_id=contest.id,
            outcome=evidence.outcome,
            candidate_keys=candidate_keys,
            component_candidate_keys=component_keys,
            evidence_event_ids=tuple(sorted(set(evidence.evidence_event_ids), key=str)),
            scores=scores,
        )

    @staticmethod
    def _valid_synthesis(
        contest: DiscoveryContest,
        scores: dict[str, CandidateScore],
        supported_keys: set[str],
        requested: set[str],
        components: set[str],
    ) -> bool:
        if len(requested) != 1 or len(components) < 2 or not components <= supported_keys:
            return False
        synthesis_key = next(iter(requested))
        candidate_by_key = {candidate.candidate_key: candidate for candidate in contest.candidates}
        synthesis = candidate_by_key.get(synthesis_key)
        if synthesis is None or set(synthesis.synthesized_from) != components:
            return False
        synthesis_score = scores.get(synthesis_key)
        if synthesis_score is None or not synthesis_score.independently_supported:
            return False
        cited_sources = {
            citation.source_event_id
            for citation in synthesis.evidence
            if citation.polarity is EvidencePolarity.SUPPORTS
        }
        for component_key in components:
            component_score = scores[component_key]
            if not cited_sources.intersection(component_score.supporting_event_ids):
                return False
        return True
