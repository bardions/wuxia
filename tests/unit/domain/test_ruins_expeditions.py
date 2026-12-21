"""
Unit tests for Ancient Ruins lifecycle and deterministic expedition outcome evaluation (ALPHA-22).
"""

import uuid
from datetime import UTC, datetime

import pytest

from wuxia.domain.expeditions import (
    CombatantProfile,
    ExpeditionOutcome,
    ExpeditionSectProfile,
    ExpeditionStrategy,
    KnowledgeArtifact,
    MasteryProfile,
    MentorshipProfile,
    RuinDangerTier,
    RuinSpec,
    RuinStage,
    advance_ruin_stage,
    evaluate_expedition_outcome,
    resolve_expedition,
)
from wuxia.domain.sect.models import SectMasteryKind


def _sample_ruin(**overrides) -> RuinSpec:
    artifact = KnowledgeArtifact(
        id=uuid.uuid4(),
        name="Sunfire Scripture Fragment",
        mastery_affinity=SectMasteryKind.FIRE,
        prestige_value=50.0,
        lore_summary="Ancient scripture detailing primordial solar refinement.",
        lineage_fragment="Solar Flame School Lineage",
    )
    defaults = {
        "id": uuid.uuid4(),
        "name": "Crimson Valley Tomb",
        "stage": RuinStage.PREPARED,
        "danger_tier": RuinDangerTier.EARTH,
        "primary_affinity": SectMasteryKind.FIRE,
        "base_required_power": 350.0,
        "discovered_at": datetime.now(UTC),
        "artifacts": (artifact,),
        "investigation_progress": 80.0,
    }
    defaults.update(overrides)
    return RuinSpec(**defaults)


def test_ruin_stage_transitions():
    assert advance_ruin_stage(RuinStage.DISCOVERED) == RuinStage.INVESTIGATING
    assert advance_ruin_stage(RuinStage.INVESTIGATING) == RuinStage.PREPARED
    assert advance_ruin_stage(RuinStage.PREPARED) == RuinStage.EXPEDITION
    assert advance_ruin_stage(RuinStage.EXPEDITION) == RuinStage.RESOLVED
    assert advance_ruin_stage(RuinStage.RESOLVED) == RuinStage.EXHAUSTED


def test_evaluate_expedition_grouped_success_with_mentor():
    ruin = _sample_ruin(base_required_power=300.0)
    # Team power = 280 pts
    # Grouped multiplier = 1.20, Mentor multiplier = 1.15, Mastery matched = 1.15
    # Effective power = 280 * 1.20 * 1.15 * 1.15 = 444.36 (well above 300 required)
    outcome = evaluate_expedition_outcome(
        ruin=ruin,
        team_combat_power=280.0,
        strategy=ExpeditionStrategy.GROUPED,
        mentor_present=True,
        mastery_matched=True,
        preparation_bonus=0.10,
    )

    assert isinstance(outcome, ExpeditionOutcome)
    assert outcome.success is True
    assert outcome.effective_power > 300.0
    assert outcome.prestige_gain > 100.0
    assert "fire" in outcome.affinity_gains
    assert len(outcome.artifacts_acquired) >= 1
    assert outcome.bond_cohesion_delta == 15
    assert outcome.next_stage == RuinStage.RESOLVED
    assert "triumphed" in outcome.chronicle_summary.lower()


def test_evaluate_expedition_split_strategy_failure_and_injuries():
    ruin = _sample_ruin(base_required_power=600.0)
    # Low team power = 150 pts
    outcome = evaluate_expedition_outcome(
        ruin=ruin,
        team_combat_power=150.0,
        strategy=ExpeditionStrategy.SPLIT,
        mentor_present=False,
        mastery_matched=False,
    )

    assert outcome.success is False
    assert outcome.power_ratio < 0.6
    assert len(outcome.injuries) >= 1
    assert any("trauma" in inj.lower() or "backlash" in inj.lower() for inj in outcome.injuries)
    assert outcome.next_stage == RuinStage.PREPARED
    assert "repelled" in outcome.chronicle_summary.lower()


@pytest.mark.parametrize("strategy", [ExpeditionStrategy.GROUPED, ExpeditionStrategy.SPLIT])
@pytest.mark.parametrize("discovery_value", [0, 1, 50, 100])
def test_discovery_modifies_expedition_power_with_a_bounded_multiplier(strategy, discovery_value):
    ruin = _sample_ruin(base_required_power=500.0)
    baseline = evaluate_expedition_outcome(
        ruin=ruin,
        team_combat_power=400.0,
        strategy=strategy,
    )
    developed = evaluate_expedition_outcome(
        ruin=ruin,
        team_combat_power=400.0,
        strategy=strategy,
        discovery_value=discovery_value,
    )

    expected_multiplier = 1.0 + 0.05 * discovery_value / 100
    assert baseline.discovery_multiplier == 1.0
    assert developed.discovery_multiplier == expected_multiplier
    assert developed.effective_power == pytest.approx(
        baseline.effective_power * expected_multiplier
    )


def test_expedition_discovery_contributor_is_explicit_not_combat_attributed():
    ruin = _sample_ruin(base_required_power=100.0)
    sect_id = uuid.uuid4()
    leader_id, contributor_id, noncontributor_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    roster = (
        CombatantProfile(leader_id, "Lan", "foundation", 200.0, ()),
        CombatantProfile(contributor_id, "Mei", "foundation", 0.0, (), discovery_value=50),
        CombatantProfile(noncontributor_id, "Jun", "foundation", 100.0, (), discovery_value=100),
    )

    result = resolve_expedition(
        submission_id=uuid.uuid4(),
        sect=ExpeditionSectProfile(sect_id, "Azure Sect", "balanced"),
        roster=roster,
        leader_agent_id=leader_id,
        site=ruin,
        mastery=MasteryProfile("fire", ()),
        mentorship=MentorshipProfile(()),
        strategy=ExpeditionStrategy.GROUPED,
        recovery_agent_id=contributor_id,
    )

    assert result.discovery_event_id is not None
    assert result.recovery_investigation is not None
    assert result.recovery_investigation.agent_id == contributor_id
    assert result.recovery_investigation.status == "completed"
    assert result.recovery_investigation.evidence_artifact_ids == (ruin.artifacts[0].id,)
    assert result.recovery_contributor_agent_ids == (contributor_id,)
    assert result.recovery_agent_id == contributor_id
    assert result.discovery_input_value == 50
    assert result.outcome.discovery_multiplier == 1.025


def test_success_without_designated_investigator_has_no_discovery_award():
    ruin = _sample_ruin(base_required_power=100.0)
    leader_id = uuid.uuid4()
    result = resolve_expedition(
        submission_id=uuid.uuid4(),
        sect=ExpeditionSectProfile(uuid.uuid4(), "Azure Sect", "balanced"),
        roster=(CombatantProfile(leader_id, "Lan", "foundation", 200.0, ()),),
        leader_agent_id=leader_id,
        site=ruin,
        mastery=MasteryProfile("fire", ()),
        mentorship=MentorshipProfile(()),
        strategy=ExpeditionStrategy.GROUPED,
    )

    assert result.outcome.success
    assert result.outcome.artifacts_acquired == ruin.artifacts
    assert result.discovery_event_id is None
    assert result.recovery_investigation is None
    assert result.recovery_contributor_agent_ids == ()


def test_artifactless_success_does_not_complete_recovery_investigation():
    ruin = _sample_ruin(
        base_required_power=100.0,
        artifacts=(),
    )
    investigator_id = uuid.uuid4()
    result = resolve_expedition(
        submission_id=uuid.uuid4(),
        sect=ExpeditionSectProfile(uuid.uuid4(), "Azure Sect", "balanced"),
        roster=(CombatantProfile(investigator_id, "Mei", "foundation", 200.0, ()),),
        leader_agent_id=investigator_id,
        site=ruin,
        mastery=MasteryProfile("fire", ()),
        mentorship=MentorshipProfile(()),
        strategy=ExpeditionStrategy.GROUPED,
        recovery_agent_id=investigator_id,
    )

    assert result.outcome.success
    assert result.outcome.artifacts_acquired == ()
    assert result.recovery_investigation is None
    assert result.discovery_event_id is None


@pytest.mark.parametrize(
    ("strategy", "combat_power"),
    [
        (ExpeditionStrategy.GROUPED, 72.0),
        (ExpeditionStrategy.SPLIT, 90.3),
    ],
)
def test_discovery_can_cross_expedition_success_threshold(strategy, combat_power):
    ruin = _sample_ruin(base_required_power=100.0, investigation_progress=0.0)
    leader_id = uuid.uuid4()
    roster = (
        CombatantProfile(leader_id, "Lan", "foundation", combat_power, (), discovery_value=100),
    )
    inputs = {
        "submission_id": uuid.uuid4(),
        "sect": ExpeditionSectProfile(uuid.uuid4(), "Azure Sect", "balanced"),
        "roster": roster,
        "leader_agent_id": leader_id,
        "site": ruin,
        "mastery": MasteryProfile("fire", ()),
        "mentorship": MentorshipProfile(()),
        "strategy": strategy,
    }

    without_investigator = resolve_expedition(**inputs)
    with_investigator = resolve_expedition(**inputs, recovery_agent_id=leader_id)

    assert not without_investigator.outcome.success
    assert with_investigator.outcome.success
    assert with_investigator.discovery_event_id is not None
    assert with_investigator.outcome.artifacts_acquired == ruin.artifacts


@pytest.mark.parametrize("strategy", [ExpeditionStrategy.GROUPED, ExpeditionStrategy.SPLIT])
@pytest.mark.parametrize("discovery_value", [0, 1, 50, 100])
def test_selected_investigator_effect_is_roster_order_and_other_scores_invariant(
    strategy, discovery_value
):
    ruin = _sample_ruin(base_required_power=100.0, investigation_progress=0.0)
    sect = ExpeditionSectProfile(uuid.uuid4(), "Azure Sect", "balanced")
    investigator_id, other_id = uuid.uuid4(), uuid.uuid4()
    submission_id = uuid.uuid4()
    selected = CombatantProfile(
        investigator_id,
        "Mei",
        "foundation",
        200.0,
        (),
        discovery_value=discovery_value,
    )
    other_without_discovery = CombatantProfile(other_id, "Jun", "foundation", 200.0, ())
    other_with_discovery = CombatantProfile(
        other_id,
        "Jun",
        "foundation",
        200.0,
        (),
        discovery_value=100,
    )
    common = {
        "submission_id": submission_id,
        "sect": sect,
        "leader_agent_id": investigator_id,
        "site": ruin,
        "mastery": MasteryProfile("fire", ()),
        "mentorship": MentorshipProfile(()),
        "strategy": strategy,
        "recovery_agent_id": investigator_id,
    }

    baseline = resolve_expedition(
        **common,
        roster=(selected, other_without_discovery),
    )
    reordered = resolve_expedition(
        **common,
        roster=(other_with_discovery, selected),
    )

    expected_multiplier = 1.0 + 0.05 * discovery_value / 100
    assert baseline.outcome == reordered.outcome
    assert baseline.outcome.discovery_multiplier == expected_multiplier
    assert baseline.outcome.success
    assert baseline.discovery_input_value == discovery_value
    assert baseline.recovery_contributor_agent_ids == (investigator_id,)


def test_success_threshold_uses_unrounded_effective_power():
    outcome = evaluate_expedition_outcome(
        ruin=_sample_ruin(base_required_power=100.0, investigation_progress=0.0),
        team_combat_power=74.99916666666667,
        strategy=ExpeditionStrategy.GROUPED,
    )

    assert outcome.effective_power == 90.0
    assert outcome.power_ratio == pytest.approx(0.89999)
    assert outcome.success is False


def test_resolution_replay_has_stable_ids_and_explainable_inputs():
    ruin = _sample_ruin(base_required_power=300.0)
    sect_id = uuid.uuid4()
    leader_id = uuid.uuid4()
    submission_id = uuid.uuid4()
    roster = (
        CombatantProfile(
            agent_id=leader_id,
            name="Lan",
            cultivation_stage="foundation",
            combat_power=500.0,
            power_sources=({"source": "cultivation_stage", "value": "foundation"},),
        ),
    )
    inputs = {
        "submission_id": submission_id,
        "sect": ExpeditionSectProfile(sect_id, "Azure Sect", "balanced"),
        "roster": roster,
        "leader_agent_id": leader_id,
        "site": ruin,
        "mastery": MasteryProfile("fire", ()),
        "mentorship": MentorshipProfile(()),
        "strategy": ExpeditionStrategy.GROUPED,
        "recovery_agent_id": leader_id,
    }

    first = resolve_expedition(**inputs)
    replay = resolve_expedition(**inputs)

    assert first == replay
    assert first.resolution_event_id == uuid.uuid5(submission_id, "expedition-resolved-v1")
    assert first.discovery_event_id is not None
    assert first.discovery_input_value == 0
    assert first.outcome.success is True
    assert first.outcome.artifacts_acquired == ruin.artifacts


def test_resolution_emits_no_discovery_on_failure_and_rejects_foreign_profiles():
    ruin = _sample_ruin(base_required_power=10000.0)
    leader_id, outsider_id = uuid.uuid4(), uuid.uuid4()
    args = {
        "submission_id": uuid.uuid4(),
        "sect": ExpeditionSectProfile(uuid.uuid4(), "Azure Sect", "balanced"),
        "roster": (CombatantProfile(leader_id, "Lan", "foundation", 20.0, ()),),
        "leader_agent_id": leader_id,
        "site": ruin,
        "mastery": MasteryProfile("fire", ()),
        "mentorship": MentorshipProfile(()),
        "strategy": ExpeditionStrategy.SPLIT,
    }

    result = resolve_expedition(**args)
    assert result.outcome.success is False
    assert result.discovery_event_id is None
    assigned_but_unresolved = resolve_expedition(**args, recovery_agent_id=leader_id)
    assert assigned_but_unresolved.discovery_event_id is None
    assert assigned_but_unresolved.recovery_investigation is None
    assert assigned_but_unresolved.recovery_contributor_agent_ids == ()
    with pytest.raises(ValueError, match="must belong to the selected roster"):
        resolve_expedition(**{**args, "recovery_agent_id": outsider_id})
    with pytest.raises(ValueError, match="outside the selected roster"):
        resolve_expedition(**{**args, "mastery": MasteryProfile("fire", (outsider_id,))})


def test_expedition_discovery_rejects_out_of_range_attribute():
    with pytest.raises(ValueError, match="Discovery must be between 0 and 100"):
        evaluate_expedition_outcome(
            ruin=_sample_ruin(),
            team_combat_power=500.0,
            discovery_value=101,
        )
