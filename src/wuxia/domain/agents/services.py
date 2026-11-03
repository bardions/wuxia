"""
Agent domain services — operations that span the Agent aggregate
but do not belong to a single instance.

Rules:
  - No I/O. Pure functions only.
  - Domain services may call aggregate methods.
  - They must not import from infrastructure or api layers.
"""

import uuid
from datetime import datetime

from wuxia.core.exceptions import DomainError
from wuxia.domain.agents.memory_rules import score_importance
from wuxia.domain.agents.models import (
    Agent,
    AgentSkill,
    Memory,
    MemoryType,
    Relationship,
    RelationshipType,
    SkillDefinition,
)
from wuxia.domain.agents.skill_catalog import SKILL_MUTATIONS
from wuxia.domain.agents.skill_progression import ProgressionResult, progress_skill


def create_memory_from_event(
    *,
    agent: Agent,
    event_id: uuid.UUID,
    memory_type: MemoryType,
    summary: str,
    emotional_weight: float,
    event_severity: float = 0.5,
    now: datetime,
    expires_at: datetime | None = None,
) -> Memory:
    """
    Factory: build a Memory for an event and attach it to the agent.
    Importance is computed from (memory_type, event_severity, emotional_weight).
    Returns the new Memory.
    """
    importance = score_importance(memory_type, event_severity, emotional_weight)
    memory = Memory(
        id=uuid.uuid4(),
        memory_type=memory_type,
        summary=summary,
        importance=importance,
        emotional_weight=emotional_weight,
        created_at=now,
        event_id=event_id,
        expires_at=expires_at,
    )
    agent.remember(memory)
    return memory


def initialise_relationship(
    *,
    agent: Agent,
    target_agent_id: uuid.UUID,
    relationship_type: RelationshipType = RelationshipType.NEUTRAL,
    now: datetime,
) -> Relationship:
    """
    Create and record a neutral relationship between two agents.
    The caller is responsible for creating the reciprocal row on the target.
    """
    from wuxia.domain.agents.relationship_rules import score_for_type

    rel = Relationship(
        id=uuid.uuid4(),
        target_agent_id=target_agent_id,
        relationship_type=relationship_type,
        score=score_for_type(relationship_type),
        previous_type=None,
        last_event_id=None,
        updated_at=now,
    )
    agent.set_relationship(rel)
    return rel


def grant_skill(
    *,
    agent: Agent,
    definition: SkillDefinition,
    now: datetime,
) -> AgentSkill:
    """Grant a skill from the catalogue to an agent at level 1."""
    skill = AgentSkill(
        id=uuid.uuid4(),
        skill_id=definition.id,
        skill_name=definition.name,
        category=definition.category,
        level=1,
        xp=0,
        acquired_at=now,
        modifiers=[],
        mutations=[],
    )
    agent.learn_skill(skill)
    return skill


def train_skill(
    *,
    agent: Agent,
    skill_id: uuid.UUID,
    xp_gain: int,
    catalogue: dict[uuid.UUID, SkillDefinition],
    now: datetime,
) -> ProgressionResult:
    """Apply training XP to one learned skill and process level-based mutations."""
    learned = next((s for s in agent.skills if s.skill_id == skill_id), None)
    if learned is None:
        raise DomainError(f"Agent '{agent.name}' does not know skill {skill_id}.")

    definition = catalogue.get(skill_id)
    if definition is None:
        raise DomainError(f"Skill definition not found for {skill_id}.")

    return progress_skill(
        learned,
        xp_gain=xp_gain,
        max_level=definition.max_level,
        available_mutations=SKILL_MUTATIONS.get(skill_id, []),
        now=now,
    )
