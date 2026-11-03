"""Unit tests for Agent aggregate root."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from wuxia.core.exceptions import DomainError
from wuxia.domain.agents.models import (
    Agent,
    CultivationStage,
    Memory,
    MemoryType,
    Relationship,
    RelationshipType,
    SkillCategory,
    SkillDefinition,
)
from wuxia.domain.agents.services import (
    grant_skill,
    train_skill,
)
from wuxia.domain.agents.skill_catalog import INITIAL_SKILLS, SKILL_MUTATIONS
from wuxia.domain.agents.skill_progression import xp_required_for_level


def _agent() -> Agent:
    return Agent(
        id=uuid.uuid4(),
        sect_id=uuid.uuid4(),
        name="Wei Xiu",
        cultivation_stage=CultivationStage.QI_CONDENSATION,
    )


def _skill_def(name: str = "Iron Fist") -> SkillDefinition:
    return SkillDefinition(
        id=uuid.uuid4(),
        name=name,
        category=SkillCategory.COMBAT,
        description="A powerful strike.",
        max_level=10,
    )


# --- Memory ------------------------------------------------------------------


def test_remember_appends_memory():
    agent = _agent()
    mem = Memory(
        id=uuid.uuid4(),
        memory_type=MemoryType.TRIUMPH,
        summary="Defeated a rival.",
        importance=0.7,
        emotional_weight=0.9,
        created_at=datetime.now(UTC),
    )
    agent.remember(mem)
    assert len(agent.memories) == 1


def test_remember_is_idempotent():
    agent = _agent()
    mem = Memory(
        id=uuid.uuid4(),
        memory_type=MemoryType.TRIUMPH,
        summary="Defeated a rival.",
        importance=0.7,
        emotional_weight=0.9,
        created_at=datetime.now(UTC),
    )
    agent.remember(mem)
    agent.remember(mem)
    assert len(agent.memories) == 1


def test_purge_expired_removes_old_memories():
    agent = _agent()
    now = datetime.now(UTC)
    stale = Memory(
        id=uuid.uuid4(),
        memory_type=MemoryType.GRUDGE,
        summary="Old grudge.",
        importance=0.5,
        emotional_weight=-0.3,
        created_at=now - timedelta(days=10),
        expires_at=now - timedelta(days=1),
    )
    permanent = Memory(
        id=uuid.uuid4(),
        memory_type=MemoryType.BOND,
        summary="Lifelong bond.",
        importance=0.8,
        emotional_weight=0.8,
        created_at=now,
    )
    agent.remember(stale)
    agent.remember(permanent)
    removed = agent.purge_expired(now)
    assert removed == 1
    assert len(agent.memories) == 1
    assert agent.memories[0].id == permanent.id


def test_strongest_memories_returns_sorted():
    agent = _agent()
    now = datetime.now(UTC)
    for i, importance in enumerate([0.1, 0.9, 0.8, 0.5]):
        agent.remember(
            Memory(
                id=uuid.uuid4(),
                memory_type=MemoryType.REVELATION,
                summary="Event.",
                importance=importance,
                emotional_weight=0.0,
                created_at=now,
            )
        )
    top2 = agent.strongest_memories(n=2)
    assert top2[0].importance >= top2[1].importance


# --- Relationships -----------------------------------------------------------


def test_set_relationship_upserts():
    agent = _agent()
    target = uuid.uuid4()
    rel1 = Relationship(
        id=uuid.uuid4(),
        target_agent_id=target,
        relationship_type=RelationshipType.NEUTRAL,
        score=0,
        previous_type=None,
        last_event_id=None,
        updated_at=datetime.now(UTC),
    )
    rel2 = Relationship(
        id=uuid.uuid4(),
        target_agent_id=target,
        relationship_type=RelationshipType.FRIEND,
        score=40,
        previous_type=RelationshipType.NEUTRAL,
        last_event_id=None,
        updated_at=datetime.now(UTC),
    )
    agent.set_relationship(rel1)
    agent.set_relationship(rel2)
    assert len(agent.relationships) == 1
    assert agent.relationship_with(target).relationship_type == RelationshipType.FRIEND


# --- Skills ------------------------------------------------------------------


def test_learn_skill_adds_skill():
    agent = _agent()
    defn = _skill_def()
    grant_skill(agent=agent, definition=defn, now=datetime.now(UTC))
    assert len(agent.skills) == 1
    assert agent.skills[0].skill_name == "Iron Fist"


def test_learn_skill_raises_on_duplicate():
    agent = _agent()
    defn = _skill_def()
    grant_skill(agent=agent, definition=defn, now=datetime.now(UTC))
    with pytest.raises(DomainError):
        grant_skill(agent=agent, definition=defn, now=datetime.now(UTC))


def test_gain_experience_accumulates():
    agent = _agent()
    defn = _skill_def()
    skill = grant_skill(agent=agent, definition=defn, now=datetime.now(UTC))
    agent.gain_experience(skill.skill_id, 50.0)
    assert agent.skills[0].xp == 50


def test_train_skill_increases_level_and_unlocks_mutation():
    agent = _agent()
    iron_palm = next(s for s in INITIAL_SKILLS if s.name == "Iron Palm")
    learned = grant_skill(agent=agent, definition=iron_palm, now=datetime.now(UTC))

    catalogue = {d.id: d for d in INITIAL_SKILLS}
    result = train_skill(
        agent=agent,
        skill_id=learned.skill_id,
        xp_gain=xp_required_for_level(5),
        catalogue=catalogue,
        now=datetime.now(UTC),
    )

    assert result.new_level >= 5
    assert len(learned.mutations) >= 1
    unlocked_ids = {str(m.mutation_id) for m in learned.mutations}
    assert str(SKILL_MUTATIONS[learned.skill_id][0].id) in unlocked_ids


# --- Cultivation stage -------------------------------------------------------


def test_advance_stage_progresses():
    agent = _agent()
    assert agent.cultivation_stage == CultivationStage.QI_CONDENSATION
    agent.advance_stage()
    assert agent.cultivation_stage == CultivationStage.FOUNDATION


def test_advance_stage_raises_at_max():
    agent = _agent()
    for _ in range(6):  # QI_CONDENSATION → ... → MAHAYANA
        agent.advance_stage()
    with pytest.raises(DomainError):
        agent.advance_stage()
