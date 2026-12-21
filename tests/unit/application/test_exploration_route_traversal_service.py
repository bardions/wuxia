from __future__ import annotations

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from wuxia.application.exploration_route_traversal_service import _resolve_one
from wuxia.domain.agents.character_development import (
    EXPLORATION_ROUTE_RULESET_VERSION,
    PERCEPTION_ROUTE_DETECTION_RULESET_VERSION,
)
from wuxia.domain.agents.route_detection import active_site_hazard_fact, site_origin_detection_fact
from wuxia.infrastructure.database.orm.agent_development import (
    AgentAttributeGrowthORM,
    AgentAttributeStateORM,
)
from wuxia.infrastructure.database.orm.exploration_routes import RouteDetectionRecordORM


class _Rows:
    def __init__(self, rows):
        self._rows = rows

    def all(self):
        return self._rows


class _Session:
    def __init__(self, route, site, source_event, agent):
        self._scalar_rows = iter((route, site, source_event))
        self._agent = agent

    async def scalar(self, _query):
        return next(self._scalar_rows)

    async def scalars(self, _query):
        return _Rows([self._agent])


class _EventStore:
    async def append_many_in_session(self, *_args, **_kwargs):
        raise AssertionError("A foreign-source block must not append a traversal event.")


class _DetectionSession:
    def __init__(self, *, route, site, source_event, agent, known_detection, perception_state):
        self._scalar_rows = iter((route, site, source_event, known_detection, perception_state))
        self._scalars_rows = iter(([agent], [], []))
        self.added = []
        self.source_event = source_event
        self.route = route

    async def scalar(self, _query):
        return next(self._scalar_rows)

    async def scalars(self, _query):
        return _Rows(next(self._scalars_rows))

    def add(self, value):
        self.added.append(value)

    async def flush(self):
        return None


class _RecordingEventStore:
    def __init__(self):
        self.events = []

    async def append_many_in_session(self, _session, events):
        self.events.extend(events)


def _detection_fixture(*, threshold, perception_value=None, known_detection=None):
    sect_id = uuid.uuid4()
    site_id = uuid.uuid4()
    route_id = uuid.uuid4()
    fact_id = uuid.uuid4()
    agent_id = uuid.uuid4()
    event_id = uuid.uuid4()
    subject_id, region_id = uuid.uuid4(), uuid.uuid4()
    source_event = SimpleNamespace(
        event_id=event_id,
        sect_id=sect_id,
        kind="historical_site.origin.collapse",
        payload={"site_origin_facts": {
            "family": "collapse",
            "subject_id": str(subject_id),
            "region_id": str(region_id),
            "origin_sect_id": str(sect_id),
            "visibility_scope": "private",
            "collapse_state": "committed",
            "terminal": True,
        }},
    )
    fact = site_origin_detection_fact(
        source_event_id=event_id,
        source_event_kind=source_event.kind,
        source_sect_id=sect_id,
        source_payload=source_event.payload,
        sect_id=sect_id,
        subject_id=subject_id,
        region_id=region_id,
        origin_family="collapse",
        visibility_scope="private",
    )
    route = SimpleNamespace(
        id=route_id,
        sect_id=sect_id,
        site_id=site_id,
        route_version=1,
        base_duration_seconds=900,
        traversable=True,
        detection_kind="clue",
        detection_threshold=threshold,
        detection_fact_id=fact_id,
        detection_fact=fact,
    )
    site = SimpleNamespace(
        id=site_id,
        source_event_id=event_id,
        origin_sect_id=sect_id,
        visibility_scope="private",
        lifecycle_state="ruined",
        source_subject_id=subject_id,
        region_id=region_id,
        origin_family="collapse",
    )
    agent = SimpleNamespace(id=agent_id, sect_id=sect_id)
    submission = SimpleNamespace(
        id=uuid.uuid4(),
        sect_id=sect_id,
        site_id=site_id,
        route_id=route_id,
        route_version=1,
        route_snapshot={
            "ruleset_version": EXPLORATION_ROUTE_RULESET_VERSION,
            "route_id": str(route_id),
            "route_version": 1,
            "base_duration_seconds": 900,
            "scheduled_duration_seconds": 900,
            "saved_duration_seconds": 0,
        },
        detector_agent_id=agent_id,
        detection_snapshot={
            "ruleset_version": PERCEPTION_ROUTE_DETECTION_RULESET_VERSION,
            "detection_fact_id": str(fact_id),
            "detection_kind": "clue",
            "detection_threshold": threshold,
            "perception_state": "recorded" if perception_value is not None else "missing",
            "perception_value": perception_value if perception_value is not None else 0,
            "detection_fact": fact,
        },
        member_agent_ids=[str(agent_id)],
        leader_agent_id=agent_id,
        request_hash="request-hash",
        traversal_expected_return_at=datetime.now(UTC),
    )
    known = known_detection
    if known is not None:
        known.detection_fact_id = fact_id
        known.detection_kind = "clue"
    state = (
        SimpleNamespace(current_value=perception_value)
        if perception_value is not None
        else None
    )
    session = _DetectionSession(
        route=route,
        site=site,
        source_event=source_event,
        agent=agent,
        known_detection=known,
        perception_state=state,
    )
    event_store = _RecordingEventStore()
    return session, event_store, submission, agent_id


@pytest.mark.asyncio
async def test_foreign_source_route_is_terminally_blocked_without_event():
    sect_id = uuid.uuid4()
    foreign_sect_id = uuid.uuid4()
    site_id = uuid.uuid4()
    route_id = uuid.uuid4()
    agent_id = uuid.uuid4()
    source_event_id = uuid.uuid4()
    route = SimpleNamespace(
        id=route_id,
        sect_id=sect_id,
        site_id=site_id,
        route_version=1,
        base_duration_seconds=900,
        traversable=True,
    )
    site = SimpleNamespace(
        id=site_id,
        source_event_id=source_event_id,
        origin_sect_id=foreign_sect_id,
        visibility_scope="regional",
        lifecycle_state="ruined",
    )
    source_event = SimpleNamespace(sect_id=foreign_sect_id)
    agent = SimpleNamespace(id=agent_id, sect_id=sect_id)
    submission = SimpleNamespace(
        id=uuid.uuid4(),
        sect_id=sect_id,
        site_id=site_id,
        route_id=route_id,
        route_version=1,
        route_snapshot={
            "ruleset_version": EXPLORATION_ROUTE_RULESET_VERSION,
            "route_id": str(route_id),
            "route_version": 1,
            "base_duration_seconds": 900,
            "scheduled_duration_seconds": 900,
            "saved_duration_seconds": 0,
        },
        member_agent_ids=[str(agent_id)],
        leader_agent_id=agent_id,
        request_hash="request-hash",
        traversal_expected_return_at=datetime.now(UTC),
    )

    await _resolve_one(
        _Session(route, site, source_event, agent),
        _EventStore(),
        submission,
        datetime.now(UTC),
    )

    assert submission.traversal_status == "blocked"
    assert submission.traversal_event_id is None
    assert submission.traversal_completed_at is None
    assert submission.traversal_result["status"] == "blocked"
    assert submission.traversal_result["site_source_event_id"] == str(source_event_id)
    assert submission.traversal_result["actual_traverser_ids"] == []
    assert submission.traversal_result["exploration_growth"] == []
    assert submission.traversal_blockers == [
        "site_source_cross_sect_provenance_unavailable"
    ]


@pytest.mark.asyncio
async def test_authored_detection_records_detector_and_awards_perception_atomically():
    session, event_store, submission, agent_id = _detection_fixture(threshold=0)

    await _resolve_one(session, event_store, submission, datetime.now(UTC))

    detection = submission.traversal_result["detection"]
    assert detection["status"] == "detected"
    assert detection["detector_agent_id"] == str(agent_id)
    assert detection["perception_growth"] == {
        "agent_id": str(agent_id),
        "previous_value": 0,
        "gained_value": 1,
        "new_value": 1,
    }
    assert any(isinstance(row, RouteDetectionRecordORM) for row in session.added)
    assert any(
        isinstance(row, AgentAttributeStateORM)
        and row.attribute_key == "perception"
        and row.current_value == 1
        for row in session.added
    )
    assert any(
        isinstance(row, AgentAttributeGrowthORM)
        and row.attribute_key == "perception"
        and row.source_event_id == submission.traversal_event_id
        for row in session.added
    )
    assert event_store.events[0].payload["route_detection"] == detection
    assert detection["detection_fact"]["source_event_id"] == str(session.source_event.event_id)


@pytest.mark.asyncio
async def test_explicit_hazard_worker_uses_cited_source_and_not_historical_damage():
    session, event_store, submission, _ = _detection_fixture(threshold=0)
    site = SimpleNamespace(
        id=submission.site_id,
        source_event_id=session.source_event.event_id,
        origin_sect_id=submission.sect_id,
        visibility_scope="private", lifecycle_state="ruined",
        source_subject_id=uuid.UUID(session.route.detection_fact["subject_id"]),
        region_id=uuid.UUID(session.source_event.payload["site_origin_facts"]["region_id"]),
        origin_family="collapse",
    )
    hazard = SimpleNamespace(
        event_id=uuid.uuid4(), kind="historical_site.hazard_recorded",
        sect_id=submission.sect_id,
        payload={"site_hazard_facts": {
            "site_id": str(site.id), "subject_id": str(site.source_subject_id),
            "region_id": str(site.region_id), "origin_sect_id": str(submission.sect_id),
            "visibility_scope": "private", "public_exposure": False,
            "hazard_type": "unstable_passage", "active": True, "perception_difficulty": 0,
        }},
    )
    fact = active_site_hazard_fact(
        source_event_id=hazard.event_id, source_event_kind=hazard.kind,
        source_sect_id=hazard.sect_id, source_payload=hazard.payload,
        sect_id=submission.sect_id, site_id=site.id, subject_id=site.source_subject_id,
        region_id=site.region_id, visibility_scope="private",
    )
    session.route.detection_kind = "hazard"
    session.route.detection_fact = fact
    submission.detection_snapshot.update(detection_kind="hazard", detection_fact=fact)
    session._scalar_rows = iter((session.route, site, session.source_event, hazard, None, None))
    await _resolve_one(session, event_store, submission, datetime.now(UTC))
    result = submission.traversal_result["detection"]
    assert result["status"] == "detected"
    assert result["detection_kind"] == "hazard"
    assert result["detection_fact"]["source_event_id"] == str(hazard.event_id)
    assert result["perception_growth"]["gained_value"] == 1


@pytest.mark.asyncio
async def test_authored_detection_miss_does_not_create_fact_record_or_perception_growth():
    session, event_store, submission, _agent_id = _detection_fixture(threshold=1)

    await _resolve_one(session, event_store, submission, datetime.now(UTC))

    assert submission.traversal_result["detection"]["status"] == "missed"
    assert "detection_fact" not in submission.traversal_result["detection"]
    assert "detection_fact_id" not in submission.traversal_result["detection"]
    assert "detection_kind" not in event_store.events[0].payload["route_detection"]
    assert not any(isinstance(row, RouteDetectionRecordORM) for row in session.added)
    assert not any(
        isinstance(row, AgentAttributeGrowthORM) and row.attribute_key == "perception"
        for row in session.added
    )


@pytest.mark.asyncio
async def test_detection_rejects_fact_not_matching_committed_canonical_source():
    session, event_store, submission, _ = _detection_fixture(threshold=0)
    session.source_event.payload["site_origin_facts"]["terminal"] = False
    with pytest.raises(ValueError, match="qualifying canonical origin"):
        await _resolve_one(session, event_store, submission, datetime.now(UTC))
    assert session.added == []
    assert event_store.events == []


@pytest.mark.asyncio
async def test_legacy_marker_snapshot_still_drains_without_fabricated_content():
    session, event_store, submission, _ = _detection_fixture(threshold=0)
    del submission.detection_snapshot["detection_fact"]
    session.route.detection_fact = None
    await _resolve_one(session, event_store, submission, datetime.now(UTC))
    assert submission.traversal_result["detection"]["status"] == "detected"
    assert "detection_fact" not in submission.traversal_result["detection"]


@pytest.mark.asyncio
@pytest.mark.parametrize("perception_value", [99, 100])
async def test_source_backed_detection_preserves_perception_cap(perception_value):
    session, event_store, submission, _ = _detection_fixture(
        threshold=99, perception_value=perception_value
    )
    await _resolve_one(session, event_store, submission, datetime.now(UTC))
    detection = submission.traversal_result["detection"]
    assert detection["status"] == "detected"
    growth = [
        row
        for row in session.added
        if isinstance(row, AgentAttributeGrowthORM) and row.attribute_key == "perception"
    ]
    assert len(growth) == (perception_value == 99)
    if growth:
        assert growth[0].new_value == 100
    else:
        assert "perception_growth" not in detection


@pytest.mark.asyncio
async def test_previously_detected_fact_does_not_award_perception_again():
    known_detection = SimpleNamespace()
    session, event_store, submission, _agent_id = _detection_fixture(
        threshold=0,
        known_detection=known_detection,
    )

    await _resolve_one(session, event_store, submission, datetime.now(UTC))

    assert submission.traversal_result["detection"]["status"] == "known"
    assert not any(
        isinstance(row, AgentAttributeGrowthORM) and row.attribute_key == "perception"
        for row in session.added
    )
