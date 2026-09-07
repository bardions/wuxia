from __future__ import annotations

import uuid
from datetime import UTC, datetime, timezone

from wuxia.application.sect_evolution_service import SectEvolutionScoringService
from wuxia.domain.agents.memory_hooks import MemoryCategory, MemoryHook
from wuxia.domain.agents.models import MemoryType
from wuxia.domain.events.models import EventType
from wuxia.domain.events.story_chain_rules import StoryChainStep, StoryChainStepKind
from wuxia.domain.sect.models import MasteryEvolutionTier, Sect, SectEvolutionStage, SectIdentityKind, SectMasteryKind, SectTier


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
