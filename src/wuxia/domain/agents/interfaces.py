"""
Agent simulation interfaces.

These are the ports (hexagonal architecture) that separate the
pure domain simulation loop from infrastructure I/O.

The domain depends on these abstractions.
Infrastructure implements them.
"""

from abc import ABC, abstractmethod

from wuxia.domain.agents.actions import Action, ActionResult
from wuxia.domain.agents.perception import Perception


class IPerceptionSource(ABC):
    """
    Provides the world-state snapshot an agent needs before deciding.
    Implemented by the infrastructure layer (async DB reads).
    """

    @abstractmethod
    async def build_perception(self, agent_id: str, sect_id: str) -> Perception:
        """
        Gather all observable stimuli for one agent at the current tick.
        Must not raise — return an empty Perception on failure.
        """
        ...


class IActionSink(ABC):
    """
    Receives the Action an agent decided to take and records it as an Event.
    Implemented by the infrastructure layer (async DB writes).
    """

    @abstractmethod
    async def emit(self, action: Action) -> ActionResult:
        """
        Persist the action as an Event and return its outcome.
        Must be idempotent — repeated calls with the same action.id are safe.
        """
        ...
