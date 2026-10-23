import uuid

from wuxia.domain.discoveries.contests import (
    ContestOutcome,
    DiscoveryContest,
    EvidencePolarity,
    InterpretationCandidate,
    InterpretationEvidence,
    InterpretationEvidenceKind,
    ResolutionEngine,
    ResolutionEvidence,
    ResolutionRejection,
)


def _citation(
    event_id, polarity=EvidencePolarity.SUPPORTS, kind=InterpretationEvidenceKind.PRIMARY_RECORD
):
    return InterpretationEvidence(event_id, kind, polarity)


def _candidate(contest_id, key, event_ids, *, synthesized_from=(), extra=()):
    evidence = tuple(_citation(event_id) for event_id in event_ids) + tuple(extra)
    return InterpretationCandidate.create(
        contest_id=contest_id,
        candidate_key=key,
        evidence=evidence,
        synthesized_from=synthesized_from,
    )


def _contest(candidates, contest_id=None):
    contest_id = contest_id or candidates[0].contest_id
    return DiscoveryContest(
        id=contest_id,
        discovery_id=uuid.uuid4(),
        sect_id=uuid.uuid4(),
        candidates=tuple(candidates),
    )


def test_scoring_is_deterministic_and_keeps_support_and_contradiction_citations():
    contest_id = uuid.uuid4()
    supporting = (uuid.uuid4(), uuid.uuid4())
    contradicting = uuid.uuid4()
    candidate = InterpretationCandidate.create(
        contest_id=contest_id,
        candidate_key="reading_a",
        evidence=(
            _citation(supporting[0]),
            _citation(supporting[1], kind=InterpretationEvidenceKind.VERIFIED_FRAGMENT),
            _citation(contradicting, EvidencePolarity.CONTRADICTS),
        ),
    )
    contest = _contest((candidate,))
    engine = ResolutionEngine()

    score = engine.score(contest)[0]
    replay = engine.score(contest)[0]

    assert score == replay
    assert score.support_score == 5
    assert score.contradiction_score == 3
    assert score.net_score == 2
    assert score.independently_supported is True
    assert score.supporting_event_ids == tuple(sorted(supporting, key=str))
    assert score.contradicting_event_ids == (contradicting,)


def test_multiple_claims_from_one_event_do_not_count_as_independent_support():
    contest_id = uuid.uuid4()
    only_source = uuid.uuid4()
    candidate = InterpretationCandidate.create(
        contest_id=contest_id,
        candidate_key="single_source_reading",
        evidence=(
            _citation(only_source, kind=InterpretationEvidenceKind.PRIMARY_RECORD),
            _citation(only_source, kind=InterpretationEvidenceKind.VERIFIED_FRAGMENT),
        ),
    )
    score = ResolutionEngine().score(_contest((candidate,), contest_id))[0]

    assert score.support_score == 3
    assert score.supporting_event_ids == (only_source,)
    assert score.independently_supported is False


def test_consensus_requires_one_independently_supported_candidate_and_citations():
    contest_id = uuid.uuid4()
    evidence_ids = (uuid.uuid4(), uuid.uuid4())
    candidate = _candidate(contest_id, "reading_a", evidence_ids)
    contest = _contest((candidate,), contest_id)
    engine = ResolutionEngine()
    directive = ResolutionEvidence(
        source_event_id=uuid.uuid4(),
        outcome=ContestOutcome.CONSENSUS,
        candidate_keys=("reading_a",),
        evidence_event_ids=evidence_ids,
    )

    resolution = engine.resolve(contest, directive)
    replay = engine.resolve(contest, directive)

    assert resolution == replay
    assert resolution.outcome is ContestOutcome.CONSENSUS
    assert resolution.candidate_keys == ("reading_a",)
    assert resolution.id == uuid.uuid5(
        directive.source_event_id,
        f"discovery-contest-resolution-v1:{contest.id}:consensus",
    )


def test_multiple_supported_interpretations_remain_a_permanent_dispute():
    contest_id = uuid.uuid4()
    left_sources = (uuid.uuid4(), uuid.uuid4())
    right_sources = (uuid.uuid4(), uuid.uuid4())
    candidates = (
        _candidate(contest_id, "reading_a", left_sources),
        _candidate(contest_id, "reading_b", right_sources),
    )
    contest = _contest(candidates, contest_id)
    evidence_ids = left_sources + right_sources
    directive = ResolutionEvidence(
        source_event_id=uuid.uuid4(),
        outcome=ContestOutcome.PERMANENT_DISPUTE,
        candidate_keys=("reading_b", "reading_a"),
        evidence_event_ids=evidence_ids,
    )

    result = ResolutionEngine().resolve(contest, directive)

    assert result.outcome is ContestOutcome.PERMANENT_DISPUTE
    assert result.candidate_keys == ("reading_a", "reading_b")


def test_resolution_without_canonical_evidence_is_rejected():
    contest_id = uuid.uuid4()
    sources_a = (uuid.uuid4(), uuid.uuid4())
    sources_b = (uuid.uuid4(), uuid.uuid4())
    candidates = (
        _candidate(contest_id, "reading_a", sources_a),
        _candidate(contest_id, "reading_b", sources_b),
    )
    contest = _contest(candidates, contest_id)
    assert ResolutionEngine().resolve(contest) is ResolutionRejection.RESOLUTION_EVIDENCE_REQUIRED


def test_synthesis_without_a_cited_synthesis_candidate_is_rejected():
    contest_id = uuid.uuid4()
    sources_a, sources_b = (uuid.uuid4(), uuid.uuid4()), (uuid.uuid4(), uuid.uuid4())
    contest = _contest(
        (
            _candidate(contest_id, "reading_a", sources_a),
            _candidate(contest_id, "reading_b", sources_b),
        ),
        contest_id,
    )
    directive = ResolutionEvidence(
        source_event_id=uuid.uuid4(),
        outcome=ContestOutcome.SYNTHESIS,
        candidate_keys=("reading_a", "reading_b"),
        component_candidate_keys=("reading_a", "reading_b"),
        evidence_event_ids=sources_a + sources_b,
    )

    assert (
        ResolutionEngine().resolve(contest, directive)
        is ResolutionRejection.SYNTHESIS_EVIDENCE_INCOMPLETE
    )


def test_schism_requires_two_supported_readings_and_a_canonical_resolution_source():
    contest_id = uuid.uuid4()
    sources_a = (uuid.uuid4(), uuid.uuid4())
    sources_b = (uuid.uuid4(), uuid.uuid4())
    contest = _contest(
        (
            _candidate(contest_id, "reading_a", sources_a),
            _candidate(contest_id, "reading_b", sources_b),
        ),
        contest_id,
    )
    directive = ResolutionEvidence(
        source_event_id=uuid.uuid4(),
        outcome=ContestOutcome.SCHISM,
        candidate_keys=("reading_a", "reading_b"),
        evidence_event_ids=sources_a + sources_b,
    )

    result = ResolutionEngine().resolve(contest, directive)

    assert result.outcome is ContestOutcome.SCHISM
    assert len(result.evidence_event_ids) == 4


def test_synthesis_must_cite_components_and_be_independently_supported():
    contest_id = uuid.uuid4()
    sources_a = (uuid.uuid4(), uuid.uuid4())
    sources_b = (uuid.uuid4(), uuid.uuid4())
    synthesis_source = uuid.uuid4()
    candidates = (
        _candidate(contest_id, "reading_a", sources_a),
        _candidate(contest_id, "reading_b", sources_b),
        _candidate(
            contest_id,
            "synthesized_reading",
            (sources_a[0], sources_b[0], synthesis_source),
            synthesized_from=("reading_a", "reading_b"),
        ),
    )
    contest = _contest(candidates, contest_id)
    directive = ResolutionEvidence(
        source_event_id=uuid.uuid4(),
        outcome=ContestOutcome.SYNTHESIS,
        candidate_keys=("synthesized_reading",),
        component_candidate_keys=("reading_b", "reading_a"),
        evidence_event_ids=(sources_a[0], sources_b[0], synthesis_source),
    )

    result = ResolutionEngine().resolve(contest, directive)

    assert result.outcome is ContestOutcome.SYNTHESIS
    assert result.candidate_keys == ("synthesized_reading",)
    assert result.component_candidate_keys == ("reading_a", "reading_b")
