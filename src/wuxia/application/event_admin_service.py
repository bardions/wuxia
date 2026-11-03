"""Operational services for event-store replay and outbox administration."""

from __future__ import annotations

import uuid

from wuxia.domain.event_sourcing.engine import EventSourcingEngine
from wuxia.infrastructure.event_sourcing.outbox import EventOutbox


class EventAdminService:
    def __init__(self, *, engine: EventSourcingEngine, outbox: EventOutbox) -> None:
        self._engine = engine
        self._outbox = outbox

    async def replay_from_global_position(self, *, after_position: int) -> int:
        return await self._engine.replay_from_global_position(after_position=after_position)

    async def requeue_dead_letter(self, *, outbox_id: uuid.UUID) -> bool:
        return await self._outbox.requeue_dead_letter(outbox_id=outbox_id)

    async def outbox_health(self) -> dict[str, int]:
        return await self._outbox.health_snapshot()
