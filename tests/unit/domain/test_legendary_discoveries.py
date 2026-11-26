import uuid

import pytest

from wuxia.domain.discoveries.legendary import (
    LegendaryCandidate,
    LegendaryConcept,
    LegendaryDiscoveryResolver,
    LegendaryEvidence,
    LegendaryEvidenceKind,
    LegendaryPolarity,
    LegendaryStatus,
)


def _eligible_candidate(sect_id: uuid.UUID, concept: LegendaryConcept) -> LegendaryCandidate:
    evidence: list[LegendaryEvidence] = []
    generations = [uuid.uuid4(), uuid.uuid4(), uuid.uuid4()]
    for generation in generations:
        evidence.append(
            LegendaryEvidence.create(
                source_event_id=uuid.uuid4(),
                generation_id=generation,
                evidence_kind=LegendaryEvidenceKind.TRADITION,
                polarity=LegendaryPolarity.SUPPORTS,
            )
        )
    for generation in generations[:2]:
        evidence.append(
            LegendaryEvidence.create(
                source_event_id=uuid.uuid4(),
                generation_id=generation,
                evidence_kind=LegendaryEvidenceKind.DISCOVERY,
                polarity=LegendaryPolarity.SUPPORTS,
            )
        )
    evidence.append(
        LegendaryEvidence.create(
            source_event_id=uuid.uuid4(),
            generation_id=generations[1],
            evidence_kind=LegendaryEvidenceKind.HISTORICAL_SCAR,
            polarity=LegendaryPolarity.SUPPORTS,
        )
    )
    evidence.append(
        LegendaryEvidence.create(
            source_event_id=uuid.uuid4(),
            generation_id=generations[2],
            evidence_kind=LegendaryEvidenceKind.COUNTER_EVIDENCE,
            polarity=LegendaryPolarity.CONTRADICTS,
        )
    )
    return LegendaryCandidate.create(
        sect_id=sect_id,
        concept=concept,
        evidence=tuple(evidence),
    )


def test_legendary_emergence_is_replay_stable_and_yields_balanced_tradeoff():
    sect_id = uuid.uuid4()
    candidate = _eligible_candidate(sect_id, LegendaryConcept.REBIRTH)
    resolver = LegendaryDiscoveryResolver()

    first = resolver.evaluate_candidate(candidate)
    replay = resolver.evaluate_candidate(candidate)

    assert first == replay
    assert first.status is LegendaryStatus.EMERGENT
    assert len(first.generation_ids) == 3
    assert len(first.tradition_generation_ids) == 3
    assert len(first.discovery_generation_ids) == 2
    assert len(first.scar_source_event_ids) == 1
    assert len(first.counter_source_event_ids) == 1
    assert first.tradeoff is not None
    assert first.tradeoff.advantage_key == "reconstruct_lost_traditions_from_verified_fragments"
    assert (
        first.tradeoff.vulnerability_key
        == "reconstructed_traditions_remain_vulnerable_to_counterevidence"
    )


def test_history_with_two_eligible_concepts_remains_contested_not_winner_selected():
    sect_id = uuid.uuid4()
    candidates = (
        _eligible_candidate(sect_id, LegendaryConcept.CREATION),
        _eligible_candidate(sect_id, LegendaryConcept.PARADOX),
    )

    evaluations = LegendaryDiscoveryResolver().evaluate_history(candidates)

    assert len(evaluations) == 2
    assert {item.status for item in evaluations} == {LegendaryStatus.CONTESTED}
    assert len({item.concept for item in evaluations}) == 2
    assert all(item.tradeoff is not None for item in evaluations)


@pytest.mark.parametrize(
    "removed_kind",
    [
        LegendaryEvidenceKind.TRADITION,
        LegendaryEvidenceKind.DISCOVERY,
        LegendaryEvidenceKind.HISTORICAL_SCAR,
        LegendaryEvidenceKind.COUNTER_EVIDENCE,
    ],
)
def test_legendary_candidate_is_not_eligible_without_each_required_history_dimension(removed_kind):
    sect_id = uuid.uuid4()
    candidate = _eligible_candidate(sect_id, LegendaryConcept.ORIGIN)
    if removed_kind is LegendaryEvidenceKind.TRADITION:
        evidence = tuple(
            item for item in candidate.evidence if item.evidence_kind is not removed_kind
        )[:1]
    else:
        evidence = tuple(
            item for item in candidate.evidence if item.evidence_kind is not removed_kind
        )
    incomplete = LegendaryCandidate.create(
        sect_id=sect_id,
        concept=LegendaryConcept.ORIGIN,
        evidence=evidence,
    )

    result = LegendaryDiscoveryResolver().evaluate_candidate(incomplete)

    assert result.status is LegendaryStatus.INSUFFICIENT
    assert result.tradeoff is None


def test_repeated_sources_are_capped_and_do_not_fake_generation_depth():
    sect_id = uuid.uuid4()
    generation_id = uuid.uuid4()
    source_id = uuid.uuid4()
    evidence = tuple(
        LegendaryEvidence.create(
            source_event_id=source_id,
            generation_id=generation_id,
            evidence_kind=kind,
            polarity=LegendaryPolarity.SUPPORTS,
        )
        for kind in (
            LegendaryEvidenceKind.TRADITION,
            LegendaryEvidenceKind.DISCOVERY,
            LegendaryEvidenceKind.HISTORICAL_SCAR,
        )
    )
    candidate = LegendaryCandidate.create(
        sect_id=sect_id,
        concept=LegendaryConcept.INFINITY,
        evidence=evidence,
    )

    result = LegendaryDiscoveryResolver().evaluate_candidate(candidate)

    assert result.status is LegendaryStatus.INSUFFICIENT
    assert len(result.generation_ids) == 1
    assert len(result.evidence_event_ids) == 1


def test_independent_counterevidence_tie_keeps_history_insufficient():
    candidate = _eligible_candidate(uuid.uuid4(), LegendaryConcept.FATE)
    generations = tuple(dict.fromkeys(item.generation_id for item in candidate.evidence))
    extra_counterevidence = tuple(
        LegendaryEvidence.create(
            source_event_id=uuid.uuid4(),
            generation_id=generations[index % len(generations)],
            evidence_kind=LegendaryEvidenceKind.COUNTER_EVIDENCE,
            polarity=LegendaryPolarity.CONTRADICTS,
        )
        for index in range(5)
    )
    balanced = LegendaryCandidate.create(
        sect_id=candidate.sect_id,
        concept=candidate.concept,
        evidence=candidate.evidence + extra_counterevidence,
    )

    result = LegendaryDiscoveryResolver().evaluate_candidate(balanced)

    assert result.support_score == result.counter_score
    assert result.status is LegendaryStatus.INSUFFICIENT
    assert result.tradeoff is None


def test_counterevidence_must_have_contradictory_polarity():
    with pytest.raises(ValueError, match="must contradict"):
        LegendaryEvidence.create(
            source_event_id=uuid.uuid4(),
            generation_id=uuid.uuid4(),
            evidence_kind=LegendaryEvidenceKind.COUNTER_EVIDENCE,
            polarity=LegendaryPolarity.SUPPORTS,
        )


def test_same_source_cannot_claim_multiple_generations():
    source_id = uuid.uuid4()
    with pytest.raises(ValueError, match="multiple generations"):
        LegendaryCandidate.create(
            sect_id=uuid.uuid4(),
            concept=LegendaryConcept.FATE,
            evidence=(
                LegendaryEvidence.create(
                    source_event_id=source_id,
                    generation_id=uuid.uuid4(),
                    evidence_kind=LegendaryEvidenceKind.TRADITION,
                    polarity=LegendaryPolarity.SUPPORTS,
                ),
                LegendaryEvidence.create(
                    source_event_id=source_id,
                    generation_id=uuid.uuid4(),
                    evidence_kind=LegendaryEvidenceKind.DISCOVERY,
                    polarity=LegendaryPolarity.SUPPORTS,
                ),
            ),
        )


def test_every_legendary_concept_has_both_advantage_and_vulnerability():
    for concept in LegendaryConcept:
        result = LegendaryDiscoveryResolver().evaluate_candidate(
            _eligible_candidate(uuid.uuid4(), concept)
        )
        assert result.tradeoff is not None
        assert result.tradeoff.advantage_key
        assert result.tradeoff.vulnerability_key
        assert result.tradeoff.advantage_key != result.tradeoff.vulnerability_key
