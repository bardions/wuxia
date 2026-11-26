"""
Decision layer — rule-based action selection.

Takes Agent + Evaluation → Action.

No AI. No randomness by default (pass rng for variety).
Pure functions only; no I/O.

Scoring model
─────────────
Each candidate ActionType accumulates a score from four independent signals:

  1. STIMULUS AFFINITY  — how strongly this action responds to current stimuli
  2. GOAL ALIGNMENT     — how directly this action serves active goals
  3. TRAIT DRIVE        — how much the agent's personality pushes this action
  4. MEMORY PRESSURE    — how past experiences nudge this action up or down

The candidate with the highest total score becomes the Decision.
Tie-breaking is deterministic (ActionType enum order).
"""

import random
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from wuxia.domain.agents.actions import (
    Action,
    ActionType,
    challenge,
    forge_alliance,
    meditate,
    request_record_review,
    rest,
    seek_breakthrough,
    train,
)
from wuxia.domain.agents.evaluation import Evaluation
from wuxia.domain.agents.goal_engine import GoalEngine
from wuxia.domain.agents.models import Agent, GoalType, MemoryType, RelationshipType
from wuxia.domain.agents.perception import StimulusType

# ---------------------------------------------------------------------------
# Scoring tables
# ---------------------------------------------------------------------------

# How strongly each stimulus pushes toward an action
_STIMULUS_ACTION: dict[tuple[StimulusType, ActionType], float] = {
    (StimulusType.SECT_QI_LOW, ActionType.MEDITATE): 1.5,
    (StimulusType.SECT_QI_ABUNDANT, ActionType.SEEK_BREAKTHROUGH): 1.2,
    (StimulusType.SECT_QI_ABUNDANT, ActionType.TRAIN): 0.8,
    (StimulusType.BREAKTHROUGH_READY, ActionType.SEEK_BREAKTHROUGH): 2.0,
    (StimulusType.SKILL_MASTERY_CLOSE, ActionType.TRAIN): 2.0,
    (StimulusType.RIVAL_PRESENT, ActionType.CHALLENGE): 1.8,
    (StimulusType.RIVAL_PRESENT, ActionType.FORGE_ALLIANCE): -0.5,  # rivals don't ally
    (StimulusType.AGENT_THREATENED, ActionType.FORGE_ALLIANCE): 1.0,
    (StimulusType.RECENT_BETRAYAL, ActionType.CHALLENGE): 1.5,
    (StimulusType.RECENT_ALLIANCE, ActionType.FORGE_ALLIANCE): 1.2,
    (StimulusType.RECENT_ALLIANCE, ActionType.MENTOR): 0.8,
    (StimulusType.BUILDING_AVAILABLE, ActionType.TRAIN): 1.0,
    (StimulusType.BUILDING_AVAILABLE, ActionType.MEDITATE): 0.6,
    (StimulusType.GOAL_URGENT, ActionType.SEEK_BREAKTHROUGH): 1.0,
}

# How strongly each goal type drives each action
_GOAL_ACTION: dict[tuple[GoalType, ActionType], float] = {
    (GoalType.ADVANCE_CULTIVATION, ActionType.SEEK_BREAKTHROUGH): 3.0,
    (GoalType.ADVANCE_CULTIVATION, ActionType.MEDITATE): 1.0,
    (GoalType.MASTER_SKILL, ActionType.TRAIN): 3.0,
    (GoalType.BUILD_ALLIANCE, ActionType.FORGE_ALLIANCE): 3.0,
    (GoalType.BUILD_ALLIANCE, ActionType.MENTOR): 1.5,
    (GoalType.ELIMINATE_RIVAL, ActionType.CHALLENGE): 3.0,
    (GoalType.ACCUMULATE_QI, ActionType.MEDITATE): 2.5,
    (GoalType.PROTECT_DISCIPLE, ActionType.FORGE_ALLIANCE): 1.5,
    (GoalType.PROTECT_DISCIPLE, ActionType.PATROL): 2.0,
    (GoalType.SEIZE_POWER, ActionType.CHALLENGE): 2.5,
    (GoalType.SEIZE_POWER, ActionType.SEEK_BREAKTHROUGH): 1.5,
}

# How strongly each trait pushes each action (multiplied by trait value)
_TRAIT_ACTION: dict[tuple[str, ActionType], float] = {
    ("aggression", ActionType.CHALLENGE): 2.0,
    ("aggression", ActionType.FORGE_ALLIANCE): -1.0,
    ("ambition", ActionType.SEEK_BREAKTHROUGH): 2.0,
    ("ambition", ActionType.MEDITATE): 0.5,
    ("loyalty", ActionType.FORGE_ALLIANCE): 1.5,
    ("loyalty", ActionType.BETRAY): -3.0,
    ("caution", ActionType.REST): 1.0,
    ("caution", ActionType.CHALLENGE): -1.5,
    ("diligence", ActionType.TRAIN): 2.0,
    ("diligence", ActionType.REST): -1.0,
    ("cunning", ActionType.BETRAY): 1.5,
    ("cunning", ActionType.FORGE_ALLIANCE): 0.5,
}

# How memories push actions (multiplied by emotional_weight)
_MEMORY_ACTION: dict[tuple[MemoryType, ActionType], float] = {
    (MemoryType.TRAUMA, ActionType.CHALLENGE): -1.0,  # past trauma makes agents wary
    (MemoryType.TRAUMA, ActionType.REST): 0.8,
    (MemoryType.GRUDGE, ActionType.CHALLENGE): 2.0,
    (MemoryType.GRUDGE, ActionType.FORGE_ALLIANCE): -1.5,
    (MemoryType.BETRAYAL, ActionType.CHALLENGE): 2.2,
    (MemoryType.BETRAYAL, ActionType.FORGE_ALLIANCE): -2.0,
    (MemoryType.TRIUMPH, ActionType.SEEK_BREAKTHROUGH): 1.0,
    (MemoryType.TRIUMPH, ActionType.CHALLENGE): 0.5,
    (MemoryType.PROMOTION, ActionType.SEEK_BREAKTHROUGH): 1.2,
    (MemoryType.BOND, ActionType.FORGE_ALLIANCE): 1.5,
    (MemoryType.FRIENDSHIP, ActionType.FORGE_ALLIANCE): 1.7,
    (MemoryType.BOND, ActionType.MENTOR): 1.0,
    (MemoryType.OATH, ActionType.SEEK_BREAKTHROUGH): 1.5,  # oaths drive ambition
    (MemoryType.REVELATION, ActionType.TRAIN): 1.0,
    (MemoryType.TRAINING, ActionType.TRAIN): 1.1,
    (MemoryType.DEFEAT, ActionType.REST): 0.9,
}

_RECALL_PRESSURE: dict[MemoryType, float] = {
    MemoryType.TRAUMA: 0.35,
    MemoryType.BETRAYAL: 0.45,
    MemoryType.BOND: 0.25,
    MemoryType.FRIENDSHIP: 0.20,
    MemoryType.PROMOTION: 0.30,
    MemoryType.TRAINING: 0.15,
}


# ---------------------------------------------------------------------------
# Candidate action builders
# ---------------------------------------------------------------------------


def _best_rival(agent: Agent) -> uuid.UUID | None:
    enemies = [
        r
        for r in agent.relationships
        if r.relationship_type in (RelationshipType.RIVAL, RelationshipType.ENEMY)
    ]
    return min(enemies, key=lambda r: r.score).target_agent_id if enemies else None


def _best_ally_candidate(agent: Agent) -> uuid.UUID | None:
    neutrals = [
        r
        for r in agent.relationships
        if r.relationship_type == RelationshipType.NEUTRAL and r.score >= 0
    ]
    return max(neutrals, key=lambda r: r.score).target_agent_id if neutrals else None


def _best_skill_to_train(agent: Agent) -> uuid.UUID | None:
    if not agent.skills:
        return None
    return max(agent.skills, key=lambda s: s.xp).skill_id


# ---------------------------------------------------------------------------
# Core scoring
# ---------------------------------------------------------------------------


def _goal_conflict_penalty(agent: Agent, action_type: ActionType) -> float:
    (
        'Reduce action scores when a high-severity conflict makes the'
        ' current action internally inconsistent.'
    )
    conflicts = GoalEngine().detect_conflicts(agent)
    if not conflicts:
        return 0.0

    total_severity = sum(conflict.severity for conflict in conflicts)
    if total_severity <= 0.0:
        return 0.0

    if action_type == ActionType.CHALLENGE:
        return round(total_severity * 8.0, 4)
    if action_type == ActionType.SEEK_BREAKTHROUGH:
        return round(total_severity * 9.0, 4)

    goal_by_id = {goal.id: goal for goal in agent.active_goals()}
    penalty = 0.0
    for conflict in conflicts:
        left = goal_by_id.get(conflict.goal_id)
        right = goal_by_id.get(conflict.conflicting_goal_id)
        if left is None or right is None:
            continue

        for goal in (left, right):
            if (goal.goal_type, action_type) not in _GOAL_ACTION:
                continue
            penalty += conflict.severity * (2.0 + goal.priority) * 2.0

    return round(penalty, 4)


def _score_action(
    action_type: ActionType,
    agent: Agent,
    evaluation: Evaluation,
    now: datetime,
) -> float:
    score = 0.0

    # 1. Stimulus affinity
    for ss in evaluation.scored_stimuli:
        stimulus_key = (ss.stimulus.stimulus_type, action_type)
        if stimulus_key in _STIMULUS_ACTION:
            score += _STIMULUS_ACTION[stimulus_key] * ss.salience

    # 2. Goal alignment
    for goal in agent.active_goals():
        goal_key = (goal.goal_type, action_type)
        if goal_key in _GOAL_ACTION:
            score += _GOAL_ACTION[goal_key] * goal.priority

    # 3. Category-aware conflict penalty
    score -= _goal_conflict_penalty(agent, action_type)

    # 4. Trait drive
    for trait in agent.traits:
        trait_key = (trait.name, action_type)
        if trait_key in _TRAIT_ACTION:
            score += _TRAIT_ACTION[trait_key] * trait.value

    # 5. Memory pressure
    for mem, strength in agent.active_memories(now, limit=5):
        memory_key = (mem.memory_type, action_type)
        if memory_key in _MEMORY_ACTION:
            score += _MEMORY_ACTION[memory_key] * mem.emotional_weight * strength

        recall_boost = _RECALL_PRESSURE.get(mem.memory_type, 0.0)
        if recall_boost > 0:
            replay_factor = 1.0 + min(mem.replay_count, 5) * 0.15
            score += recall_boost * strength * replay_factor

    return round(score, 4)


# ---------------------------------------------------------------------------
# Decision
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Decision:
    """The output of decide() — a scored action ready to execute."""

    action: Action
    all_scores: dict[ActionType, float]  # for logging / transparency


def decide(
    agent: Agent,
    evaluation: Evaluation,
    *,
    noise: float = 0.0,
    rng: random.Random | None = None,
    now: datetime | None = None,
    available_actions: frozenset[ActionType] | None = None,
    priority_actions: tuple[ActionType, ...] = (),
) -> Decision:
    """
    Rule-based action selection. No AI.

    Args:
        agent:       The deciding agent (read-only).
        evaluation:  Scored stimuli from evaluate().
        noise:       Optional Gaussian noise std-dev for variety (default 0 = deterministic).
        rng:         Seeded Random instance. Only used when noise > 0.

    Returns:
        Decision containing the winning Action and all candidate scores.
    """
    _rng = rng or random.Random()
    now = now or datetime.now(UTC)

    scores: dict[ActionType, float] = {}
    for action_type in ActionType:
        base = _score_action(action_type, agent, evaluation, now)
        jitter = _rng.gauss(0, noise) if noise > 0 else 0.0
        scores[action_type] = round(base + jitter, 4)

    for action_type in priority_actions:
        if available_actions is not None and action_type not in available_actions:
            continue
        action = _build_action(action_type, agent, scores[action_type], evaluation)
        if action is not None:
            return Decision(action=action, all_scores=scores)

    # Sort deterministically: score DESC, then enum order for ties
    ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))

    # Build the winning Action
    for action_type, score in ranked:
        if available_actions is not None and action_type not in available_actions:
            continue
        action = _build_action(action_type, agent, score, evaluation)
        if action is not None:
            return Decision(action=action, all_scores=scores)

    # Absolute fallback — always safe
    return Decision(
        action=rest(agent.id, agent.sect_id),
        all_scores=scores,
    )


def _build_action(
    action_type: ActionType,
    agent: Agent,
    score: float,
    evaluation: Evaluation,
) -> Action | None:
    """
    Attempt to construct an Action.  Returns None if prerequisites are unmet.
    (e.g. CHALLENGE needs a rival; TRAIN needs a skill.)
    """
    match action_type:
        case ActionType.MEDITATE:
            return meditate(agent.id, agent.sect_id, score)

        case ActionType.TRAIN:
            skill_id = _best_skill_to_train(agent)
            if skill_id is None:
                return None
            return train(agent.id, agent.sect_id, skill_id, score)

        case ActionType.SEEK_BREAKTHROUGH:
            return seek_breakthrough(agent.id, agent.sect_id, score)

        case ActionType.FORGE_ALLIANCE:
            target = _best_ally_candidate(agent)
            if target is None:
                return None
            return forge_alliance(agent.id, agent.sect_id, target, score)

        case ActionType.REQUEST_RECORD_REVIEW:
            stimulus = next(
                (
                    item.stimulus
                    for item in evaluation.scored_stimuli
                    if item.stimulus.stimulus_type
                    == StimulusType.FOUNDING_RECORD_REVIEW_PENDING
                ),
                None,
            )
            if (
                stimulus is None
                or stimulus.source_id is None
                or stimulus.target_id is None
                or stimulus.related_event_id is None
            ):
                return None
            return request_record_review(
                agent.id,
                agent.sect_id,
                stimulus.target_id,
                stimulus.source_id,
                stimulus.related_event_id,
                score,
            )

        case ActionType.CHALLENGE:
            rival = _best_rival(agent)
            if rival is None:
                return None
            return challenge(agent.id, agent.sect_id, rival, score)

        case ActionType.REST:
            return rest(agent.id, agent.sect_id)

        case _:
            # MENTOR, BETRAY, UPGRADE_BUILDING, PATROL — stubs for future expansion
            return None
