from __future__ import annotations

import uuid
from datetime import UTC, datetime, timezone

from wuxia.application.sect_evolution_service import SectEvolutionScoringService
from wuxia.domain.agents.memory_hooks import MemoryCategory, MemoryHook
from wuxia.domain.agents.models import MemoryType
from wuxia.domain.events.models import EventType
from wuxia.domain.events.story_chain_rules import StoryChainStep, StoryChainStepKind
from wuxia.domain.sect.evidence import EvidenceKind
from wuxia.domain.sect.models import (
    SECT_DNA_DIMENSIONS,
    MasteryEvolutionTier,
    Sect,
    SectEvolutionStage,
    SectIdentityKind,
    SectMasteryKind,
    SectTier,
)


def _sect() -> Sect:
    now = datetime(2026, 9, 4, 12, 0, tzinfo=timezone.utc)
    return Sect(
        id=uuid.uuid4(),
        player_id=uuid.uuid4(),
        name="Emerald Inquiry Sect",
        tier=SectTier.MORTAL,
        qi_current=100.0,
        qi_lifetime_total=100.0,
        qi_last_updated=now,
        created_at=now,
    )


def _memory_hook(*, memory_type: MemoryType, category: MemoryCategory, importance: float, emotional_weight: float) -> MemoryHook:
    now = datetime(2026, 9, 4, 12, 0, tzinfo=timezone.utc)
    return MemoryHook(
        agent_id=uuid.uuid4(),
        summary=f"{category.value} memory",
        source_event_id=uuid.uuid4(),
        importance=importance,
        emotional_weight=emotional_weight,
        timestamp=now,
        memory_type=memory_type,
        category=category,
    )


def _story_chain_step(step_kind: StoryChainStepKind, severity: float) -> StoryChainStep:
    now = datetime(2026, 9, 4, 12, 0, tzinfo=timezone.utc)
    return StoryChainStep(
        chain_id=uuid.uuid4(),
        root_event_id=uuid.uuid4(),
        sect_id=uuid.uuid4(),
        initiator_agent_id=uuid.uuid4(),
        target_agent_id=uuid.uuid4(),
        step_kind=step_kind,
        event_type=EventType.CONFLICT,
        summary="Story chain reinforcement",
        severity=severity,
        scheduled_for=now,
        payload={},
    )


def test_sect_evolution_service_scores_story_memory_and_goal_signals() -> None:
    sect = _sect()
    service = SectEvolutionScoringService()

    memory_hooks = [
        _memory_hook(
            memory_type=MemoryType.PROMOTION,
            category=MemoryCategory.PROMOTION,
            importance=0.95,
            emotional_weight=0.8,
        ),
        _memory_hook(
            memory_type=MemoryType.PROMOTION,
            category=MemoryCategory.PROMOTION,
            importance=0.95,
            emotional_weight=0.8,
        ),
        _memory_hook(
            memory_type=MemoryType.FRIENDSHIP,
            category=MemoryCategory.FRIENDSHIP,
            importance=0.95,
            emotional_weight=0.8,
        ),
    ]
    story_chain_steps = [
        _story_chain_step(StoryChainStepKind.CHALLENGE, severity=1.0),
    ]
    goal_rows = [
        {"goal_type": "lead_sect", "priority": 0.95, "progress": 0.6, "completed": False},
        {"goal_type": "build_alliance", "priority": 0.95, "progress": 0.6, "completed": False},
        {"goal_type": "learn_skill", "priority": 0.95, "progress": 0.75, "completed": False},
    ]

    deltas = service.score_signals(
        memory_hooks=memory_hooks,
        story_chain_steps=story_chain_steps,
        goal_rows=goal_rows,
    )
    assert deltas[SectMasteryKind.SCHOLAR] > 40.0
    assert deltas[SectMasteryKind.DIPLOMACY] > 40.0
    assert deltas[SectMasteryKind.SWORD] > 0.0

    result = service.apply_signals(
        sect,
        memory_hooks=memory_hooks,
        story_chain_steps=story_chain_steps,
        goal_rows=goal_rows,
        now=datetime(2026, 9, 4, 12, 0, tzinfo=timezone.utc),
    )

    assert result.updated_states[SectMasteryKind.SCHOLAR].score > 40.0
    assert result.updated_states[SectMasteryKind.DIPLOMACY].score > 40.0
    assert result.updated_states[SectMasteryKind.SCHOLAR].evolution_tier in {
        MasteryEvolutionTier.LINEAGE,
        MasteryEvolutionTier.SCHOOL,
        MasteryEvolutionTier.TRADITION,
        MasteryEvolutionTier.SECT_IDENTITY,
    }
    assert sect.identity_summary.composite_identity == "Imperial Advisors"
    assert sect.identity_summary.identity_kind == SectIdentityKind.COMPOSITE
    assert sect.identity_summary.identity_name is None
    assert sect.identity_summary.stage == SectEvolutionStage.STRONG
    assert sect.identity_summary.dominant_masteries[:2] == (
        SectMasteryKind.SCHOLAR,
        SectMasteryKind.DIPLOMACY,
    )
    assert sect.identity_summary.support_masteries == (
        SectMasteryKind.SCHOLAR,
        SectMasteryKind.DIPLOMACY,
    )
    assert sect.identity_summary.mastery_focus_tier in {
        MasteryEvolutionTier.LINEAGE,
        MasteryEvolutionTier.SCHOOL,
        MasteryEvolutionTier.TRADITION,
        MasteryEvolutionTier.SECT_IDENTITY,
    }
    assert sect.identity_summary.tradition_scores[SectMasteryKind.SCHOLAR] > 0.0
    assert any(
        item.discovery_type == "mastery_path"
        and item.mastery in {SectMasteryKind.SCHOLAR, SectMasteryKind.DIPLOMACY}
        for item in result.discoveries
    )


def test_sect_dna_has_21_dimensions_and_reinforces_latent_agent_seeds() -> None:
    assert len(SECT_DNA_DIMENSIONS) == 21
    assert len(set(SECT_DNA_DIMENSIONS)) == 21
    service = SectEvolutionScoringService()

    deltas = service.score_signals(
        agent_rows=[
            {"traits": [{"latent_affinity": {"category": "weapon", "value": "spear"}}]},
            {"traits": [{"latent_affinity": {"category": "element", "value": "fire"}}]},
            {"traits": [{"latent_affinity": {"category": "discipline", "value": "scholar"}}]},
        ]
    )

    assert deltas == {
        SectMasteryKind.SPEAR: 0.75,
        SectMasteryKind.FIRE: 0.75,
        SectMasteryKind.SCHOLAR: 0.75,
    }


def test_sect_dna_maps_existing_actions_and_events_deterministically() -> None:
    service = SectEvolutionScoringService()

    deltas = service.score_signals(
        event_type="training",
        event_context={"action_type": "mentor"},
        event_severity=0.5,
    )

    assert deltas == {
        SectMasteryKind.SCHOLAR: 1.2,
        SectMasteryKind.DIPLOMACY: 0.45,
    }


def test_hall_discovery_requires_dna_threshold_and_milestone_and_is_idempotent() -> None:
    sect = _sect()
    service = SectEvolutionScoringService()
    sect.record_mastery_progress(
        SectMasteryKind.SPEAR,
        delta=99.5,
        now=datetime(2026, 9, 4, 12, 0, tzinfo=timezone.utc),
    )

    first = service.apply_signals(
        sect,
        agent_rows=[
            {"traits": [{"latent_affinity": {"category": "weapon", "value": "spear"}}]}
        ],
        event_type="competition",
        now=datetime(2026, 9, 5, 12, 0, tzinfo=timezone.utc),
    )

    hall_discoveries = [item for item in first.discoveries if item.discovery_type == "hall"]
    assert len(hall_discoveries) == 1
    assert hall_discoveries[0].hall_key == "spear_hall"
    assert hall_discoveries[0].hall_name == "Spear Hall"
    assert hall_discoveries[0].milestone_event == "competition"
    assert sect.identity_summary.discovered_halls == ("spear_hall",)

    second = service.apply_signals(
        sect,
        agent_rows=[
            {"traits": [{"latent_affinity": {"category": "weapon", "value": "spear"}}]}
        ],
        event_type="competition",
        now=datetime(2026, 9, 6, 12, 0, tzinfo=timezone.utc),
    )
    assert not [item for item in second.discoveries if item.discovery_type == "hall"]


def test_school_emerges_after_sustained_hall_history() -> None:
    sect = _sect()
    service = SectEvolutionScoringService()
    sect.record_mastery_progress(
        SectMasteryKind.SPEAR,
        delta=99.5,
        now=datetime(2026, 9, 4, 12, 0, tzinfo=timezone.utc),
    )
    seed = [{"traits": [{"latent_affinity": {"category": "weapon", "value": "spear"}}]}]

    for day in (5, 6):
        service.apply_signals(
            sect,
            agent_rows=seed,
            event_type="competition",
            now=datetime(2026, 9, day, 12, 0, tzinfo=timezone.utc),
        )

    result = service.apply_signals(
        sect,
        agent_rows=seed,
        event_type="competition",
        now=datetime(2026, 9, 7, 12, 0, tzinfo=timezone.utc),
    )

    school_discoveries = [item for item in result.discoveries if item.discovery_type == "school"]
    assert len(school_discoveries) == 1
    assert school_discoveries[0].school_key == "blazing_lance_school"
    assert school_discoveries[0].school_name == "Blazing Lance School"
    assert school_discoveries[0].hall_key == "spear_hall"
    assert sect.identity_summary.hall_history["spear_hall"] == 3
    assert sect.identity_summary.discovered_schools == ("blazing_lance_school",)

    repeat = service.apply_signals(
        sect,
        agent_rows=seed,
        event_type="competition",
        now=datetime(2026, 9, 8, 12, 0, tzinfo=timezone.utc),
    )
    assert not [item for item in repeat.discoveries if item.discovery_type == "school"]


def test_tradition_emerges_after_sustained_school_history() -> None:
    sect = _sect()
    service = SectEvolutionScoringService()
    sect.record_mastery_progress(
        SectMasteryKind.SPEAR,
        delta=99.5,
        now=datetime(2026, 9, 4, 12, 0, tzinfo=timezone.utc),
    )
    seed = [{"traits": [{"latent_affinity": {"category": "weapon", "value": "spear"}}]}]

    tradition_result = None
    for day in range(5, 10):
        tradition_result = service.apply_signals(
            sect,
            agent_rows=seed,
            event_type="competition",
            now=datetime(2026, 9, day, 12, 0, tzinfo=timezone.utc),
        )

    assert tradition_result is not None
    tradition_discoveries = [item for item in tradition_result.discoveries if item.discovery_type == "tradition"]
    assert len(tradition_discoveries) == 1
    assert tradition_discoveries[0].tradition_key == "blazing_lance_school_tradition"
    assert tradition_discoveries[0].tradition_name == "Blazing Lance School Tradition"
    assert tradition_discoveries[0].school_key == "blazing_lance_school"
    assert tradition_discoveries[0].hall_key == "spear_hall"
    assert sect.identity_summary.school_history["blazing_lance_school"] == 3
    assert sect.identity_summary.discovered_traditions == ("blazing_lance_school_tradition",)

    repeat = service.apply_signals(
        sect,
        agent_rows=seed,
        event_type="competition",
        now=datetime(2026, 9, 10, 12, 0, tzinfo=timezone.utc),
    )
    assert not [item for item in repeat.discoveries if item.discovery_type == "tradition"]


def test_sect_evolution_service_emits_discovery_transition_events() -> None:
    sect = _sect()
    service = SectEvolutionScoringService()

    result = service.apply_signals(
        sect,
        goal_rows=[
            {"goal_type": "lead_sect", "priority": 1.0, "progress": 1.0, "completed": True},
            {"goal_type": "build_alliance", "priority": 1.0, "progress": 1.0, "completed": True},
            {"goal_type": "build_alliance", "priority": 1.0, "progress": 1.0, "completed": True},
            {"goal_type": "build_alliance", "priority": 1.0, "progress": 1.0, "completed": True},
            {"goal_type": "learn_skill", "priority": 1.0, "progress": 1.0, "completed": True},
            {"goal_type": "learn_skill", "priority": 1.0, "progress": 1.0, "completed": True},
            {"goal_type": "learn_skill", "priority": 1.0, "progress": 1.0, "completed": True},
            {"goal_type": "learn_skill", "priority": 1.0, "progress": 1.0, "completed": True},
        ],
        now=datetime(2026, 9, 4, 12, 0, tzinfo=timezone.utc),
    )

    assert sect.identity_summary.stage == SectEvolutionStage.DISCOVERED
    assert any(item.discovery_type == "mastery" and item.mastery == SectMasteryKind.SCHOLAR for item in result.discoveries)
    assert any(
        item.discovery_type == "mastery_path"
        and item.mastery == SectMasteryKind.SCHOLAR
        and item.mastery_tier == MasteryEvolutionTier.TRADITION
        for item in result.discoveries
    )
    assert any(item.discovery_type == "composite" and item.composite_identity == "Imperial Advisors" for item in result.discoveries)
    assert any(item.discovery_type == "identity" and item.identity_name == "Imperial Advisors" for item in result.discoveries)
    assert any(item.stage == SectEvolutionStage.DISCOVERED for item in result.discoveries)


def test_composite_identity_refines_from_weapon_and_element_pairing() -> None:
    sect = _sect()
    service = SectEvolutionScoringService()
    for mastery, delta in (
        (SectMasteryKind.SPEAR, 99.5),
        (SectMasteryKind.FIRE, 99.5),
    ):
        sect.record_mastery_progress(mastery, delta=delta, now=datetime(2026, 9, 4, 12, 0, tzinfo=timezone.utc))

    service.apply_signals(
        sect,
        event_type="competition",
        event_context={"hall_milestone": "spear"},
        now=datetime(2026, 9, 5, 12, 0, tzinfo=timezone.utc),
    )
    service.apply_signals(
        sect,
        event_type="breakthrough",
        event_context={"hall_milestone": "fire"},
        now=datetime(2026, 9, 6, 12, 0, tzinfo=timezone.utc),
    )

    summary = sect.refresh_identity_summary(datetime(2026, 9, 7, 12, 0, tzinfo=timezone.utc))

    assert summary.composite_identity == "Blazing Lance Sect"
    assert summary.identity_kind == SectIdentityKind.COMPOSITE
    assert summary.support_masteries == (SectMasteryKind.SPEAR, SectMasteryKind.FIRE)


def test_composite_identity_recognizes_archetypal_elemental_pairings() -> None:
    sect = _sect()
    for mastery, delta in (
        (SectMasteryKind.SPEAR, 99.5),
        (SectMasteryKind.LIGHTNING, 99.5),
    ):
        sect.record_mastery_progress(mastery, delta=delta, now=datetime(2026, 9, 4, 12, 0, tzinfo=timezone.utc))

    assert sect._derive_composite_identity([SectMasteryKind.SPEAR, SectMasteryKind.LIGHTNING]) == "Thunder Piercer Sect"


def test_composite_identity_reinforces_supporting_schools_and_tracks_public_drift() -> None:
    sect = _sect()
    service = SectEvolutionScoringService()
    sect.record_mastery_progress(SectMasteryKind.SPEAR, delta=99.5, now=datetime(2026, 9, 4, 12, 0, tzinfo=timezone.utc))
    sect.record_mastery_progress(SectMasteryKind.FIRE, delta=99.5, now=datetime(2026, 9, 4, 12, 0, tzinfo=timezone.utc))

    sect.identity_summary = sect.identity_summary.__class__(
        dominant_masteries=(SectMasteryKind.SPEAR, SectMasteryKind.FIRE),
        composite_identity="Blazing Lance Sect",
        stage=SectEvolutionStage.ESTABLISHED,
        identity_key="composite:spear:fire",
        identity_kind=SectIdentityKind.COMPOSITE,
        identity_name="Blazing Lance Sect",
        tradition_score=100.0,
        support_masteries=(SectMasteryKind.SPEAR, SectMasteryKind.FIRE),
        tradition_scores={SectMasteryKind.SPEAR: 100.0, SectMasteryKind.FIRE: 100.0},
        mastery_focus_tier=MasteryEvolutionTier.SECT_IDENTITY,
        discovered_halls=("spear_hall",),
        hall_history={"spear_hall": 3},
        discovered_schools=("blazing_lance_school",),
        school_history={"blazing_lance_school": 1},
        discovered_traditions=("blazing_lance_school_tradition",),
    )

    result = service.apply_signals(
        sect,
        event_type="competition",
        event_context={"hall_milestone": "spear"},
        now=datetime(2026, 9, 5, 12, 0, tzinfo=timezone.utc),
    )

    assert sect.identity_summary.identity_kind == SectIdentityKind.COMPOSITE
    assert sect.identity_summary.composite_identity == "Blazing Lance Sect"
    assert sect.identity_summary.school_history["blazing_lance_school"] >= 2
    assert result.discoveries == ()

    sect.mastery_states[SectMasteryKind.FIRE] = sect.mastery_states[SectMasteryKind.FIRE].__class__(
        kind=SectMasteryKind.FIRE,
        score=5.0,
        stage=SectEvolutionStage.LATENT,
        evolution_tier=MasteryEvolutionTier.INDIVIDUAL,
        last_reinforced_at=datetime(2026, 9, 4, 12, 0, tzinfo=timezone.utc),
    )
    sect.identity_summary = sect.identity_summary.__class__(
        dominant_masteries=(SectMasteryKind.SPEAR, SectMasteryKind.FIRE),
        composite_identity="Blazing Lance Sect",
        stage=SectEvolutionStage.ESTABLISHED,
        identity_key="composite:spear:fire",
        identity_kind=SectIdentityKind.COMPOSITE,
        identity_name="Blazing Lance Sect",
        tradition_score=100.0,
        support_masteries=(SectMasteryKind.SPEAR, SectMasteryKind.FIRE),
        tradition_scores={SectMasteryKind.SPEAR: 100.0, SectMasteryKind.FIRE: 5.0},
        mastery_focus_tier=MasteryEvolutionTier.SECT_IDENTITY,
        discovered_halls=("spear_hall",),
        hall_history={"spear_hall": 3},
        discovered_schools=("blazing_lance_school",),
        school_history={"blazing_lance_school": 2},
        discovered_traditions=("blazing_lance_school_tradition",),
    )
    drift_result = service.apply_signals(
        sect,
        event_type="training",
        now=datetime(2026, 9, 6, 12, 0, tzinfo=timezone.utc),
    )

    assert sect.identity_summary.composite_identity is None
    assert any(
        item.discovery_type == "composite_drift"
        and item.composite_identity == "Blazing Lance Sect"
        for item in drift_result.discoveries
    )


def test_public_recognition_reinforces_school_history_and_applies_cron_drift() -> None:
    sect = _sect()
    service = SectEvolutionScoringService()
    sect.identity_summary = sect.identity_summary.__class__(
        dominant_masteries=(SectMasteryKind.SPEAR,),
        composite_identity=None,
        stage=SectEvolutionStage.DISCOVERED,
        identity_key="mastery:spear",
        identity_kind=SectIdentityKind.MASTERY,
        identity_name="Spear Tradition",
        tradition_score=80.0,
        support_masteries=(SectMasteryKind.SPEAR,),
        tradition_scores={SectMasteryKind.SPEAR: 80.0},
        mastery_focus_tier=MasteryEvolutionTier.TRADITION,
        discovered_halls=("spear_hall",),
        hall_history={"spear_hall": 3},
        discovered_schools=("blazing_lance_school",),
        school_history={"blazing_lance_school": 3},
        discovered_traditions=("blazing_lance_school_tradition",),
    )

    service.apply_signals(
        sect,
        event_type="festival",
        event_context={"public_recognition": True, "school_milestone": "spear"},
        now=datetime(2026, 9, 5, 12, 0, tzinfo=timezone.utc),
    )
    assert sect.identity_summary.school_history["blazing_lance_school"] >= 4

    service.apply_signals(
        sect,
        event_type="routine",
        now=datetime(2026, 9, 6, 12, 0, tzinfo=timezone.utc),
    )
    assert sect.identity_summary.school_history["blazing_lance_school"] < 4


def test_sect_evolution_service_applies_decay_and_emits_drift_transition() -> None:
    sect = _sect()
    service = SectEvolutionScoringService()
    sect.record_mastery_progress(SectMasteryKind.SWORD, delta=68.0, now=datetime(2026, 9, 4, 9, 0, tzinfo=timezone.utc))

    result = service.apply_signals(
        sect,
        goal_rows=[
            {"goal_type": "build_alliance", "priority": 1.0, "progress": 1.0, "completed": True},
            {"goal_type": "build_alliance", "priority": 1.0, "progress": 1.0, "completed": True},
            {"goal_type": "lead_sect", "priority": 1.0, "progress": 1.0, "completed": True},
            {"goal_type": "learn_skill", "priority": 1.0, "progress": 1.0, "completed": True},
            {"goal_type": "learn_skill", "priority": 1.0, "progress": 1.0, "completed": True},
        ],
        now=datetime(2026, 9, 4, 12, 0, tzinfo=timezone.utc),
    )

    assert sect.mastery_states[SectMasteryKind.SWORD].stage == SectEvolutionStage.STRONG
    assert sect.mastery_states[SectMasteryKind.SWORD].score < 60.0
    assert any(
        item.discovery_type == "mastery_drift"
        and item.mastery == SectMasteryKind.SWORD
        and item.prior_stage == SectEvolutionStage.DISCOVERED
        and item.stage == SectEvolutionStage.STRONG
        for item in result.discoveries
    )


def test_evolution_evidence_projection_is_replay_idempotent() -> None:
    sect = _sect()
    service = SectEvolutionScoringService()
    event_id = uuid.uuid4()
    actor_id = uuid.uuid4()
    now = datetime(2026, 9, 4, 12, 0, tzinfo=timezone.utc)
    hook = MemoryHook(
        agent_id=actor_id,
        summary="Canonical event memory",
        source_event_id=event_id,
        importance=0.8,
        emotional_weight=0.4,
        timestamp=now,
        memory_type=MemoryType.PROMOTION,
        category=MemoryCategory.PROMOTION,
    )

    for _ in range(2):
        service.apply_signals(
            sect,
            memory_hooks=[hook],
            event_type="death",
            source_event_id=event_id,
            participant_ids=[(actor_id, "witness")],
            now=now,
        )

    records = sect.identity_summary.evidence_records
    assert len(records) == 2
    assert {record.kind for record in records} == {EvidenceKind.LOSS, EvidenceKind.MEMORY}
    assert {record.event_id for record in records} == {str(event_id)}
