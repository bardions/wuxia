"""
Agent simulation loop — perceive → evaluate → decide → act.

AgentSimulator orchestrates one tick for a single agent.
It is the only place in the domain that calls the infrastructure ports.

Usage (in application layer):

    simulator = AgentSimulator(perception_source, action_sink)
    result = await simulator.tick(agent)
"""
import logging
import random
import uuid
from dataclasses import dataclass, replace
from datetime import UTC, datetime

from wuxia.domain.agents.actions import Action, ActionResult, ActionType, rest
from wuxia.domain.agents.decision import Decision, decide
from wuxia.domain.agents.evaluation import Evaluation, evaluate
from wuxia.domain.agents.interfaces import IActionSink, IPerceptionSource
from wuxia.domain.agents.models import Agent
from wuxia.domain.agents.perception import Perception

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Tick result — full audit trail for one agent tick
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class TickResult:
    agent_id:   object   # uuid.UUID — kept as object to avoid circular import
    tick_at:    datetime
    perception: Perception
    evaluation: Evaluation
    decision:   Decision
    result:     ActionResult


# ---------------------------------------------------------------------------
# Simulator
# ---------------------------------------------------------------------------

class AgentSimulator:
    """
    Runs the four-phase simulation loop for one agent.

    Phase 1  perceive()  — ask IPerceptionSource for world state
    Phase 2  evaluate()  — score stimuli against agent's traits/goals/memories
    Phase 3  decide()    — select highest-scoring action (rule-based, no AI)
    Phase 4  act()       — emit action to IActionSink for persistence
    """

    def __init__(
        self,
        perception_source: IPerceptionSource,
        action_sink: IActionSink,
        *,
        noise: float = 0.05,
        rng: random.Random | None = None,
    ) -> None:
        self._perception_source = perception_source
        self._action_sink = action_sink
        self._noise = noise
        self._rng = rng

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def tick(
        self,
        agent: Agent,
        *,
        tick_at: datetime | None = None,
        action_id: uuid.UUID | None = None,
    ) -> TickResult:
        """Execute one full simulation tick for the given agent."""
        tick_at = tick_at or datetime.now(UTC)
        log.debug("tick start agent=%s", agent.id)

        perception = await self._perceive(agent)
        evaluation = self._evaluate(agent, perception, tick_at)
        decision   = self._decide(agent, evaluation, tick_at)
        if action_id is not None:
            decision = replace(
                decision,
                action=replace(decision.action, id=action_id, decided_at=tick_at),
            )
        result     = await self._act(agent, decision.action, strict=action_id is not None)

        log.info(
            "tick complete agent=%s action=%s score=%.3f qi_delta=%.2f",
            agent.name,
            decision.action.action_type,
            decision.action.score,
            result.qi_delta,
        )
        return TickResult(
            agent_id=agent.id,
            tick_at=tick_at,
            perception=perception,
            evaluation=evaluation,
            decision=decision,
            result=result,
        )

    # ------------------------------------------------------------------
    # Four phases — each isolated, each testable
    # ------------------------------------------------------------------

    async def _perceive(self, agent: Agent) -> Perception:
        """
        Phase 1 — Perceive.
        Collect observable world state for this agent.
        Failures are caught and logged; the agent falls back to empty perception.
        """
        try:
            return await self._perception_source.build_perception(
                str(agent.id), str(agent.sect_id)
            )
        except Exception:
            log.exception("perception failed for agent=%s", agent.id)
            raise

    def _evaluate(
        self, agent: Agent, perception: Perception, tick_at: datetime
    ) -> Evaluation:
        """
        Phase 2 — Evaluate.
        Score stimuli through the agent's traits, goals, and memories.
        Pure function; no I/O.
        """
        return evaluate(agent, perception, now=tick_at)

    def _decide(
        self, agent: Agent, evaluation: Evaluation, tick_at: datetime
    ) -> Decision:
        """
        Phase 3 — Decide.
        Select the highest-scoring action using rule-based scoring.
        No AI; deterministic (with optional noise for variety).
        """
        return decide(agent, evaluation, noise=self._noise, rng=self._rng, now=tick_at)

    async def _act(self, agent: Agent, action: Action, *, strict: bool = False) -> ActionResult:
        """
        Phase 4 — Act.
        Emit the decided action. On failure, falls back to recording REST.
        """
        try:
            return await self._action_sink.emit(action)
        except Exception:
            if strict:
                raise
            log.exception(
                "action emission failed agent=%s action=%s",
                agent.id, action.action_type,
            )
            fallback = rest(agent.id, agent.sect_id)
            return await self._action_sink.emit(fallback)
