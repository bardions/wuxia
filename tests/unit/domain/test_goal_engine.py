import uuid
from datetime import UTC, datetime

from wuxia.domain.agents.goal_engine import GoalEngine, GoalProgressContext
from wuxia.domain.agents.models import Agent, CultivationStage, Goal, GoalCategory, GoalType


def test_goal_engine_detects_mixed_category_conflicts() -> None:
    agent = Agent(
        id=uuid.uuid4(),
        sect_id=uuid.uuid4(),
        name="Yao Rong",
        cultivation_stage=CultivationStage.NASCENT_SOUL,
    )
    power_goal = Goal(
        id=uuid.uuid4(),
        goal_type=GoalType.SEIZE_POWER,
        goal_category=GoalCategory.POWER,
        priority=0.9,
        progress=0.3,
        completed=False,
    )
    wealth_goal = Goal(
        id=uuid.uuid4(),
        goal_type=GoalType.ACCUMULATE_QI,
        goal_category=GoalCategory.WEALTH,
        priority=0.7,
        progress=0.4,
        completed=False,
    )
    status_goal = Goal(
        id=uuid.uuid4(),
        goal_type=GoalType.LEAD_SECT,
        goal_category=GoalCategory.STATUS,
        priority=0.8,
        progress=0.2,
        completed=False,
    )
    growth_goal = Goal(
        id=uuid.uuid4(),
        goal_type=GoalType.LEARN_SKILL,
        goal_category=GoalCategory.PERSONAL_GROWTH,
        priority=0.9,
        progress=0.1,
        completed=False,
    )
    agent.add_goal(power_goal)
    agent.add_goal(wealth_goal)
    agent.add_goal(status_goal)
    agent.add_goal(growth_goal)

    engine = GoalEngine()
    assert engine._conflict_score(power_goal, wealth_goal) > 0.0
    assert engine._conflict_score(status_goal, growth_goal) > 0.0
    conflicts = engine.detect_conflicts(agent)
    assert any(conflict.severity > 0.0 for conflict in conflicts)


def test_short_term_goal_reaches_completion_and_writes_memory() -> None:
    agent = Agent(
        id=uuid.uuid4(),
        sect_id=uuid.uuid4(),
        name="Wei Xiu",
        cultivation_stage=CultivationStage.QI_CONDENSATION,
    )
    goal = Goal(
        id=uuid.uuid4(),
        goal_type=GoalType.LEARN_SKILL,
        priority=1.0,
        progress=0.0,
        completed=False,
    )
    agent.add_goal(goal)

    result = GoalEngine().advance_goal(
        agent,
        goal,
        context=GoalProgressContext(skill_mastery=0.9),
        now=datetime.now(UTC),
    )

    assert result.completed is True
    assert goal.progress >= 1.0
    assert any(m.memory_type.value == "promotion" for m in agent.memories)


def test_goal_engine_updates_long_term_progress_without_overwriting_resolution() -> None:
    agent = Agent(
        id=uuid.uuid4(),
        sect_id=uuid.uuid4(),
        name="Li Shen",
        cultivation_stage=CultivationStage.CORE_FORMATION,
    )
    goal = Goal(
        id=uuid.uuid4(),
        goal_type=GoalType.BECOME_STRONGEST_DISCIPLE,
        priority=1.0,
        progress=0.2,
        completed=False,
    )
    agent.add_goal(goal)

    result = GoalEngine().advance_goal(
        agent,
        goal,
        context=GoalProgressContext(rival_rank=0.55),
        now=datetime.now(UTC),
    )

    assert result.progress > 0.2
    assert result.completed is False


def test_goal_engine_evolves_category_goals_and_detects_conflict() -> None:
    agent = Agent(
        id=uuid.uuid4(),
        sect_id=uuid.uuid4(),
        name="Xue Fang",
        cultivation_stage=CultivationStage.NASCENT_SOUL,
    )
    power_goal = Goal(
        id=uuid.uuid4(),
        goal_type=GoalType.SEIZE_POWER,
        goal_category=GoalCategory.POWER,
        priority=0.8,
        progress=0.35,
        completed=False,
    )
    recognition_goal = Goal(
        id=uuid.uuid4(),
        goal_type=GoalType.BECOME_ELDER,
        goal_category=GoalCategory.RECOGNITION,
        priority=0.7,
        progress=0.4,
        completed=False,
    )
    agent.add_goal(power_goal)
    agent.add_goal(recognition_goal)

    result = GoalEngine().advance_goal(
        agent,
        power_goal,
        context=GoalProgressContext(
            power_progress=0.9, recognition_progress=0.6, conflict_tension=0.85
        ),
        now=datetime.now(UTC),
    )
    conflicts = GoalEngine().detect_conflicts(agent)

    assert result.progress > 0.35
    assert result.goal.priority >= 0.8
    assert isinstance(conflicts, list)
    assert any(conflict.conflict_type == "goal_conflict" for conflict in conflicts)
    assert any(conflict.severity > 0.0 for conflict in conflicts)


def test_goal_engine_reprioritizes_goals_for_knowledge_and_personal_growth() -> None:
    agent = Agent(
        id=uuid.uuid4(),
        sect_id=uuid.uuid4(),
        name="Chen Yu",
        cultivation_stage=CultivationStage.FOUNDATION,
    )
    growth_goal = Goal(
        id=uuid.uuid4(),
        goal_type=GoalType.LEARN_SKILL,
        goal_category=GoalCategory.PERSONAL_GROWTH,
        priority=0.5,
        progress=0.1,
        completed=False,
    )
    knowledge_goal = Goal(
        id=uuid.uuid4(),
        goal_type=GoalType.MASTER_SKILL,
        goal_category=GoalCategory.KNOWLEDGE,
        priority=0.4,
        progress=0.2,
        completed=False,
    )
    agent.add_goal(growth_goal)
    agent.add_goal(knowledge_goal)

    engine = GoalEngine()
    engine.advance_goal(
        agent,
        growth_goal,
        context=GoalProgressContext(personal_growth=0.9, knowledge_progress=0.6),
        now=datetime.now(UTC),
    )
    engine.advance_goal(
        agent,
        knowledge_goal,
        context=GoalProgressContext(personal_growth=0.2, knowledge_progress=0.95),
        now=datetime.now(UTC),
    )

    assert growth_goal.priority >= 0.5
    assert knowledge_goal.priority >= 0.4
    assert growth_goal.progress > 0.1 or knowledge_goal.progress > 0.2
