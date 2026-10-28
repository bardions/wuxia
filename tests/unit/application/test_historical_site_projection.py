from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

import wuxia.application.historical_site_projection as projection
from wuxia.application.historical_site_projection import (
    InvalidArchiveFirePayload,
    process_pending_archive_fire_projections,
    project_archive_fire_outbox_row,
)
from wuxia.domain.sites.lifecycle import SiteOriginFamily


def _payload(*, impact_state: str = "committed", with_resolution_profile: bool = False) -> dict:
    return {
        "sect_id": str(uuid.UUID(int=1)),
        "disaster": {
            "id": str(uuid.UUID(int=2)),
            "disaster_type": "archive_fire",
            "region_id": str(uuid.UUID(int=3)),
            "site_id": str(uuid.UUID(int=4)),
            "impact_state": impact_state,
            "root_event_id": str(uuid.UUID(int=5)),
        },
        "archive_impact": {
            "archive_id": str(uuid.UUID(int=6)),
            "root_disaster_id": str(uuid.UUID(int=2)),
            "destruction_level": "partial",
            "records_lost": 7,
            "records_recovered": 1,
            "knowledge_loss_profile": {
                "discoveries_lost": [str(uuid.UUID(int=7))],
                "fragments_survived": [str(uuid.UUID(int=8))],
                "certainty": 0.72,
            },
            "resolution_profile": (
                {
                    "schema_version": 1,
                    "site_name": "Ashen Archive",
                    "danger_tier": "earth",
                    "primary_affinity": "scholar",
                    "base_required_power": 350.0,
                    "discovered_at": "2026-10-14T00:00:00+00:00",
                    "investigation_progress": 25.0,
                    "artifacts": [
                        {
                            "id": str(uuid.UUID(int=20)),
                            "name": "Ashen Leaf",
                            "mastery_affinity": "scholar",
                            "prestige_value": 12.0,
                            "lore_summary": "A fragment preserved in the archive record.",
                            "lineage_fragment": None,
                        }
                    ],
                }
                if with_resolution_profile
                else None
            ),
        },
    }


class _Session:
    async def flush(self):
        return None


class _RowsResult:
    def __init__(self, rows):
        self.rows = rows

    def scalars(self):
        return self

    def all(self):
        return self.rows


class _ProcessingSession(_Session):
    def __init__(self, rows):
        self.rows = rows

    async def execute(self, _statement):
        now = datetime.now(UTC)
        claimable = [
            row
            for row in self.rows
            if row.status == "pending"
            or (
                row.status == "failed"
                and row.next_retry_at is not None
                and row.next_retry_at <= now
            )
        ]
        return _RowsResult(claimable)

    @asynccontextmanager
    async def begin_nested(self):
        yield


@pytest.mark.asyncio
async def test_committed_archive_fire_projects_candidate_and_publishes(monkeypatch):
    stored = []

    async def materialize(*, source_event_id, family, resolution_profile):
        stored.append((source_event_id, family, resolution_profile))
        return object()

    monkeypatch.setattr(
        projection,
        "HistoricalSiteService",
        lambda _session: SimpleNamespace(materialize_origin=materialize),
    )
    now = datetime.now(UTC)
    row = SimpleNamespace(
        kind="world.disaster.archive_destroyed",
        payload=_payload(),
        status="processing",
        published_at=None,
        last_error="old error",
        next_retry_at=now,
        leased_by="worker",
        processing_started_at=now,
        lease_expires_at=now,
    )

    assert await project_archive_fire_outbox_row(_Session(), row) is True
    assert len(stored) == 1
    assert stored[0] == (uuid.UUID(int=2), SiteOriginFamily.DISASTER, None)
    assert row.status == "published"
    assert row.published_at is not None
    assert row.last_error is None
    assert row.next_retry_at is None
    assert row.leased_by is None


@pytest.mark.asyncio
async def test_explicit_resolution_profile_is_passed_to_persistence(monkeypatch):
    stored = []

    async def materialize(*, source_event_id, family, resolution_profile):
        stored.append((source_event_id, family, resolution_profile))
        return object()

    monkeypatch.setattr(
        projection,
        "HistoricalSiteService",
        lambda _session: SimpleNamespace(materialize_origin=materialize),
    )
    row = SimpleNamespace(
        kind="world.disaster.archive_destroyed",
        payload=_payload(with_resolution_profile=True),
    )

    assert await project_archive_fire_outbox_row(_Session(), row) is True
    assert stored[0][0:2] == (uuid.UUID(int=2), SiteOriginFamily.DISASTER)
    assert stored[0][2].site_name == "Ashen Archive"
    assert stored[0][2].artifacts[0].id == uuid.UUID(int=20)
    assert stored[0][2].primary_affinity == "scholar"


@pytest.mark.asyncio
async def test_malformed_explicit_resolution_profile_remains_retryable():
    payload = _payload(with_resolution_profile=True)
    del payload["archive_impact"]["resolution_profile"]["base_required_power"]
    row = SimpleNamespace(
        kind="world.disaster.archive_destroyed",
        payload=payload,
        status="processing",
    )

    with pytest.raises(InvalidArchiveFirePayload, match="resolution_profile"):
        await project_archive_fire_outbox_row(_Session(), row)
    assert row.status == "processing"


@pytest.mark.asyncio
async def test_replay_is_delegated_to_idempotent_repository(monkeypatch):
    calls = []

    async def materialize(*, source_event_id, family, resolution_profile):
        calls.append((source_event_id, family, resolution_profile))
        return object()

    monkeypatch.setattr(
        projection,
        "HistoricalSiteService",
        lambda _session: SimpleNamespace(materialize_origin=materialize),
    )
    row = SimpleNamespace(kind="world.disaster.archive_destroyed", payload=_payload())

    assert await project_archive_fire_outbox_row(_Session(), row) is True
    assert await project_archive_fire_outbox_row(_Session(), row) is True
    assert calls == [
        (uuid.UUID(int=2), SiteOriginFamily.DISASTER, None),
        (uuid.UUID(int=2), SiteOriginFamily.DISASTER, None),
    ]


@pytest.mark.asyncio
async def test_noncommitted_archive_fire_does_not_write_site(monkeypatch):
    async def unexpected_write(*, source_event_id, family, resolution_profile):
        raise AssertionError("non-committed event must not write")

    monkeypatch.setattr(
        projection,
        "HistoricalSiteService",
        lambda _session: SimpleNamespace(materialize_origin=unexpected_write),
    )
    row = SimpleNamespace(
        kind="world.disaster.archive_destroyed",
        payload=_payload(impact_state="pending"),
        status="processing",
        published_at=None,
        last_error=None,
        next_retry_at=None,
    )

    assert await project_archive_fire_outbox_row(_Session(), row) is False
    assert row.status == "published"
    assert row.published_at is not None


@pytest.mark.asyncio
async def test_malformed_payload_raises_without_marking_published():
    row = SimpleNamespace(kind="world.disaster.archive_destroyed", payload={}, status="processing")
    with pytest.raises(InvalidArchiveFirePayload):
        await project_archive_fire_outbox_row(_Session(), row)
    assert row.status == "processing"


@pytest.mark.asyncio
async def test_invalid_knowledge_certainty_is_rejected():
    payload = _payload()
    payload["archive_impact"]["knowledge_loss_profile"]["certainty"] = 1.1
    row = SimpleNamespace(
        kind="world.disaster.archive_destroyed",
        payload=payload,
        status="processing",
    )
    with pytest.raises(InvalidArchiveFirePayload):
        await project_archive_fire_outbox_row(_Session(), row)
    assert row.status == "processing"


@pytest.mark.asyncio
async def test_consumer_projects_claimed_rows_under_caller_session(monkeypatch):
    now = datetime.now(UTC)
    row = SimpleNamespace(
        kind="world.disaster.archive_destroyed",
        payload=_payload(),
        status="pending",
        retry_count=0,
        max_retries=3,
        created_at=now,
    )
    calls = []

    async def fake_project(session, item):
        calls.append((session, item))
        item.status = "published"
        item.leased_by = None

    monkeypatch.setattr(projection, "project_archive_fire_outbox_row", fake_project)
    session = _ProcessingSession([row])
    assert await process_pending_archive_fire_projections(session, worker_id="worker-a") == 1
    assert calls == [(session, row)]
    assert row.status == "published"
    assert row.leased_by is None


@pytest.mark.asyncio
async def test_consumer_retries_then_dead_letters_projection_failures(monkeypatch):
    now = datetime.now(UTC)
    row = SimpleNamespace(
        kind="world.disaster.archive_destroyed",
        payload={},
        status="pending",
        retry_count=0,
        max_retries=2,
        created_at=now,
    )

    async def fail(_session, _item):
        raise InvalidArchiveFirePayload("invalid test payload")

    monkeypatch.setattr(projection, "project_archive_fire_outbox_row", fail)
    session = _ProcessingSession([row])
    assert await process_pending_archive_fire_projections(session) == 0
    assert row.status == "failed"
    assert row.retry_count == 1
    assert row.last_error == "invalid test payload"
    assert row.next_retry_at is not None

    row.next_retry_at = datetime.now(UTC)
    assert await process_pending_archive_fire_projections(session) == 0
    assert row.status == "dead_letter"
    assert row.retry_count == 2
    assert row.dead_lettered_at is not None
