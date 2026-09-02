"""Event handler contracts and example projection state."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from wuxia.domain.event_sourcing.events import EventKind, WorldEvent


@dataclass(frozen=True)
class HandlerResult:
    """Outcome of a handler invocation."""
    handler_name: str
    handled: bool
    notes: str = ""


class IEventHandler(ABC):
    """Domain handler interface for world events."""

    @property
    @abstractmethod
    def event_kind(self) -> EventKind:
        ...

    @abstractmethod
    async def handle(self, event: WorldEvent) -> HandlerResult:
        ...


@dataclass
class ProjectionState:
    """
    Simple projection used in examples/tests.
    In production, projections would be persisted read models.
    """
    training_count: int = 0
    exploration_count: int = 0
    conflict_count: int = 0
    promotion_count: int = 0
    breakthrough_count: int = 0
    investigation_count: int = 0
    last_event_id: str | None = None
    by_actor: dict[str, int] = field(default_factory=dict)


class CountingProjectionHandler(IEventHandler):
    """Counts events by kind and actor."""

    def __init__(self, event_kind: EventKind, state: ProjectionState) -> None:
        self._kind = event_kind
        self._state = state

    @property
    def event_kind(self) -> EventKind:
        return self._kind

    async def handle(self, event: WorldEvent) -> HandlerResult:
        if event.kind != self._kind:
            return HandlerResult(self.__class__.__name__, handled=False)

        actor_key = str(event.meta.actor_id)
        self._state.by_actor[actor_key] = self._state.by_actor.get(actor_key, 0) + 1
        self._state.last_event_id = str(event.meta.event_id)

        if event.kind == EventKind.TRAINING:
            self._state.training_count += 1
        elif event.kind == EventKind.EXPLORATION:
            self._state.exploration_count += 1
        elif event.kind == EventKind.CONFLICT:
            self._state.conflict_count += 1
        elif event.kind == EventKind.PROMOTION:
            self._state.promotion_count += 1
        elif event.kind == EventKind.BREAKTHROUGH:
            self._state.breakthrough_count += 1
        elif event.kind == EventKind.INVESTIGATION:
            self._state.investigation_count += 1

        return HandlerResult(self.__class__.__name__, handled=True)
