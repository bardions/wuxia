from datetime import UTC, datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from wuxia.api.schemas import EventRead
from wuxia.domain.events.models import EventType


@pytest.mark.parametrize(
    "stored",
    [
        datetime(2026, 12, 9, 8, 0),
        datetime(2026, 12, 9, 8, 0, tzinfo=UTC),
        datetime(2026, 12, 9, 10, 0, tzinfo=timezone(timedelta(hours=2))),
    ],
)
def test_event_read_serializes_an_explicit_utc_instant_without_mutating_source(stored):
    event = SimpleNamespace(
        id=uuid4(),
        sect_id=uuid4(),
        event_type=EventType.DISCOVERY,
        severity=0.2,
        context={"research_focus": "archive_records"},
        occurred_at=stored,
        participants=[],
    )

    result = EventRead.model_validate(event)

    assert result.occurred_at == datetime(2026, 12, 9, 8, 0, tzinfo=UTC)
    assert result.model_dump(mode="json")["occurred_at"] == "2026-12-09T08:00:00Z"
    assert result.context == event.context
    assert event.occurred_at is stored
