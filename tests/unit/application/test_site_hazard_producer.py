import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from wuxia.application.site_origin_producer import SiteOriginEventProducer
from wuxia.core.config import settings
from wuxia.infrastructure.database.orm.historical_sites import HistoricalSiteORM
from wuxia.infrastructure.database.orm.sects import SectORM


@pytest.mark.asyncio
@pytest.mark.parametrize("active", [True, False])
async def test_explicit_hazard_command_appends_stable_canonical_state(active, monkeypatch):
    sect_id, player_id, site_id = (uuid.uuid4() for _ in range(3))
    site = SimpleNamespace(
        id=site_id, origin_sect_id=sect_id, source_event_id=uuid.uuid4(),
        source_subject_id=uuid.uuid4(), region_id=uuid.uuid4(), visibility_scope="private",
    )
    appended = []

    class Session:
        async def get(self, model, _id):
            if model is HistoricalSiteORM:
                return site
            if model is SectORM:
                return SimpleNamespace(player_id=player_id)
            return SimpleNamespace(sect_id=sect_id)

        async def scalar(self, _query):
            return SimpleNamespace(sect_id=sect_id)

    class Store:
        async def append_many_in_session(self, session, events):
            appended.extend(events)

    monkeypatch.setattr(settings, "perception_detection_enabled", True)
    producer = SiteOriginEventProducer(Session())
    producer._event_store = Store()
    args = dict(
        actor_id=player_id, sect_id=sect_id, site_id=site_id,
        idempotency_key="passage-state-1", active=active,
        perception_difficulty=42, occurred_at=datetime.now(UTC),
    )
    first = await producer.record_site_hazard(**args)
    assert await producer.record_site_hazard(**args) == first
    event = appended[0]
    assert event.kind == "historical_site.hazard_recorded"
    assert event.meta.causation_id == site.source_event_id
    raw = event.payload["site_hazard_facts"]
    assert raw["active"] is active
    assert raw["perception_difficulty"] == 42
    assert raw["site_id"] == str(site_id)
    assert raw["subject_id"] == str(site.source_subject_id)


@pytest.mark.asyncio
async def test_hazard_command_is_default_gated_before_source_writes(monkeypatch):
    monkeypatch.setattr(settings, "perception_detection_enabled", False)
    producer = SiteOriginEventProducer(SimpleNamespace())
    with pytest.raises(ValueError, match="disabled"):
        await producer.record_site_hazard(
            actor_id=uuid.uuid4(), sect_id=uuid.uuid4(), site_id=uuid.uuid4(),
            idempotency_key="disabled", active=True, perception_difficulty=40,
            occurred_at=datetime.now(UTC),
        )
