"""
Evaluation layer — how an agent interprets its perception.

Takes raw stimuli + agent state → ranked, scored signals.
Pure functions; no I/O; no randomness.
"""
import math
import uuid
from dataclasses import dataclass
from datetime import datetime

from wuxia.domain.agents.models import Agent
from wuxia.domain.agents.perception import Perception, Stimulus, StimulusType


# ---------------------------------------------------------------------------
# Scored stimulus
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ScoredStimulus:
    """A stimulus with a salience score from this agent's perspective."""
    stimulus:  Stimulus
    salience:  float      # how much this agent cares, 0.0 → 1.0+


@dataclass(frozen=True)
class Evaluation:
    """
    The agent's scored interpretation of its perception.
    Produced by evaluate(); consumed by decide().
    """
    agent_id:          uuid.UUID
    scored_stimuli:    tuple[ScoredStimulus, ...]
    threat_level:      float   # 0.0 safe → 1.0 under immediate threat
    opportunity_level: float   # 0.0 nothing interesting → 1.0 high opportunity
    top_stimulus:      ScoredStimulus | None

    def salience_of(self, stimulus_type: StimulusType) -> float:
        """Return the highest salience for a given stimulus type, or 0.0."""
        scores = [
            ss.salience for ss in self.scored_stimuli
            if ss.stimulus.stimulus_type == stimulus_type
        ]
        return max(scores, default=0.0)


# ---------------------------------------------------------------------------
# Trait → stimulus salience modifiers
# Positive trait value amplifies positive stimuli; negative dampens.
# Keys: (trait_name, StimulusType)
# ---------------------------------------------------------------------------

_TRAIT_SALIENCE: dict[tuple[str, StimulusType], float] = {
    # Aggressive agents care more about rivals and threats
    ("aggression",   StimulusType.RIVAL_PRESENT):       2.0,
    ("aggression",   StimulusType.AGENT_THREATENED):    1.5,
    ("aggression",   StimulusType.RECENT_BETRAYAL):     1.8,
    # Ambitious agents care more about advancement opportunities
    ("ambition",     StimulusType.BREAKTHROUGH_READY):  2.5,
    ("ambition",     StimulusType.SECT_QI_ABUNDANT):    1.5,
    ("ambition",     StimulusType.SKILL_MASTERY_CLOSE): 1.8,
    # Loyal agents protect their allies hard
    ("loyalty",      StimulusType.AGENT_THREATENED):    2.5,
    ("loyalty",      StimulusType.RECENT_BETRAYAL):     2.0,
    # Cautious agents amplify danger signals
    ("caution",      StimulusType.SECT_QI_LOW):         2.0,
    ("caution",      StimulusType.RIVAL_PRESENT):       1.5,
    # Scholarly agents pursue mastery
    ("diligence",    StimulusType.SKILL_MASTERY_CLOSE): 2.0,
    ("diligence",    StimulusType.BUILDING_AVAILABLE):  1.5,
}


def _trait_multiplier(agent: Agent, stimulus_type: StimulusType) -> float:
    """Compute the combined trait multiplier for a stimulus type."""
    multiplier = 1.0
    for trait in agent.traits:
        key = (trait.name, stimulus_type)
        if key in _TRAIT_SALIENCE:
            # Positive trait value increases salience; negative decreases it
            multiplier += _TRAIT_SALIENCE[key] * trait.value
    return max(multiplier, 0.1)   # never fully suppress


def _goal_multiplier(agent: Agent, stimulus_type: StimulusType) -> float:
    """Active high-priority goals amplify relevant stimuli."""
    # Mapping: goal_type → which stimuli matter
    _GOAL_STIMULUS: dict[str, list[StimulusType]] = {
        "advance_cultivation": [StimulusType.BREAKTHROUGH_READY, StimulusType.SECT_QI_ABUNDANT],
        "master_skill":        [StimulusType.SKILL_MASTERY_CLOSE, StimulusType.BUILDING_AVAILABLE],
        "build_alliance":      [StimulusType.RECENT_ALLIANCE],
        "eliminate_rival":     [StimulusType.RIVAL_PRESENT],
        "accumulate_qi":       [StimulusType.SECT_QI_LOW, StimulusType.SECT_QI_ABUNDANT],
        "protect_disciple":    [StimulusType.AGENT_THREATENED],
        "seize_power":         [StimulusType.BREAKTHROUGH_READY, StimulusType.RIVAL_PRESENT],
    }
    bonus = 0.0
    for goal in agent.active_goals():
        relevant = _GOAL_STIMULUS.get(goal.goal_type, [])
        if stimulus_type in relevant:
            bonus += goal.priority * 0.5
    return 1.0 + bonus


def _memory_modifier(
    agent: Agent, stimulus_type: StimulusType, now: datetime
) -> float:
    """
    Recent high-strength memories shift how stimuli land.
    Uses strength-weighted scoring (importance × retention), not raw emotional weight.
    """
    _MEMORY_STIMULUS: dict[str, list[StimulusType]] = {
        "trauma":    [StimulusType.RIVAL_PRESENT, StimulusType.AGENT_THREATENED],
        "grudge":    [StimulusType.RIVAL_PRESENT, StimulusType.RECENT_BETRAYAL],
        "triumph":   [StimulusType.BREAKTHROUGH_READY, StimulusType.SECT_QI_ABUNDANT],
        "bond":      [StimulusType.AGENT_THREATENED, StimulusType.RECENT_ALLIANCE],
        "oath":      [StimulusType.GOAL_URGENT],
        "revelation":[StimulusType.BREAKTHROUGH_READY],
    }
    modifier = 0.0
    # Use strength-ranked memories, boosted for relevant types
    for mem, strength in agent.active_memories(now, limit=5):
        relevant = _MEMORY_STIMULUS.get(mem.memory_type, [])
        if stimulus_type in relevant:
            # strength already encodes decay; weight by emotional intensity too
            modifier += strength * abs(mem.emotional_weight) * 0.5
    return 1.0 + modifier


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def evaluate(
    agent: Agent,
    perception: Perception,
    *,
    now: datetime | None = None,
) -> Evaluation:
    """
    Transform raw stimuli into a scored evaluation.
    Pure function — no I/O, no randomness.
    """
    scored: list[ScoredStimulus] = []

    now = now or perception.tick_at
    for stimulus in perception.stimuli:
        st = stimulus.stimulus_type
        salience = (
            stimulus.intensity
            * _trait_multiplier(agent, st)
            * _goal_multiplier(agent, st)
            * _memory_modifier(agent, st, now)
        )
        scored.append(ScoredStimulus(stimulus=stimulus, salience=round(salience, 4)))

    scored.sort(key=lambda ss: ss.salience, reverse=True)

    threat_stimuli = {
        StimulusType.RIVAL_PRESENT,
        StimulusType.AGENT_THREATENED,
        StimulusType.RECENT_BETRAYAL,
        StimulusType.SECT_QI_LOW,
    }
    opportunity_stimuli = {
        StimulusType.BREAKTHROUGH_READY,
        StimulusType.SECT_QI_ABUNDANT,
        StimulusType.SKILL_MASTERY_CLOSE,
        StimulusType.RECENT_ALLIANCE,
        StimulusType.BUILDING_AVAILABLE,
        StimulusType.GOAL_URGENT,
    }

    threat = min(
        sum(ss.salience for ss in scored if ss.stimulus.stimulus_type in threat_stimuli), 1.0
    )
    opportunity = min(
        sum(ss.salience for ss in scored if ss.stimulus.stimulus_type in opportunity_stimuli), 1.0
    )

    return Evaluation(
        agent_id=agent.id,
        scored_stimuli=tuple(scored),
        threat_level=round(threat, 4),
        opportunity_level=round(opportunity, 4),
        top_stimulus=scored[0] if scored else None,
    )
