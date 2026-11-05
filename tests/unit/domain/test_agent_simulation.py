"""
Unit tests for the agent simulation loop.

All tests are pure domain — no database, no I/O, no mocks beyond
the two infrastructure ports (IPerceptionSource, IActionSink).
"""

import random
import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest

from wuxia.domain.agents.actions import Action, ActionResult, ActionType
from wuxia.domain.agents.decision import decide
from wuxia.domain.agents.evaluation import evaluate
from wuxia.domain.agents.interfaces import IActionSink, IPerceptionSource
from wuxia.domain.agents.models import (
    Agent,
    AgentSkill,
    CultivationStage,
    Goal,
    GoalCategory,
    GoalType,
    Memory,
    MemoryType,
    Relationship,
    RelationshipType,
    SkillCategory,
    Trait,
)
from wuxia.domain.agents.perception import (
    Perception,
    SectSnapshot,
    Stimulus,
    StimulusType,
)
from wuxia.domain.agents.simulation import AgentSimulator
from wuxia.domain.sect.models import SectTier

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


def _agent(
    traits: list[Trait] | None = None,
    goals: list[Goal] | None = None,
    relationships: list[Relationship] | None = None,
    skills: list[AgentSkill] | None = None,
    memories: list[Memory] | None = None,
) -> Agent:
    return Agent(
        id=uuid.uuid4(),
        sect_id=uuid.uuid4(),
        name="Wei Xiu",
        cultivation_stage=CultivationStage.QI_CONDENSATION,
        traits=traits or [],
        goals=goals or [],
        relationships=relationships or [],
        skills=skills or [],
        memories=memories or [],
    )


def _perception(agent: Agent, stimuli: list[Stimulus]) -> Perception:
    return Perception(
        agent_id=agent.id,
        sect=SectSnapshot(
            sect_id=agent.sect_id,
            name="Iron Fist Sect",
            tier=SectTier.MORTAL,
            qi_current=500.0,
            qi_lifetime_total=5000.0,
            active_buildings=frozenset(["training_hall"]),
        ),
        visible_agents=(),
        recent_events=(),
        stimuli=tuple(stimuli),
        tick_at=datetime.now(UTC),
    )


def _skill(name: str = "Iron Fist") -> AgentSkill:
    return AgentSkill(
        id=uuid.uuid4(),
        skill_id=uuid.uuid4(),
        skill_name=name,
        category=SkillCategory.COMBAT,
        level=1,
        xp=0,
        acquired_at=datetime.now(UTC),
    )


# ---------------------------------------------------------------------------
# evaluate() — phase 2
# ---------------------------------------------------------------------------


class TestEvaluate:
    def test_empty_stimuli_produces_zero_levels(self):
        agent = _agent()
        perception = _perception(agent, [])
        ev = evaluate(agent, perception)
        assert ev.threat_level == 0.0
        assert ev.opportunity_level == 0.0
        assert ev.top_stimulus is None

    def test_rival_present_raises_threat(self):
        agent = _agent(traits=[Trait("aggression", 0.8)])
        stimuli = [Stimulus(StimulusType.RIVAL_PRESENT, uuid.uuid4(), 0.9)]
        ev = evaluate(agent, _perception(agent, stimuli))
        assert ev.threat_level > 0.0

    def test_aggressive_trait_amplifies_rival_stimulus(self):
        base_agent = _agent()
        aggressive_agent = _agent(traits=[Trait("aggression", 1.0)])
        stimuli = [Stimulus(StimulusType.RIVAL_PRESENT, uuid.uuid4(), 0.5)]

        base_ev = evaluate(base_agent, _perception(base_agent, stimuli))
        aggr_ev = evaluate(aggressive_agent, _perception(aggressive_agent, stimuli))

        assert aggr_ev.salience_of(StimulusType.RIVAL_PRESENT) > base_ev.salience_of(
            StimulusType.RIVAL_PRESENT
        )

    def test_ambition_goal_amplifies_breakthrough_stimulus(self):
        goal = Goal(id=uuid.uuid4(), goal_type=GoalType.ADVANCE_CULTIVATION, priority=1.0)
        agent = _agent(goals=[goal])
        stimuli = [Stimulus(StimulusType.BREAKTHROUGH_READY, None, 0.7)]

        ev = evaluate(agent, _perception(agent, stimuli))
        assert ev.salience_of(StimulusType.BREAKTHROUGH_READY) > 0.7  # goal amplified it

    def test_grudge_memory_amplifies_rival_stimulus(self):
        grudge = Memory(
            id=uuid.uuid4(),
            memory_type=MemoryType.GRUDGE,
            summary="He betrayed my master.",
            importance=0.8,
            emotional_weight=-0.9,
            created_at=datetime.now(UTC),
        )
        agent = _agent(memories=[grudge])
        stimuli = [Stimulus(StimulusType.RIVAL_PRESENT, uuid.uuid4(), 0.5)]

        ev = evaluate(agent, _perception(agent, stimuli))
        # grudge with negative weight on RIVAL_PRESENT should increase salience
        assert ev.threat_level > 0.0


# ---------------------------------------------------------------------------
# decide() — phase 3
# ---------------------------------------------------------------------------


class TestDecide:
    def test_pending_record_review_takes_priority_as_typed_action(self):
        agent = _agent()
        root_event_id = uuid.uuid4()
        response_event_id = uuid.uuid4()
        elder_id = uuid.uuid4()
        stimulus = Stimulus(
            StimulusType.FOUNDING_RECORD_REVIEW_PENDING,
            root_event_id,
            1.0,
            target_id=elder_id,
            related_event_id=response_event_id,
        )
        evaluation = evaluate(agent, _perception(agent, [stimulus]))

        decision = decide(
            agent,
            evaluation,
            available_actions=frozenset({ActionType.MEDITATE, ActionType.REQUEST_RECORD_REVIEW}),
            priority_actions=(ActionType.REQUEST_RECORD_REVIEW,),
        )

        assert decision.action.action_type == ActionType.REQUEST_RECORD_REVIEW
        assert decision.action.target_id == elder_id
        assert decision.action.parameters == {
            "root_event_id": str(root_event_id),
            "defer_response_event_id": str(response_event_id),
        }

    def test_pending_record_review_without_typed_source_cannot_be_built(self):
        agent = _agent()
        stimulus = Stimulus(StimulusType.FOUNDING_RECORD_REVIEW_PENDING, None, 1.0)
        evaluation = evaluate(agent, _perception(agent, [stimulus]))

        decision = decide(
            agent,
            evaluation,
            available_actions=frozenset({ActionType.REQUEST_RECORD_REVIEW, ActionType.REST}),
            priority_actions=(ActionType.REQUEST_RECORD_REVIEW,),
        )

        assert decision.action.action_type == ActionType.REST

    def test_breakthrough_stimulus_drives_breakthrough_action(self):
        goal = Goal(id=uuid.uuid4(), goal_type=GoalType.ADVANCE_CULTIVATION, priority=1.0)
        agent = _agent(
            traits=[Trait("ambition", 1.0)],
            goals=[goal],
        )
        stimuli = [Stimulus(StimulusType.BREAKTHROUGH_READY, None, 1.0)]
        ev = evaluate(agent, _perception(agent, stimuli))
        decision = decide(agent, ev, noise=0.0)
        assert decision.action.action_type == ActionType.SEEK_BREAKTHROUGH

    def test_rival_present_drives_challenge_action(self):
        rival_id = uuid.uuid4()
        rel = Relationship(
            id=uuid.uuid4(),
            target_agent_id=rival_id,
            relationship_type=RelationshipType.ENEMY,
            score=-80,
            previous_type=RelationshipType.RIVAL,
            last_event_id=None,
            updated_at=datetime.now(UTC),
        )
        goal = Goal(id=uuid.uuid4(), goal_type=GoalType.ELIMINATE_RIVAL, priority=1.0)
        agent = _agent(
            traits=[Trait("aggression", 1.0)],
            goals=[goal],
            relationships=[rel],
        )
        stimuli = [Stimulus(StimulusType.RIVAL_PRESENT, rival_id, 1.0)]
        ev = evaluate(agent, _perception(agent, stimuli))
        decision = decide(agent, ev, noise=0.0)
        assert decision.action.action_type == ActionType.CHALLENGE
        assert decision.action.target_id == rival_id

    def test_train_action_targets_best_skill(self):
        skill = _skill("Iron Fist")
        goal = Goal(id=uuid.uuid4(), goal_type=GoalType.MASTER_SKILL, priority=1.0)
        agent = _agent(
            traits=[Trait("diligence", 1.0)],
            goals=[goal],
            skills=[skill],
        )
        stimuli = [Stimulus(StimulusType.SKILL_MASTERY_CLOSE, skill.skill_id, 0.9)]
        ev = evaluate(agent, _perception(agent, stimuli))
        decision = decide(agent, ev, noise=0.0)
        assert decision.action.action_type == ActionType.TRAIN
        assert decision.action.target_id == skill.skill_id

    def test_high_severity_goal_conflict_changes_action_choice(self):
        skill = _skill("Iron Fist")

        base_agent = _agent(
            traits=[Trait("ambition", 1.0)],
            goals=[
                Goal(
                    id=uuid.uuid4(),
                    goal_type=GoalType.SEIZE_POWER,
                    goal_category=GoalCategory.POWER,
                    priority=1.0,
                    progress=0.2,
                    completed=False,
                )
            ],
            skills=[skill],
        )
        conflicted_agent = _agent(
            traits=[Trait("ambition", 1.0), Trait("diligence", 1.0)],
            goals=[
                Goal(
                    id=uuid.uuid4(),
                    goal_type=GoalType.SEIZE_POWER,
                    goal_category=GoalCategory.POWER,
                    priority=1.0,
                    progress=0.2,
                    completed=False,
                ),
                Goal(
                    id=uuid.uuid4(),
                    goal_type=GoalType.BECOME_ELDER,
                    goal_category=GoalCategory.RECOGNITION,
                    priority=0.95,
                    progress=0.3,
                    completed=False,
                ),
                Goal(
                    id=uuid.uuid4(),
                    goal_type=GoalType.MASTER_SKILL,
                    goal_category=GoalCategory.KNOWLEDGE,
                    priority=1.0,
                    progress=0.4,
                    completed=False,
                ),
            ],
            skills=[skill],
        )

        base_stimuli = [
            Stimulus(StimulusType.BREAKTHROUGH_READY, None, 1.0),
        ]
        conflicted_stimuli = [
            Stimulus(StimulusType.BREAKTHROUGH_READY, None, 1.0),
            Stimulus(StimulusType.SKILL_MASTERY_CLOSE, skill.skill_id, 1.0),
        ]

        base_ev = evaluate(base_agent, _perception(base_agent, base_stimuli))
        conflicted_ev = evaluate(
            conflicted_agent, _perception(conflicted_agent, conflicted_stimuli)
        )

        base_decision = decide(base_agent, base_ev, noise=0.0)
        conflicted_decision = decide(conflicted_agent, conflicted_ev, noise=0.0)

        assert base_decision.action.action_type == ActionType.SEEK_BREAKTHROUGH
        assert conflicted_decision.action.action_type != ActionType.SEEK_BREAKTHROUGH
        assert conflicted_decision.action.action_type == ActionType.TRAIN

    def test_no_stimuli_no_goals_returns_safe_action(self):
        agent = _agent()
        ev = evaluate(agent, _perception(agent, []))
        decision = decide(agent, ev, noise=0.0)
        # With no stimuli and no goals, any non-harmful action is acceptable
        assert decision.action.action_type in (ActionType.MEDITATE, ActionType.REST)

    def test_all_scores_present_in_decision(self):
        agent = _agent()
        ev = evaluate(agent, _perception(agent, []))
        decision = decide(agent, ev, noise=0.0)
        assert set(decision.all_scores.keys()) == set(ActionType)

    def test_noise_produces_varied_results(self):
        """With high noise, the same agent produces different decisions over runs."""
        goal = Goal(id=uuid.uuid4(), goal_type=GoalType.ACCUMULATE_QI, priority=0.5)
        agent = _agent(goals=[goal])
        stimuli = [
            Stimulus(StimulusType.SECT_QI_LOW, None, 0.5),
            Stimulus(StimulusType.SKILL_MASTERY_CLOSE, None, 0.5),
        ]
        ev = evaluate(agent, _perception(agent, stimuli))

        actions = set()
        rng = random.Random(42)
        for _ in range(20):
            d = decide(agent, ev, noise=2.0, rng=rng)
            actions.add(d.action.action_type)

        assert len(actions) > 1  # noise should produce variety


# ---------------------------------------------------------------------------
# AgentSimulator — full loop
# ---------------------------------------------------------------------------


class TestAgentSimulator:
    @pytest.mark.asyncio
    async def test_run_owned_identity_time_and_rng_are_reproducible(self):
        agent = _agent()
        tick_at = datetime(2026, 10, 19, tzinfo=UTC)
        action_id = uuid.uuid5(agent.id, "daily-action")
        source = AsyncMock(spec=IPerceptionSource)
        source.build_perception.return_value = self._make_perception(agent)
        actions = []
        for _attempt in range(2):
            sink = AsyncMock(spec=IActionSink)
            sink.emit.return_value = ActionResult(
                action_id=action_id, event_id=action_id, success=True
            )
            result = await AgentSimulator(source, sink, rng=random.Random(71)).tick(
                agent,
                tick_at=tick_at,
                action_id=action_id,
            )
            assert result.tick_at == tick_at
            assert result.decision.action.decided_at == tick_at
            assert result.decision.action.id == action_id
            actions.append(result.decision)
        assert actions[0] == actions[1]

    @pytest.mark.asyncio
    async def test_run_owned_tick_does_not_mask_a_persistence_failure(self):
        agent = _agent()
        source = AsyncMock(spec=IPerceptionSource)
        source.build_perception.return_value = self._make_perception(agent)
        sink = AsyncMock(spec=IActionSink)
        sink.emit.side_effect = RuntimeError("partial write")
        with pytest.raises(RuntimeError, match="partial write"):
            await AgentSimulator(source, sink, noise=0).tick(
                agent,
                tick_at=datetime(2026, 10, 19, tzinfo=UTC),
                action_id=uuid.uuid4(),
            )
        sink.emit.assert_awaited_once()

    def _make_perception(self, agent: Agent) -> Perception:
        return _perception(agent, [Stimulus(StimulusType.SECT_QI_LOW, None, 0.8)])

    @pytest.mark.asyncio
    async def test_tick_returns_result(self):
        agent = _agent(traits=[Trait("diligence", 0.5)])

        mock_source = AsyncMock(spec=IPerceptionSource)
        mock_source.build_perception.return_value = self._make_perception(agent)

        mock_sink = AsyncMock(spec=IActionSink)
        mock_sink.emit.return_value = ActionResult(
            action_id=uuid.uuid4(),
            event_id=uuid.uuid4(),
            success=True,
            qi_delta=10.0,
        )

        simulator = AgentSimulator(mock_source, mock_sink, noise=0.0)
        result = await simulator.tick(agent)

        assert result.agent_id == agent.id
        assert result.result.success is True
        assert result.decision.action.action_type is not None

    @pytest.mark.asyncio
    async def test_tick_falls_back_to_rest_on_sink_failure(self):
        agent = _agent()

        mock_source = AsyncMock(spec=IPerceptionSource)
        mock_source.build_perception.return_value = self._make_perception(agent)

        call_count = 0

        async def emit_side_effect(action: Action) -> ActionResult:
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise RuntimeError("DB unavailable")
            return ActionResult(
                action_id=action.id,
                event_id=uuid.uuid4(),
                success=True,
                qi_delta=0.0,
            )

        mock_sink = AsyncMock(spec=IActionSink)
        mock_sink.emit.side_effect = emit_side_effect

        simulator = AgentSimulator(mock_source, mock_sink, noise=0.0)
        result = await simulator.tick(agent)

        assert result.result.success is True
        assert call_count == 2  # first call failed; second was REST fallback

    @pytest.mark.asyncio
    async def test_perception_source_called_with_correct_ids(self):
        agent = _agent()

        mock_source = AsyncMock(spec=IPerceptionSource)
        mock_source.build_perception.return_value = self._make_perception(agent)

        mock_sink = AsyncMock(spec=IActionSink)
        mock_sink.emit.return_value = ActionResult(
            action_id=uuid.uuid4(), event_id=uuid.uuid4(), success=True
        )

        simulator = AgentSimulator(mock_source, mock_sink, noise=0.0)
        await simulator.tick(agent)

        mock_source.build_perception.assert_awaited_once_with(str(agent.id), str(agent.sect_id))
