from __future__ import annotations

import uuid

import pytest

from wuxia.application.event_admin_service import EventAdminService


class _FakeEngine:
    def __init__(self) -> None:
        self.after_position: int | None = None

    async def replay_from_global_position(self, *, after_position: int) -> int:
        self.after_position = after_position
        return 7


class _FakeOutbox:
    async def requeue_dead_letter(self, *, outbox_id: uuid.UUID) -> bool:
        return True

    async def health_snapshot(self) -> dict[str, int]:
        return {
            "pending": 1,
            "processing": 2,
            "failed": 3,
            "dead_letter": 4,
            "published": 5,
        }


@pytest.mark.asyncio
async def test_event_admin_service_replays_from_requested_global_position() -> None:
    engine = _FakeEngine()
    service = EventAdminService(engine=engine, outbox=_FakeOutbox())

    replayed = await service.replay_from_global_position(after_position=12)

    assert replayed == 7
    assert engine.after_position == 12
