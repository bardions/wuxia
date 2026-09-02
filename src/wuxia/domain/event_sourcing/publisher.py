"""Event publishing interfaces and in-process bus."""
from abc import ABC, abstractmethod
from collections import defaultdict

from wuxia.domain.event_sourcing.events import EventKind, WorldEvent


class IEventPublisher(ABC):
    """Publishes events to handlers/subscribers."""

    @abstractmethod
    async def publish(self, event: WorldEvent) -> None:
        ...

    @abstractmethod
    async def publish_many(self, events: list[WorldEvent]) -> None:
        ...


class InProcessEventBus(IEventPublisher):
    """Deterministic in-process pub/sub bus used by the simulation engine."""

    def __init__(self) -> None:
        self._subscribers: dict[EventKind, list] = defaultdict(list)

    def subscribe(self, kind: EventKind, handler) -> None:
        self._subscribers[kind].append(handler)

    async def publish(self, event: WorldEvent) -> None:
        handlers = self._subscribers.get(event.kind, [])
        for handler in handlers:
            await handler(event)

    async def publish_many(self, events: list[WorldEvent]) -> None:
        for event in events:
            await self.publish(event)
