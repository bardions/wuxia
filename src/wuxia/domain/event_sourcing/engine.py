"""Event sourcing engine: append, publish, replay."""

from collections.abc import Sequence
from dataclasses import dataclass

from wuxia.domain.event_sourcing.events import EventKind, WorldEvent
from wuxia.domain.event_sourcing.handlers import IEventHandler
from wuxia.domain.event_sourcing.publisher import IEventPublisher, InProcessEventBus
from wuxia.domain.event_sourcing.store import IEventStore


@dataclass(frozen=True)
class AppendResult:
    event_id: str
    kind: EventKind
    published: bool


class EventSourcingEngine:
    """
    Coordinates event sourcing workflow.

    Write path:
      1) append event to durable store
      2) publish event to bus
      3) handlers update projections/side effects

    Replay path:
      1) read stream/global slice from store
      2) re-publish events to handlers deterministically
    """

    def __init__(
        self,
        event_store: IEventStore,
        publisher: IEventPublisher,
    ) -> None:
        self._store = event_store
        self._publisher = publisher

    async def append_and_publish(
        self,
        event: WorldEvent,
        *,
        expected_version: int | None = None,
    ) -> AppendResult:
        await self._store.append(event, expected_version=expected_version)
        await self._publisher.publish(event)
        return AppendResult(
            event_id=str(event.meta.event_id),
            kind=event.kind,
            published=True,
        )

    async def append_many_and_publish(
        self,
        events: list[WorldEvent],
        *,
        expected_version: int | None = None,
    ) -> list[AppendResult]:
        await self._store.append_many(events, expected_version=expected_version)
        await self._publisher.publish_many(events)
        return [
            AppendResult(event_id=str(e.meta.event_id), kind=e.kind, published=True) for e in events
        ]

    async def replay_stream(self, stream_id: str) -> int:
        events = await self._store.read_stream(stream_id)
        await self._publisher.publish_many(events)
        return len(events)

    async def replay_from_global_position(self, after_position: int = 0) -> int:
        events = await self._store.read_since_global_position(after_position)
        await self._publisher.publish_many(events)
        return len(events)


def register_handlers(bus: InProcessEventBus, handlers: Sequence[IEventHandler]) -> None:
    """Register typed handlers to the in-process bus."""
    for handler in handlers:
        bus.subscribe(handler.event_kind, handler.handle)
