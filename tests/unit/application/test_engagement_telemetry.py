from __future__ import annotations

import uuid
from types import SimpleNamespace

from wuxia.application.engagement_telemetry import record_engagement_event
from wuxia.infrastructure.database.orm.player_engagement_events import PlayerEngagementEventORM


class _Session:
    def __init__(self) -> None:
        self.added: list[object] = []

    def add(self, item: object) -> None:
        self.added.append(item)


def test_engagement_event_is_opt_in(monkeypatch) -> None:
    session = _Session()
    monkeypatch.setattr("wuxia.application.engagement_telemetry.settings.enable_server_telemetry", False)

    record_engagement_event(
        session=session,  # type: ignore[arg-type]
        player_id=uuid.uuid4(),
        sect_id=None,
        event_type="registration_completed",
    )

    assert session.added == []


def test_engagement_event_stores_only_supplied_aggregate_metadata(monkeypatch) -> None:
    session = _Session()
    player_id, sect_id = uuid.uuid4(), uuid.uuid4()
    monkeypatch.setattr("wuxia.application.engagement_telemetry.settings.enable_server_telemetry", True)

    record_engagement_event(
        session=session,  # type: ignore[arg-type]
        player_id=player_id,
        sect_id=sect_id,
        event_type="historical_sites_viewed",
        metadata={"site_count": 2},
    )

    (event,) = session.added
    assert isinstance(event, PlayerEngagementEventORM)
    assert event.player_id == player_id
    assert event.sect_id == sect_id
    assert event.event_type == "historical_sites_viewed"
    assert event.payload == {"site_count": 2}
