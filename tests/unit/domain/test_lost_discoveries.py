import uuid

import pytest

from wuxia.domain.discoveries.lifecycle import (
    DiscoveryFragment,
    DiscoveryLifecycle,
    DiscoveryLifecycleRejection,
    DiscoveryLifecycleState,
    RecoveryEvidence,
    RecoveryEvidenceKind,
    fragment_digest,
)


def _fragment(discovery_id: uuid.UUID, source_event_id: uuid.UUID) -> DiscoveryFragment:
    digest = fragment_digest({"inscription_id": "tablet-17", "verified": True})
    return DiscoveryFragment(
        id=uuid.uuid5(source_event_id, "fragment:tablet-17"),
        discovery_id=discovery_id,
        source_event_id=source_event_id,
        fragment_key="tablet-17",
        fragment_kind="inscription",
        content_digest=digest,
    )


def _transition(discovery_id, source_event_id, from_state, to_state, **kwargs):
    return DiscoveryLifecycle.transition(
        discovery_id=discovery_id,
        from_state=from_state,
        to_state=to_state,
        source_event_id=source_event_id,
        **kwargs,
    )


def test_lost_discovery_full_lifecycle_replays_with_stable_ids():
    original_source = uuid.uuid4()
    discovery_id = DiscoveryLifecycle.discovery_id(
        source_event_id=original_source,
        discovery_key="solar-scripture",
    )
    assert discovery_id == DiscoveryLifecycle.discovery_id(
        source_event_id=original_source,
        discovery_key="solar-scripture",
    )

    states = [
        DiscoveryLifecycleState.UNKNOWN,
        DiscoveryLifecycleState.HYPOTHESIS,
        DiscoveryLifecycleState.DISCOVERY,
        DiscoveryLifecycleState.TRADITION,
        DiscoveryLifecycleState.LEGACY,
        DiscoveryLifecycleState.LOST,
    ]
    transitions = []
    for from_state, to_state in zip(states, states[1:], strict=False):
        transitions.append(_transition(discovery_id, uuid.uuid4(), from_state, to_state))

    fragment_source = uuid.uuid4()
    fragment = _fragment(discovery_id, fragment_source)
    fragmented = _transition(
        discovery_id,
        fragment_source,
        DiscoveryLifecycleState.LOST,
        DiscoveryLifecycleState.FRAGMENTED,
        fragments=(fragment,),
    )
    evidence_source = uuid.uuid4()
    evidence = RecoveryEvidence(
        id=uuid.uuid5(evidence_source, "recovery-evidence:tablet-17"),
        discovery_id=discovery_id,
        source_event_id=evidence_source,
        evidence_kind=RecoveryEvidenceKind.INDEPENDENT_RECORD,
        fragment_id=fragment.id,
    )
    recovery_source = uuid.uuid4()
    rediscovered = _transition(
        discovery_id,
        recovery_source,
        DiscoveryLifecycleState.FRAGMENTED,
        DiscoveryLifecycleState.REDISCOVERED,
        fragments=(fragment,),
        recovery_evidence=(evidence,),
    )
    replay = _transition(
        discovery_id,
        recovery_source,
        DiscoveryLifecycleState.FRAGMENTED,
        DiscoveryLifecycleState.REDISCOVERED,
        fragments=(fragment,),
        recovery_evidence=(evidence,),
    )

    assert all(hasattr(item, "id") for item in transitions)
    assert fragmented.fragment_ids == (fragment.id,)
    assert rediscovered.id == replay.id
    assert rediscovered.recovery_evidence_ids == (evidence.id,)


def test_discoveries_can_be_forgotten_without_erasing_their_identity():
    discovery_id = uuid.uuid4()
    transition = _transition(
        discovery_id,
        uuid.uuid4(),
        DiscoveryLifecycleState.TRADITION,
        DiscoveryLifecycleState.LOST,
    )
    assert transition.from_state is DiscoveryLifecycleState.TRADITION
    assert transition.to_state is DiscoveryLifecycleState.LOST
    assert transition.discovery_id == discovery_id


def test_rediscovery_requires_persisted_fragment_and_separate_recovery_evidence():
    discovery_id = uuid.uuid4()
    recovery_source = uuid.uuid4()
    rejected = _transition(
        discovery_id,
        recovery_source,
        DiscoveryLifecycleState.FRAGMENTED,
        DiscoveryLifecycleState.REDISCOVERED,
    )
    assert rejected is DiscoveryLifecycleRejection.RECOVERY_EVIDENCE_REQUIRED

    fragment = _fragment(discovery_id, uuid.uuid4())
    wrong_fragment = _fragment(discovery_id, uuid.uuid4())
    evidence = RecoveryEvidence(
        id=uuid.uuid4(),
        discovery_id=discovery_id,
        source_event_id=uuid.uuid4(),
        evidence_kind=RecoveryEvidenceKind.VERIFIED_FRAGMENT,
        fragment_id=wrong_fragment.id,
    )
    rejected = _transition(
        discovery_id,
        recovery_source,
        DiscoveryLifecycleState.FRAGMENTED,
        DiscoveryLifecycleState.REDISCOVERED,
        fragments=(fragment,),
        recovery_evidence=(evidence,),
    )
    assert rejected is DiscoveryLifecycleRejection.RECOVERY_EVIDENCE_INVALID


def test_cannot_skip_fragmented_state_or_use_recovery_event_as_its_own_evidence():
    discovery_id = uuid.uuid4()
    source_event_id = uuid.uuid4()
    fragment = _fragment(discovery_id, uuid.uuid4())
    evidence = RecoveryEvidence(
        id=uuid.uuid4(),
        discovery_id=discovery_id,
        source_event_id=source_event_id,
        evidence_kind=RecoveryEvidenceKind.INDEPENDENT_RECORD,
        fragment_id=fragment.id,
    )
    assert (
        _transition(
            discovery_id,
            source_event_id,
            DiscoveryLifecycleState.LOST,
            DiscoveryLifecycleState.REDISCOVERED,
            fragments=(fragment,),
            recovery_evidence=(evidence,),
        )
        is DiscoveryLifecycleRejection.INVALID_TRANSITION
    )
    assert (
        _transition(
            discovery_id,
            source_event_id,
            DiscoveryLifecycleState.FRAGMENTED,
            DiscoveryLifecycleState.REDISCOVERED,
            fragments=(fragment,),
            recovery_evidence=(evidence,),
        )
        is DiscoveryLifecycleRejection.RECOVERY_EVIDENCE_INVALID
    )


def test_fragment_digest_ignores_mapping_order_and_rejects_empty_content():
    assert fragment_digest({"a": 1, "b": 2}) == fragment_digest({"b": 2, "a": 1})
    with pytest.raises(ValueError, match="non-empty"):
        fragment_digest({})
