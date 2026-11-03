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
    }

    first = resolve_expedition(**inputs)
    replay = resolve_expedition(**inputs)

    assert first == replay
    assert first.resolution_event_id == uuid.uuid5(submission_id, "expedition-resolved-v1")
    assert first.discovery_event_id is not None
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
    with pytest.raises(ValueError, match="outside the selected roster"):
        resolve_expedition(**{**args, "mastery": MasteryProfile("fire", (outsider_id,))})
