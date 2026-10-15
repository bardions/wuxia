"""
Agent bounded context.

Aggregate root : Agent
Owned entities : Memory, Relationship, AgentSkill
Value objects  : Trait
Reference data : SkillDefinition (read-only catalogue, no aggregate)

Ownership rule : Only Agent mutates its own Memory, Relationship,
                 and AgentSkill children.  Cross-aggregate access is
                 by UUID reference only.
"""
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum

from wuxia.core.exceptions import DomainError
from wuxia.domain.agents.identity import CharacterIdentity

# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------

class CultivationStage(StrEnum):
    QI_CONDENSATION = "qi_condensation"
    FOUNDATION       = "foundation"
    CORE_FORMATION   = "core_formation"
    NASCENT_SOUL     = "nascent_soul"
    VOID_REFINEMENT  = "void_refinement"
    BODY_INTEGRATION = "body_integration"
    MAHAYANA         = "mahayana"


class SkillCategory(StrEnum):
    COMBAT    = "combat"
    CRAFTING  = "crafting"
    SPIRITUAL = "spiritual"
    SOCIAL    = "social"
    KNOWLEDGE = "knowledge"


class MutationTrigger(StrEnum):
    LEVEL_REACHED = "level_reached"
    EVENT_CHAIN = "event_chain"
    RELATIONSHIP_STATE = "relationship_state"


class RelationshipType(StrEnum):
    NEUTRAL           = "neutral"           # -19 ≤ score ≤ +19
    FRIEND            = "friend"            # +20 ≤ score ≤ +59
    RIVAL             = "rival"             # -59 ≤ score ≤ -20
    MENTOR            = "mentor"            # explicit role; requires score ≥ 0
    DISCIPLE          = "disciple"          # explicit role; requires score ≥ 0
    TRUSTED_COMPANION = "trusted_companion" # score ≥ +60 (auto)
    ENEMY             = "enemy"             # score ≤ -60 (auto)


class MemoryType(StrEnum):
    TRIUMPH    = "triumph"
    TRAUMA     = "trauma"
    BOND       = "bond"
    GRUDGE     = "grudge"
    REVELATION = "revelation"
    OATH       = "oath"
    TRAINING   = "training"
    DEFEAT     = "defeat"
    FRIENDSHIP = "friendship"
    PROMOTION  = "promotion"
    BETRAYAL   = "betrayal"


class GoalCategory(StrEnum):
    PERSONAL_GROWTH = "personal_growth"
    STATUS = "status"
    POWER = "power"
    WEALTH = "wealth"
    KNOWLEDGE = "knowledge"
    RECOGNITION = "recognition"


class GoalType(StrEnum):
    LEARN_SKILL              = "learn_skill"
    REACH_REALM              = "reach_realm"
    BECOME_ELDER             = "become_elder"
    LEAD_SECT                = "lead_sect"
    BECOME_STRONGEST_DISCIPLE = "become_strongest_disciple"
    ADVANCE_CULTIVATION      = "advance_cultivation"   # compatibility alias
    MASTER_SKILL             = "master_skill"           # compatibility alias
    BUILD_ALLIANCE           = "build_alliance"         # compatibility alias
    ELIMINATE_RIVAL          = "eliminate_rival"        # compatibility alias
    ACCUMULATE_QI            = "accumulate_qi"          # compatibility alias
    PROTECT_DISCIPLE         = "protect_disciple"        # compatibility alias
    SEIZE_POWER              = "seize_power"            # compatibility alias


# ---------------------------------------------------------------------------
# Value objects  (frozen — equality by value, not identity)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Trait:
    """A named personality axis. Value is normalised −1.0 → +1.0."""
    name:  str
    value: float


# ---------------------------------------------------------------------------
# Reference data  (catalogue entry — no aggregate, never mutated in-game)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SkillDefinition:
    id:          uuid.UUID
    name:        str
    category:    SkillCategory
    description: str
    max_level:   int


@dataclass(frozen=True)
class SkillModifier:
    """A numeric modifier contributed by a skill or mutation."""
    id: uuid.UUID
    stat: str                  # e.g. combat_power, move_speed, resilience
    additive: float = 0.0
    multiplicative: float = 1.0


@dataclass(frozen=True)
class SkillMutation:
    """A mutation that alters skill behavior once unlocked."""
    id: uuid.UUID
    name: str
    summary: str
    unlock_level: int
    trigger: MutationTrigger
    modifiers: list[SkillModifier]


@dataclass
class AgentSkillMutation:
    """State of a mutation on a learned skill."""
    mutation_id: uuid.UUID
    unlocked: bool = False
    active: bool = False
    unlocked_at: datetime | None = None


# ---------------------------------------------------------------------------
# Child entities  (owned by Agent — no life outside the aggregate)
# ---------------------------------------------------------------------------

@dataclass
class Goal:
    """
    A structured objective an agent is pursuing.
    Stored as JSONB — must remain JSON-serialisable.
    """
    id:          uuid.UUID
    goal_type:   GoalType
    priority:    float              # 0.0 background → 1.0 obsessive
    target_id:   uuid.UUID | None = None   # agent/skill this goal concerns
    progress:    float = 0.0        # 0.0 → 1.0
    completed:   bool  = False
    goal_category: GoalCategory | None = None
    created_at:  datetime | None = None

    def advance(self, amount: float) -> None:
        self.progress = min(round(self.progress + amount, 4), 1.0)
        if self.progress >= 1.0:
            self.completed = True

    def evolve(self, *, urgency: float, now: datetime | None = None) -> None:
        if now is not None:
            self.created_at = self.created_at or now
        self.priority = max(0.0, min(1.0, round(self.priority + urgency, 4)))

@dataclass
class AgentSkill:
    """An agent's mastery of one skill from the catalogue."""
    id:          uuid.UUID
    skill_id:    uuid.UUID     # FK → SkillDefinition
    skill_name:  str           # denormalised for display
    category:    SkillCategory
    level:       int
    xp:          int
    acquired_at: datetime
    modifiers:   list[SkillModifier] = field(default_factory=list)
    mutations:   list[AgentSkillMutation] = field(default_factory=list)


@dataclass
class Relationship:
    """
    One directional bond: this agent → target.

    score      : integer −100 (pure enmity) → +100 (devoted loyalty)
    type       : derived from score via thresholds, except MENTOR/DISCIPLE
                 which are explicit roles that override threshold derivation
                 until score drops below -40.
    The target agent stores the reciprocal row independently.
    """
    id:                uuid.UUID
    target_agent_id:   uuid.UUID
    relationship_type: RelationshipType
    score:             int              # -100 ≤ score ≤ +100
    previous_type:     RelationshipType | None  # set when type transitions
    last_event_id:     uuid.UUID | None         # event that last changed this
    updated_at:        datetime

    def apply_delta(
        self, delta: int, event_id: uuid.UUID | None = None
    ) -> bool:
        """
        Apply a score change.  Clamps to [-100, +100].
        Returns True if the relationship_type changed (a transition occurred).
        Must be imported from relationship_rules to derive the new type.
        """
        from wuxia.domain.agents.relationship_rules import derive_type
        old_type           = self.relationship_type
        self.score         = max(-100, min(100, self.score + delta))
        self.relationship_type = derive_type(self.score, old_type)
        self.last_event_id = event_id
        self.updated_at    = datetime.now(UTC)
        transitioned       = self.relationship_type != old_type
        if transitioned:
            self.previous_type = old_type
        return transitioned


@dataclass
class Memory:
    """
    An agent's subjective record of something that happened.

    importance       : 0.0 trivial → 1.0 life-defining.  Drives how long the
                       memory survives forgetting.  Set once at creation.
    emotional_weight : −1.0 terrible → +1.0 joyful.  Influences decision
                       scoring independently of importance.
    replay_count     : how many times this memory influenced a decision.
                       Each replay extends its stability (spaced repetition).
    last_recalled_at : timestamp of the most recent replay.  Used as the
                       anchor point for the forgetting curve calculation.
    """
    id:               uuid.UUID
    memory_type:      MemoryType
    summary:          str              # human-readable one-line description
    importance:       float            # 0.0 → 1.0
    emotional_weight: float            # −1.0 → +1.0
    created_at:       datetime
    event_id:         uuid.UUID | None = None
    expires_at:       datetime | None = None    # None = decays naturally
    replay_count:     int = 0
    last_recalled_at: datetime | None = None

    def record_recall(self, now: datetime) -> None:
        """Mark this memory as having influenced a decision this tick."""
        self.replay_count    += 1
        self.last_recalled_at = now

    @property
    def source_event_id(self) -> uuid.UUID | None:
        """Compatibility alias for event_id used by the memory engine contract."""
        return self.event_id

    @property
    def timestamp(self) -> datetime:
        """Compatibility alias for created_at used by the memory engine contract."""
        return self.created_at


# ---------------------------------------------------------------------------
# Aggregate root
# ---------------------------------------------------------------------------

_STAGES = list(CultivationStage)


@dataclass
class Agent:
    """
    Aggregate root for the Agent bounded context.

    All mutations to Memory, Relationship, and AgentSkill must go through
    the methods below — never directly via the lists.
    """
    id:                 uuid.UUID
    sect_id:            uuid.UUID
    name:               str
    cultivation_stage:  CultivationStage
    qi_affinity:        float = 1.0
    loyalty:            float = 0.5
    traits:             list[Trait]        = field(default_factory=list)
    goals:              list[Goal]         = field(default_factory=list)
    memories:           list[Memory]       = field(default_factory=list)
    relationships:      list[Relationship] = field(default_factory=list)
    skills:             list[AgentSkill]   = field(default_factory=list)
    created_at:         datetime           = field(default_factory=lambda: datetime.now(UTC))
    identity:           CharacterIdentity | None = None

    # --- Goals -----------------------------------------------------------

    def add_goal(self, goal: Goal) -> None:
        if not any(g.id == goal.id for g in self.goals):
            self.goals.append(goal)

    def active_goals(self) -> list[Goal]:
        return [g for g in self.goals if not g.completed]

    def highest_priority_goal(self) -> Goal | None:
        active = self.active_goals()
        return max(active, key=lambda g: g.priority) if active else None

    # --- Memory ----------------------------------------------------------

    def remember(self, memory: Memory) -> None:
        """Append a new memory. Duplicates by id are silently ignored."""
        if not any(m.id == memory.id for m in self.memories):
            self.memories.append(memory)

    def purge_expired(self, now: datetime) -> int:
        """Remove memories whose hard expiry has passed. Returns count removed."""
        before = len(self.memories)
        self.memories = [
            m for m in self.memories
            if m.expires_at is None or m.expires_at > now
        ]
        return before - len(self.memories)

    def forget_weak(self, now: datetime) -> int:
        """
        Remove memories whose computed strength has fallen below the forget
        threshold (Ebbinghaus decay).  Returns count removed.
        """
        from wuxia.domain.agents.memory_rules import is_forgotten
        before = len(self.memories)
        self.memories = [m for m in self.memories if not is_forgotten(m, now)]
        return before - len(self.memories)

    def active_memories(
        self,
        now: datetime,
        limit: int = 10,
        context_types: set | None = None,
    ) -> list[tuple["Memory", float]]:
        """
        Return live memories sorted by current strength (importance × retention),
        with optional context-type boost.  Forgotten memories are excluded.

        Returns list of (Memory, strength) tuples.
        """
        from wuxia.domain.agents.memory_rules import prioritize_memories
        return prioritize_memories(self.memories, now,
                                   context_types=context_types, limit=limit)

    def strongest_memories(self, n: int = 5) -> list["Memory"]:
        """Compatibility shim — returns top-N by importance (no decay)."""
        return sorted(self.memories, key=lambda m: m.importance, reverse=True)[:n]

    # --- Relationship ----------------------------------------------------

    def set_relationship(self, rel: Relationship) -> None:
        """Upsert a relationship with a target agent."""
        self.relationships = [
            r for r in self.relationships if r.target_agent_id != rel.target_agent_id
        ]
        self.relationships.append(rel)

    def relationship_with(self, target_id: uuid.UUID) -> Relationship | None:
        return next(
            (r for r in self.relationships if r.target_agent_id == target_id), None
        )

    # --- Skills ----------------------------------------------------------

    def learn_skill(self, skill: AgentSkill) -> None:
        if any(s.skill_id == skill.skill_id for s in self.skills):
            raise DomainError(
                f"Agent '{self.name}' already knows skill '{skill.skill_name}'."
            )
        self.skills.append(skill)

    def gain_xp(self, skill_id: uuid.UUID, amount: int) -> None:
        skill = next((s for s in self.skills if s.skill_id == skill_id), None)
        if skill is None:
            raise DomainError(f"Agent '{self.name}' does not have skill {skill_id}.")
        skill.xp = max(skill.xp + amount, 0)

    def gain_experience(self, skill_id: uuid.UUID, amount: float) -> None:
        """Compatibility shim. Converts to integer XP increments."""
        self.gain_xp(skill_id, int(round(amount)))

    # --- Cultivation -----------------------------------------------------

    def advance_stage(self) -> CultivationStage:
        """Advance to the next cultivation stage. Raises DomainError at max."""
        idx = _STAGES.index(self.cultivation_stage)
        if idx >= len(_STAGES) - 1:
            raise DomainError(
                f"Agent '{self.name}' has reached the highest stage: {self.cultivation_stage}."
            )
        self.cultivation_stage = _STAGES[idx + 1]
        return self.cultivation_stage
