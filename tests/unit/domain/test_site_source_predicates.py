import uuid
from dataclasses import replace
from datetime import UTC, datetime

import pytest

from wuxia.domain.sites.source_predicates import (
    ArchiveDestroyed,
    DestructionLevel,
    DisasterType,
    ImpactState,
    KnowledgeLossProfile,
    ScarType,
    SiteArtifactProfile,
    SiteDangerTier,
    SiteKind,
    SiteRejection,
    SiteResolutionProfile,
    VisibilityScope,
    WorldDisasterOccurred,
    derive_scar_candidates,
    evaluate_archive_fire,
    project_disaster_facts,
)

_DISASTER = WorldDisasterOccurred(
    id=uuid.UUID(int=1),
    disaster_type=DisasterType.ARCHIVE_FIRE,
    region_id=uuid.UUID(int=2),
    site_id=uuid.UUID(int=4),
    impact_state=ImpactState.COMMITTED,
    root_event_id=uuid.UUID(int=5),
)
_IMPACT = ArchiveDestroyed(
    archive_id=uuid.UUID(int=3),
    root_disaster_id=_DISASTER.id,
    destruction_level=DestructionLevel.PARTIAL,
    records_lost=7,
    knowledge_loss_profile=KnowledgeLossProfile(
        discoveries_lost=(uuid.UUID(int=10),),
        fragments_survived=(uuid.UUID(int=11), uuid.UUID(int=12)),
        certainty=0.72,
    ),
)
_RESOLUTION_PROFILE = SiteResolutionProfile(
    site_name="Ashen Archive",
    danger_tier=SiteDangerTier.EARTH,
    primary_affinity="scholar",
    base_required_power=350.0,
    discovered_at=datetime(2026, 10, 14, tzinfo=UTC),
    artifacts=(
        SiteArtifactProfile(
            id=uuid.UUID(int=15),
            name="Ashen Leaf",
            mastery_affinity="scholar",
            prestige_value=12.0,
            lore_summary="A fragment preserved in the archive record.",
        ),
    ),
    investigation_progress=25.0,
)


def test_qualifying_archive_fire_yields_private_candidate():
    result = evaluate_archive_fire(_DISASTER, _IMPACT)
    assert result.site_kind is SiteKind.ARCHIVE_RUIN
    assert result.visibility_scope is VisibilityScope.PRIVATE
    assert result.stable_key == (_DISASTER.id, "archive_ruin", _IMPACT.archive_id)
    assert result.resolution_profile is None


def test_explicit_resolution_profile_is_carried_without_inference():
    impact = replace(_IMPACT, resolution_profile=_RESOLUTION_PROFILE)
    candidate = evaluate_archive_fire(_DISASTER, impact)
    assert candidate.resolution_profile == _RESOLUTION_PROFILE
    assert candidate.resolution_profile.to_payload()["danger_tier"] == "earth"


def test_replay_yields_identical_stable_key():
    assert (
        evaluate_archive_fire(_DISASTER, _IMPACT).stable_key
        == evaluate_archive_fire(replace(_DISASTER), replace(_IMPACT)).stable_key
    )


def test_near_misses_are_rejected():
    cases = {
        SiteRejection.IMPACT_NOT_COMMITTED: (
            replace(_DISASTER, impact_state=ImpactState.PENDING),
            _IMPACT,
        ),
        SiteRejection.MISSING_REGION: (replace(_DISASTER, region_id=None), _IMPACT),
        SiteRejection.NO_DESTRUCTION: (
            _DISASTER,
            replace(_IMPACT, destruction_level=DestructionLevel.NONE),
        ),
        SiteRejection.DISASTER_MISMATCH: (
            _DISASTER,
            replace(_IMPACT, root_disaster_id=uuid.UUID(int=99)),
        ),
    }
    for expected, (disaster, impact) in cases.items():
        assert evaluate_archive_fire(disaster, impact) is expected


def test_reverted_impact_is_rejected_and_forms_no_scar():
    reverted = replace(_DISASTER, impact_state=ImpactState.REVERTED)
    assert evaluate_archive_fire(reverted, _IMPACT) is SiteRejection.IMPACT_NOT_COMMITTED
    assert derive_scar_candidates(reverted, _IMPACT) == ()


def test_public_visibility_requires_explicit_exposure():
    regional = replace(_DISASTER, visibility_scope=VisibilityScope.REGIONAL)
    assert evaluate_archive_fire(regional, _IMPACT) is SiteRejection.PUBLIC_EXPOSURE_UNCONFIRMED
    exposed = replace(regional, public_exposure=True)
    assert evaluate_archive_fire(exposed, _IMPACT).visibility_scope is VisibilityScope.REGIONAL


def test_scar_requires_actual_loss_and_tracks_recoverability():
    (scar,) = derive_scar_candidates(_DISASTER, _IMPACT)
    assert scar.scar_type is ScarType.LOST_ARCHIVE
    assert scar.root_event_id == _DISASTER.root_event_id
    assert scar.recovery_possible is True

    no_loss = replace(_IMPACT, records_lost=0, knowledge_loss_profile=KnowledgeLossProfile())
    assert derive_scar_candidates(_DISASTER, no_loss) == ()

    unrecoverable = replace(
        _IMPACT, knowledge_loss_profile=KnowledgeLossProfile(discoveries_lost=(uuid.UUID(int=10),))
    )
    assert derive_scar_candidates(_DISASTER, unrecoverable)[0].recovery_possible is False


def test_facts_projection_preserves_source_ids_without_invention():
    facts = project_disaster_facts(_DISASTER, _IMPACT)
    assert facts.disaster_id == _DISASTER.id
    assert facts.affected_site == _DISASTER.site_id
    assert facts.affected_discoveries == (uuid.UUID(int=10),)
    assert facts.fragment_candidates == (uuid.UUID(int=11), uuid.UUID(int=12))
    assert facts.affected_characters == ()
    assert len(facts.scar_candidates) == 1


def test_resolution_profile_rejects_missing_or_invalid_values():
    with pytest.raises(ValueError, match="finite and positive"):
        replace(_RESOLUTION_PROFILE, base_required_power=0.0)
    with pytest.raises(ValueError, match="between 0 and 100"):
        replace(_RESOLUTION_PROFILE, investigation_progress=101.0)
    with pytest.raises(ValueError, match="canonical mastery id"):
        replace(_RESOLUTION_PROFILE, primary_affinity="not-a-mastery")
