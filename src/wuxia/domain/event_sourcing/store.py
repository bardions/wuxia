"""Event storage interfaces and in-memory implementation."""
from abc import ABC, abstractmethod
from collections import defaultdict

from wuxia.domain.event_sourcing.events import WorldEvent


class OptimisticConcurrencyError(Exception):
    """Raised when expected stream version does not match persisted stream version."""


class IdempotencyConflictError(Exception):
    """Raised when a duplicate event id has different event content."""


class IEventStore(ABC):
    """Append-only event store contract."""

    @abstractmethod
    async def append(self, event: WorldEvent, *, expected_version: int | None = None) -> None:
        ...

    @abstractmethod
    async def append_many(
        self,
        events: list[WorldEvent],
        *,
        expected_version: int | None = None,
    ) -> None:
        ...

    @abstractmethod
    async def read_stream(self, stream_id: str) -> list[WorldEvent]:
        ...

    @abstractmethod
    async def read_since_global_position(self, after_position: int) -> list[WorldEvent]:
        ...


class InMemoryEventStore(IEventStore):
    """Simple process-local event store for tests and local development."""

    def __init__(self) -> None:
        self._streams: dict[str, list[WorldEvent]] = defaultdict(list)
        self._global: list[WorldEvent] = []
        self._events_by_id: dict[str, WorldEvent] = {}

    async def append(self, event: WorldEvent, *, expected_version: int | None = None) -> None:
        await self.append_many([event], expected_version=expected_version)

    async def append_many(
        self,
        events: list[WorldEvent],
        *,
        expected_version: int | None = None,
    ) -> None:
        if not events:
            return

        first_stream = str(events[0].meta.stream_id)
        if any(str(event.meta.stream_id) != first_stream for event in events):
            raise ValueError("InMemoryEventStore append_many expects events from the same stream.")

        current_version = len(self._streams[first_stream])
        if expected_version is not None and current_version != expected_version:
            raise OptimisticConcurrencyError(
                f"Expected stream version {expected_version}, current version is {current_version}."
            )

        for event in events:
            event_id = str(event.meta.event_id)
            existing = self._events_by_id.get(event_id)
            if existing is not None:
                if existing != event:
                    raise IdempotencyConflictError(
                        f"Event id {event_id} already exists with different payload."
                    )
                continue
            self._events_by_id[event_id] = event
            self._streams[first_stream].append(event)
            self._global.append(event)

    async def read_stream(self, stream_id: str) -> list[WorldEvent]:
        return list(self._streams.get(stream_id, []))

    async def read_since_global_position(self, after_position: int) -> list[WorldEvent]:
        if after_position < 0:
            after_position = 0
        return list(self._global[after_position:])
