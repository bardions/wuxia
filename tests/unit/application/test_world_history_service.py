from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from types import SimpleNamespace

import pytest

from wuxia.application.world_history_service import WorldHistoryService
from wuxia.domain.event_sourcing.events import ArchiveDestroyedEvent, WorldDisasterOccurredEvent
from wuxia.domain.events.models import EventType
from wuxia.domain.sites.source_predicates import (
    DestructionLevel,
    KnowledgeLossProfile,
    SiteArtifactProfile,
    SiteDangerTier,
    SiteResolutionProfile,
    VisibilityScope,
)
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.world_events import WorldEventORM


class _Session:
    def __init__(self, sect, source, projection, person_id):
        self.sect = sect
        self.source = source
        self.projection = projection
        self.person_id = person_id

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None

    async def get(self, _model, sect_id):
        if _model is EventORM and sect_id == self.projection.id:
            return self.projection
        return self.sect if self.sect and self.sect.id == sect_id else None

    async def scalar(self, query):
        model = query.column_descriptions[0]["entity"]
        if model is DailySimulationRunORM:
            return date(2026, 10, 13)
        if model is WorldEventORM:
            source_event_id = query._where_criteria[0].right.value
            return self.source if source_event_id == self.source.event_id else None
        if model is EventParticipantORM or model is AgentORM:
            return self.person_id
        return None


class _EventStore:
    def __init__(self):
        self.calls = []

    async def append_many(self, events, *, expected_version=None):
        self.calls.append((events, expected_version))


def _service(player_id: uuid.UUID):
    sect_id = uuid.UUID(int=2)
    archive_id = uuid.UUID(int=3)
    record_id = uuid.UUID(int=6)
    record_source_event_id = uuid.UUID(int=8)
    person_id = uuid.UUID(int=10)
    source_payload = {
        "archive_record": {
            "archive_id": str(archive_id),
            "record_id": str(record_id),
        }
    }
    source = SimpleNamespace(
        event_id=record_source_event_id,
        sect_id=sect_id,
        kind=EventType.DISCOVERY.value,
        actor_id=person_id,
        simulation_date=date(2026, 10, 12),
        payload=source_payload,
    )
    projection = EventORM(
        id=record_source_event_id,
        sect_id=sect_id,
        event_type=EventType.DISCOVERY,
        simulation_date=date(2026, 10, 12),
        context=source_payload,
    )
    store = _EventStore()
    service = WorldHistoryService(
        lambda: _Session(
            SimpleNamespace(id=sect_id, player_id=player_id),
            source,
            projection,
            person_id,
        ),
        store,  # type: ignore[arg-type]
    )
    args = dict(
        actor_id=player_id,
        sect_id=sect_id,
        idempotency_key="fire-001",
        archive_id=archive_id,
        region_id=uuid.UUID(int=4),
        site_id=uuid.UUID(int=5),
        occurred_at=datetime(2026, 10, 13, tzinfo=UTC),
        simulation_date=date(2026, 10, 13),
        destruction_level=DestructionLevel.PARTIAL,
        records_lost=4,
        records_recovered=1,
        knowledge_loss_profile=KnowledgeLossProfile(
            discoveries_lost=(record_id,),
            fragments_survived=(uuid.UUID(int=7),),
            certainty=0.72,
        ),
        record_source_event_id=record_source_event_id,
    )
    return service, store, args


@pytest.mark.asyncio
async def test_archive_fire_appends_two_causally_linked_outbox_events():
    player_id = uuid.UUID(int=1)
    service, store, args = _service(player_id)
    result = await service.record_archive_fire(**args)

    assert len(store.calls) == 1
    events, expected_version = store.calls[0]
    assert expected_version is None
    assert len(events) == 2
    disaster_event, impact_event = events
    assert isinstance(disaster_event, WorldDisasterOccurredEvent)
    assert isinstance(impact_event, ArchiveDestroyedEvent)
    assert result.disaster_event_id == disaster_event.meta.event_id
    assert result.impact_event_id == impact_event.meta.event_id
    assert disaster_event.meta.simulation_date == date(2026, 10, 13)
    assert impact_event.meta.simulation_date == date(2026, 10, 13)
    assert impact_event.meta.causation_id == disaster_event.meta.event_id
    assert impact_event.payload["disaster"]["impact_state"] == "committed"
    assert (
        impact_event.payload["disaster"]["record_source_event_id"]
        == str(args["record_source_event_id"])
    )
    assert impact_event.payload["disaster"]["record_person_id"] == str(uuid.UUID(int=10))
    assert impact_event.payload["archive_impact"]["record_id"] == str(uuid.UUID(int=6))
    assert impact_event.payload["sect_id"] == str(args["sect_id"])


@pytest.mark.asyncio
async def test_same_idempotency_key_produces_identical_event_ids_and_payloads():
    service, store, args = _service(uuid.UUID(int=1))
    first = await service.record_archive_fire(**args)
    second = await service.record_archive_fire(**args)

    assert first == second
    first_events = store.calls[0][0]
    second_events = store.calls[1][0]
    assert [event.meta.event_id for event in first_events] == [
        event.meta.event_id for event in second_events
    ]
    assert [event.payload for event in first_events] == [event.payload for event in second_events]


@pytest.mark.asyncio
async def test_actor_must_own_sect():
    service, store, args = _service(uuid.UUID(int=1))
    args["actor_id"] = uuid.UUID(int=99)
    with pytest.raises(PermissionError):
        await service.record_archive_fire(**args)
    assert store.calls == []


@pytest.mark.asyncio
async def test_public_visibility_requires_explicit_exposure():
    service, store, args = _service(uuid.UUID(int=1))
    args["visibility_scope"] = VisibilityScope.REGIONAL
    with pytest.raises(ValueError, match="explicit public exposure"):
        await service.record_archive_fire(**args)
    assert store.calls == []


@pytest.mark.asyncio
async def test_invalid_impact_is_rejected_before_append():
    service, store, args = _service(uuid.UUID(int=1))
    args["records_lost"] = -1
    with pytest.raises(ValueError, match="cannot be negative"):
        await service.record_archive_fire(**args)
    assert store.calls == []


@pytest.mark.asyncio
async def test_archive_loss_requires_matching_prior_person_linked_record():
    service, store, args = _service(uuid.UUID(int=1))
    args["archive_id"] = uuid.UUID(int=99)

    with pytest.raises(ValueError, match="identify the affected archive"):
        await service.record_archive_fire(**args)

    assert store.calls == []


@pytest.mark.asyncio
async def test_archive_loss_rejects_missing_prior_record_event():
    service, store, args = _service(uuid.UUID(int=1))
    args["record_source_event_id"] = uuid.UUID(int=404)

    with pytest.raises(ValueError, match="prior same-sect canonical record discovery"):
        await service.record_archive_fire(**args)

    assert store.calls == []


@pytest.mark.asyncio
async def test_explicit_resolution_profile_is_preserved_in_archive_impact_event():
    service, store, args = _service(uuid.UUID(int=1))
    profile = SiteResolutionProfile(
        site_name="Ashen Archive",
        danger_tier=SiteDangerTier.EARTH,
        primary_affinity="scholar",
        base_required_power=350.0,
        discovered_at=datetime(2026, 10, 13, tzinfo=UTC),
        artifacts=(
            SiteArtifactProfile(
                id=uuid.UUID(int=900),
                name="Ashen Leaf",
                mastery_affinity="scholar",
                prestige_value=12.0,
                lore_summary="An explicitly recorded fragment.",
            ),
        ),
        investigation_progress=0.0,
    )
    args["resolution_profile"] = profile

    await service.record_archive_fire(**args)

    impact_event = store.calls[0][0][1]
    stored_profile = impact_event.payload["archive_impact"]["resolution_profile"]
    assert stored_profile["site_name"] == "Ashen Archive"
    assert stored_profile["danger_tier"] == "earth"
    assert stored_profile["artifacts"][0]["id"] == str(uuid.UUID(int=900))
