"""
Perception layer — what an agent can observe at one simulation tick.

All types are frozen value objects: pure data, no behaviour.
Infrastructure fills these from the database; the domain reads them.
"""
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

from wuxia.domain.agents.models import CultivationStage, RelationshipType
from wuxia.domain.events.models import EventType
from wuxia.domain.sect.models import SectTier


# ---------------------------------------------------------------------------
# Stimulus types
# ---------------------------------------------------------------------------

class StimulusType(StrEnum):
    SECT_QI_LOW         = "sect_qi_low"          # Qi below safe threshold
    SECT_QI_ABUNDANT    = "sect_qi_abundant"      # Qi above breakthrough threshold
    AGENT_THREATENED    = "agent_threatened"      # ally in a recent conflict
    RIVAL_PRESENT       = "rival_present"         # enemy agent visible in sect
    BREAKTHROUGH_READY  = "breakthrough_ready"    # agent has enough Qi for next stage
    SKILL_MASTERY_CLOSE = "skill_mastery_close"   # a skill is near max level
    RECENT_BETRAYAL     = "recent_betrayal"       # betrayal event in recent history
    RECENT_ALLIANCE     = "recent_alliance"       # new alliance formed recently
    BUILDING_AVAILABLE  = "building_available"    # relevant building is active
    GOAL_URGENT         = "goal_urgent"           # a goal has priority > 0.8


# ---------------------------------------------------------------------------
# Snapshots (read-only views of other aggregates)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SectSnapshot:
    """Visible sect state — not the full aggregate."""
    sect_id:           uuid.UUID
    name:              str
    tier:              SectTier
    qi_current:        float
    qi_lifetime_total: float
    active_buildings:  frozenset[str]   # building names currently active


@dataclass(frozen=True)
class AgentSnapshot:
    """What one agent can observe about another."""
    agent_id:          uuid.UUID
    name:              str
    cultivation_stage: CultivationStage
    relationship_type: RelationshipType | None   # None = unknown / no relationship
    affinity:          float                     # 0.0 if unknown


@dataclass(frozen=True)
class EventSummary:
    """A condensed view of a recent sect event."""
    event_id:   uuid.UUID
    event_type: EventType
    severity:   float
    agent_ids:  frozenset[uuid.UUID]   # participants
    occurred_at: datetime


@dataclass(frozen=True)
class Stimulus:
    """
    A single, classified signal derived from the world state.
    The evaluation layer scores stimuli; agents never see raw snapshots.
    """
    stimulus_type: StimulusType
    source_id:     uuid.UUID | None   # which agent/event/building triggered this
    intensity:     float              # 0.0 weak → 1.0 overwhelming


# ---------------------------------------------------------------------------
# Perception bundle
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Perception:
    """
    Everything an agent can observe at one tick.
    Built by IPerceptionSource; consumed by the evaluation layer.
    """
    agent_id:       uuid.UUID
    sect:           SectSnapshot
    visible_agents: tuple[AgentSnapshot, ...]
    recent_events:  tuple[EventSummary, ...]
    stimuli:        tuple[Stimulus, ...]
    tick_at:        datetime

    def has_stimulus(self, stimulus_type: StimulusType) -> bool:
        return any(s.stimulus_type == stimulus_type for s in self.stimuli)

    def stimuli_of(self, stimulus_type: StimulusType) -> list[Stimulus]:
        return [s for s in self.stimuli if s.stimulus_type == stimulus_type]

    def strongest_stimulus(self) -> Stimulus | None:
        return max(self.stimuli, key=lambda s: s.intensity, default=None)
