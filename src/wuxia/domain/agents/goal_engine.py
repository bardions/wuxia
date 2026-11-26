"""Goal progression rules for short-term and long-term agent objectives."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime

from wuxia.domain.agents.models import (
    Agent,
    Goal,
    GoalCategory,
    GoalType,
    Memory,
    MemoryType,
)


@dataclass(frozen=True)
class GoalProgressContext:
    skill_mastery: float = 0.0
    realm_progress: float = 0.0
    rival_rank: float = 0.0
    sect_rank: float = 0.0
    leadership_score: float = 0.0
    mentorship_score: float = 0.0
    power_progress: float = 0.0
    wealth_progress: float = 0.0
    knowledge_progress: float = 0.0
    recognition_progress: float = 0.0
    personal_growth: float = 0.0
    conflict_tension: float = 0.0


@dataclass(frozen=True)
class GoalConflict:
    goal_id: uuid.UUID
    goal_type: GoalType
    conflicting_goal_id: uuid.UUID
    conflicting_goal_type: GoalType
    conflict_type: str
    severity: float
    summary: str


@dataclass(frozen=True)
class GoalAdvanceResult:
    goal: Goal
    progress: float
    completed: bool


class GoalEngine:
    """Advance deterministic goal progress, evolve each goal over time, and detect conflicts."""

    def advance_goal(
        self,
        agent: Agent,
        goal: Goal,
        *,
        context: GoalProgressContext,
        now: datetime,
    ) -> GoalAdvanceResult:
        goal.goal_category = goal.goal_category or self._infer_category(goal.goal_type)
        delta = self._progress_for(goal.goal_type, context)
        goal.advance(delta)
        self._evolve_goal(goal, context, now)

        if goal.completed and goal.progress >= 1.0:
            self._materialize_completion_memory(agent, goal, now)

        return GoalAdvanceResult(goal=goal, progress=goal.progress, completed=goal.completed)

    def detect_conflicts(self, agent: Agent) -> list[GoalConflict]:
        conflicts: list[GoalConflict] = []
        active = [g for g in agent.active_goals() if g.goal_category is not None]
        for index, left in enumerate(active):
            for right in active[index + 1 :]:
                tension = self._conflict_score(left, right)
                if tension <= 0.0:
                    continue
                conflicts.append(
                    GoalConflict(
                        goal_id=left.id,
                        goal_type=left.goal_type,
                        conflicting_goal_id=right.id,
                        conflicting_goal_type=right.goal_type,
                        conflict_type="goal_conflict",
                        severity=round(tension, 4),
                        summary=(
                            f"{left.goal_type.value.replace('_', ' ')} conflicts with "
                            f"{right.goal_type.value.replace('_', ' ')}"
                        ),
                    )
                )
        return conflicts

    def _evolve_goal(self, goal: Goal, context: GoalProgressContext, now: datetime) -> None:
        urgency = self._urgency_for(goal.goal_type, context)
        goal.evolve(urgency=urgency, now=now)

    def _infer_category(self, goal_type: GoalType) -> GoalCategory:
        mapping: dict[GoalType, GoalCategory] = {
            GoalType.LEARN_SKILL: GoalCategory.PERSONAL_GROWTH,
            GoalType.REACH_REALM: GoalCategory.PERSONAL_GROWTH,
            GoalType.ADVANCE_CULTIVATION: GoalCategory.PERSONAL_GROWTH,
            GoalType.MASTER_SKILL: GoalCategory.KNOWLEDGE,
            GoalType.BECOME_ELDER: GoalCategory.RECOGNITION,
            GoalType.LEAD_SECT: GoalCategory.STATUS,
            GoalType.BECOME_STRONGEST_DISCIPLE: GoalCategory.POWER,
            GoalType.SEIZE_POWER: GoalCategory.POWER,
            GoalType.BUILD_ALLIANCE: GoalCategory.STATUS,
            GoalType.ACCUMULATE_QI: GoalCategory.WEALTH,
            GoalType.PROTECT_DISCIPLE: GoalCategory.PERSONAL_GROWTH,
            GoalType.ELIMINATE_RIVAL: GoalCategory.POWER,
        }
        return mapping.get(goal_type, GoalCategory.PERSONAL_GROWTH)

    def _progress_for(self, goal_type: GoalType, context: GoalProgressContext) -> float:
        match goal_type:
            case GoalType.LEARN_SKILL:
                mastery = max(
                    0.0,
                    min(
                        1.0,
                        context.skill_mastery
                        if context.skill_mastery > 0
                        else context.personal_growth,
                    ),
                )
                return 0.45 + mastery * 0.65
            case GoalType.REACH_REALM:
                realm = max(0.0, min(1.0, context.realm_progress))
                return 0.40 + realm * 0.70
            case GoalType.BECOME_ELDER:
                rank = max(
                    0.0,
                    min(
                        1.0,
                        context.sect_rank
                        if context.sect_rank > 0
                        else context.recognition_progress,
                    ),
                )
                return 0.30 + rank * 0.80
            case GoalType.LEAD_SECT:
                leadership = max(
                    0.0,
                    min(
                        1.0,
                        context.leadership_score
                        if context.leadership_score > 0
                        else context.recognition_progress,
                    ),
                )
                return 0.25 + leadership * 0.85
            case GoalType.BECOME_STRONGEST_DISCIPLE:
                rival = max(
                    0.0,
                    min(
                        1.0,
                        context.rival_rank if context.rival_rank > 0 else context.power_progress,
                    ),
                )
                return 0.20 + rival * 0.35
            case GoalType.MASTER_SKILL:
                knowledge = max(
                    0.0,
                    min(
                        1.0,
                        context.knowledge_progress
                        if context.knowledge_progress > 0
                        else context.skill_mastery,
                    ),
                )
                return 0.35 + knowledge * 0.75
            case GoalType.SEIZE_POWER:
                power = max(
                    0.0,
                    min(
                        1.0,
                        context.power_progress
                        if context.power_progress > 0
                        else context.rival_rank,
                    ),
                )
                return 0.25 + power * 0.35
            case GoalType.ACCUMULATE_QI:
                wealth = max(
                    0.0,
                    min(
                        1.0,
                        context.wealth_progress
                        if context.wealth_progress > 0
                        else context.personal_growth,
                    ),
                )
                return 0.30 + wealth * 0.80
            case GoalType.BUILD_ALLIANCE:
                social = max(
                    0.0,
                    min(
                        1.0,
                        context.mentorship_score
                        if context.mentorship_score > 0
                        else context.recognition_progress,
                    ),
                )
                return 0.25 + social * 0.80
            case GoalType.PROTECT_DISCIPLE:
                safety = max(
                    0.0,
                    min(
                        1.0,
                        context.mentorship_score
                        if context.mentorship_score > 0
                        else context.personal_growth,
                    ),
                )
                return 0.30 + safety * 0.75
            case GoalType.ELIMINATE_RIVAL:
                rival = max(
                    0.0,
                    min(
                        1.0,
                        context.rival_rank if context.rival_rank > 0 else context.power_progress,
                    ),
                )
                return 0.18 + rival * 0.38
            case _:
                return 0.20

    def _urgency_for(self, goal_type: GoalType, context: GoalProgressContext) -> float:
        match goal_type:
            case GoalType.LEARN_SKILL:
                return (
                    0.1
                    + max(
                        0.0,
                        context.personal_growth
                        if context.personal_growth > 0
                        else context.skill_mastery,
                    )
                    * 0.3
                )
            case GoalType.SEIZE_POWER | GoalType.ELIMINATE_RIVAL:
                return (
                    0.15
                    + max(
                        0.0,
                        context.conflict_tension
                        if context.conflict_tension > 0
                        else context.power_progress,
                    )
                    * 0.35
                )
            case GoalType.BECOME_ELDER | GoalType.LEAD_SECT:
                return (
                    0.1
                    + max(
                        0.0,
                        context.recognition_progress
                        if context.recognition_progress > 0
                        else context.sect_rank,
                    )
                    * 0.25
                )
            case GoalType.MASTER_SKILL:
                return (
                    0.1
                    + max(
                        0.0,
                        context.knowledge_progress
                        if context.knowledge_progress > 0
                        else context.skill_mastery,
                    )
                    * 0.25
                )
            case GoalType.ACCUMULATE_QI:
                return 0.05 + max(0.0, context.wealth_progress) * 0.2
            case _:
                return 0.05

    def _conflict_score(self, left: Goal, right: Goal) -> float:
        if left.goal_category == right.goal_category:
            if left.goal_category in {
                GoalCategory.POWER,
                GoalCategory.RECOGNITION,
                GoalCategory.STATUS,
            }:
                return 0.35
            return 0.20

        if left.goal_category is None or right.goal_category is None:
            return 0.0
        conflict_pairs = {
            (GoalCategory.POWER, GoalCategory.RECOGNITION): 0.8,
            (GoalCategory.POWER, GoalCategory.PERSONAL_GROWTH): 0.5,
            (GoalCategory.POWER, GoalCategory.KNOWLEDGE): 0.4,
            (GoalCategory.POWER, GoalCategory.WEALTH): 0.35,
            (GoalCategory.STATUS, GoalCategory.PERSONAL_GROWTH): 0.45,
            (GoalCategory.STATUS, GoalCategory.KNOWLEDGE): 0.32,
            (GoalCategory.RECOGNITION, GoalCategory.KNOWLEDGE): 0.42,
            (GoalCategory.WEALTH, GoalCategory.PERSONAL_GROWTH): 0.30,
            (GoalCategory.WEALTH, GoalCategory.RECOGNITION): 0.35,
        }
        key = (left.goal_category, right.goal_category)
        inverse = (right.goal_category, left.goal_category)
        return conflict_pairs.get(key) or conflict_pairs.get(inverse) or 0.0

    def _materialize_completion_memory(self, agent: Agent, goal: Goal, now: datetime) -> None:
        memory = Memory(
            id=goal.id,
            memory_type=MemoryType.PROMOTION,
            summary=f"Goal completed: {goal.goal_type.value.replace('_', ' ')}",
            importance=0.75,
            emotional_weight=0.9,
            created_at=now,
            event_id=None,
            replay_count=0,
            last_recalled_at=now,
        )
        agent.remember(memory)
