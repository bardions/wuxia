from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from wuxia.api.public import get_event_consequences
from wuxia.core.api_errors import ApiError
from wuxia.domain.events.models import EventType


@pytest.mark.asyncio
async def test_exact_event_read_scopes_owner_and_returns_recorded_sources():
    event_id, sect_id, owner_id = uuid4(), uuid4(), uuid4()
    event = SimpleNamespace(
        id=event_id,
        sect_id=sect_id,
        event_type=EventType.TRAINING,
        severity=0.2,
        occurred_at=datetime.now(UTC),
        participants=[],
        story_id=None,
        context={"source_event_id": "not-a-uuid"},
    )
    session = AsyncMock()
    session.scalar.return_value = event
    empty = SimpleNamespace(all=lambda: [])
    session.scalars.return_value = empty
    session.execute.return_value = empty
    result = await get_event_consequences(
        event_id=event_id,
        session=session,
        principal=SimpleNamespace(player_id=owner_id),
    )
    owner_query = session.scalar.call_args.args[0]
    assert owner_id in owner_query.compile().params.values()
    assert event_id in owner_query.compile().params.values()
    assert "sects.player_id" in str(owner_query)
    assert result.event.id == event_id
    assert result.memories == []
    assert result.linked_events == []
    assert result.truncated is False
    for call in session.scalars.call_args_list:
        assert sect_id in call.args[0].compile().params.values()
    session.add.assert_not_called()
    session.commit.assert_not_called()


@pytest.mark.asyncio
async def test_missing_or_foreign_event_stops_before_reading_consequences():
    session = AsyncMock()
    session.scalar.return_value = None
    with pytest.raises(ApiError):
        await get_event_consequences(
            event_id=uuid4(),
            session=session,
            principal=SimpleNamespace(player_id=uuid4()),
        )
    session.scalars.assert_not_called()
    session.execute.assert_not_called()
