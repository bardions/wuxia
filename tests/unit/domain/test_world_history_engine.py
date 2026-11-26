import uuid

import pytest

from wuxia.domain.history.engine import (
    FutureGenerationImpact,
    HistoricalImpactEngine,
    HistoryEvidence,
    HistoryEvidenceKind,
    HistoryPolarity,
    HistoryReducer,
    LegacyProjector,
)


def _evidence(
    kind: HistoryEvidenceKind, *, generation_id=None, source_event_id=None, entity_id=None
):
    return HistoryEvidence(
        source_event_id=source_event_id or uuid.uuid4(),
        entity_id=entity_id or uuid.uuid4(),
        generation_id=generation_id or uuid.uuid4(),
        evidence_kind=kind,
        polarity=(
            HistoryPolarity.CONTRADICTS
            if kind is HistoryEvidenceKind.COUNTER_EVIDENCE
            else HistoryPolarity.SUPPORTS
        ),
    )


def test_reducer_and_legacy_projection_are_replay_stable_and_source_cited():
    sect_id, target_generation = uuid.uuid4(), uuid.uuid4()
    ancestors = (uuid.uuid4(), uuid.uuid4())
    evidence = (
        _evidence(HistoryEvidenceKind.SITE, generation_id=ancestors[0]),
        _evidence(HistoryEvidenceKind.SCAR, generation_id=ancestors[0]),
        _evidence(HistoryEvidenceKind.FRAGMENT, generation_id=ancestors[1]),
        _evidence(HistoryEvidenceKind.LEGEND, generation_id=ancestors[1]),
        _evidence(HistoryEvidenceKind.REDISCOVERY, generation_id=ancestors[1]),
        _evidence(HistoryEvidenceKind.TRADITION, generation_id=ancestors[0]),
        _evidence(HistoryEvidenceKind.COUNTER_EVIDENCE, generation_id=ancestors[1]),
    )
    reducer = HistoryReducer()

    first = reducer.reduce(
        sect_id=sect_id,
        generation_id=target_generation,
        source_generation_ids=ancestors,
        evidence=evidence,
    )
    replay = reducer.reduce(
        sect_id=sect_id,
        generation_id=target_generation,
        source_generation_ids=tuple(reversed(ancestors)),
        evidence=tuple(reversed(evidence)) + evidence,
    )
    legacy = LegacyProjector().project(first)

    assert first == replay
    assert first.evidence_digest == legacy.history_digest
    assert first.sites == legacy.sites
    assert len(legacy.evidence_event_ids) == len(evidence)
    assert legacy.source_generation_ids == tuple(sorted(ancestors, key=str))
    assert legacy.generation_id == target_generation


def test_reducer_excludes_target_and_unlisted_generations():
    sect_id = uuid.uuid4()
    target_generation = uuid.uuid4()
    source_generation = uuid.uuid4()
    unrelated_generation = uuid.uuid4()
    source_evidence = _evidence(
        HistoryEvidenceKind.TRADITION,
        generation_id=source_generation,
    )
    target_evidence = _evidence(
        HistoryEvidenceKind.SITE,
        generation_id=target_generation,
    )
    unrelated_evidence = _evidence(
        HistoryEvidenceKind.LEGEND,
        generation_id=unrelated_generation,
    )

    reduced = HistoryReducer().reduce(
        sect_id=sect_id,
        generation_id=target_generation,
        source_generation_ids=(source_generation,),
        evidence=(source_evidence, target_evidence, unrelated_evidence),
    )

    assert reduced.source_generation_ids == (source_generation,)
    assert reduced.evidence == (source_evidence,)
    assert reduced.traditions == (source_evidence.entity_id,)
    assert reduced.sites == ()
    assert reduced.legends == ()


def test_historical_impact_is_context_only_and_deduplicates_future_options():
    sect_id, target_generation = uuid.uuid4(), uuid.uuid4()
    generation = uuid.uuid4()
    evidence = tuple(
        _evidence(kind, generation_id=generation)
        for kind in (
            HistoryEvidenceKind.SITE,
            HistoryEvidenceKind.SCAR,
            HistoryEvidenceKind.FRAGMENT,
            HistoryEvidenceKind.LEGEND,
            HistoryEvidenceKind.REDISCOVERY,
            HistoryEvidenceKind.TRADITION,
            HistoryEvidenceKind.COUNTER_EVIDENCE,
        )
    )
    legacy = LegacyProjector().project(
        HistoryReducer().reduce(
            sect_id=sect_id,
            generation_id=target_generation,
            source_generation_ids=(generation,),
            evidence=evidence,
        )
    )

    result = HistoricalImpactEngine().project_for_generation(
        legacy=legacy,
        generation_id=uuid.uuid4(),
    )

    assert isinstance(result, FutureGenerationImpact)
    assert "visit_a_site_with_recorded_history" in result.available_options
    assert "reopen_a_verified_rediscovery_question" in result.available_options
    assert "historical_loss_limits_access_to_some_sources" in result.vulnerabilities
    assert "inherited_claims_remain_contestable" in result.vulnerabilities
    assert result.source_event_ids == tuple(
        sorted({item.source_event_id for item in evidence}, key=str)
    )
    assert not hasattr(result, "power_bonus")


def test_reducer_bounds_evidence_and_rejects_invalid_polarity():
    with pytest.raises(ValueError, match="must contradict"):
        HistoryEvidence(
            source_event_id=uuid.uuid4(),
            entity_id=uuid.uuid4(),
            generation_id=uuid.uuid4(),
            evidence_kind=HistoryEvidenceKind.COUNTER_EVIDENCE,
            polarity=HistoryPolarity.SUPPORTS,
        )

    generation_id = uuid.uuid4()
    source_id = uuid.uuid4()
    duplicated = _evidence(
        HistoryEvidenceKind.SITE,
        generation_id=generation_id,
        source_event_id=source_id,
        entity_id=uuid.uuid4(),
    )
    reduction = HistoryReducer().reduce(
        sect_id=uuid.uuid4(),
        generation_id=generation_id,
        evidence=(duplicated, duplicated),
    )
    assert len(reduction.evidence) == 1


def test_same_canonical_event_does_not_count_as_independent_counterevidence():
    sect_id, generation = uuid.uuid4(), uuid.uuid4()
    source_id = uuid.uuid4()
    evidence = (
        HistoryEvidence(
            source_id,
            uuid.uuid4(),
            generation,
            HistoryEvidenceKind.TRADITION,
            HistoryPolarity.SUPPORTS,
        ),
        HistoryEvidence(
            source_id,
            uuid.uuid4(),
            generation,
            HistoryEvidenceKind.COUNTER_EVIDENCE,
            HistoryPolarity.CONTRADICTS,
        ),
    )

    reduced = HistoryReducer().reduce(
        sect_id=sect_id,
        generation_id=uuid.uuid4(),
        source_generation_ids=(generation,),
        evidence=evidence,
    )
    legacy = LegacyProjector().project(reduced)
    future = HistoricalImpactEngine().project_for_generation(
        legacy=legacy,
        generation_id=uuid.uuid4(),
    )

    assert legacy.has_independent_counter_evidence is False
    assert "inherited_claims_remain_contestable" not in future.vulnerabilities
    assert "investigate_counterevidence_before_adopting_a_legacy" not in future.available_options
