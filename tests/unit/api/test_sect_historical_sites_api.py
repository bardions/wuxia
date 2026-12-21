from __future__ import annotations

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from httpx import ASGITransport, AsyncClient

import wuxia.api.v1.sects as sects_api
from wuxia.api import dependencies
from wuxia.application.auth_service import Principal
from wuxia.core.api_errors import ApiError
from wuxia.main import app


class _AuthService:
    async def ensure_sect_owner(self, *, player_id: uuid.UUID, sect_id: uuid.UUID) -> None:
        return None


class _Session:
    async def execute(self, _query):
        raise AssertionError("site query should use the repository adapter")

    async def scalar(self, _query):
        return uuid.uuid4()


@pytest.mark.asyncio
async def test_valid_canonical_detection_attempt_reaches_submission_snapshot(monkeypatch):
    sect_id, player_id, member_id = (uuid.uuid4() for _ in range(3))
    site = _site(visibility_scope="private", origin_sect_id=sect_id, has_resolution_profile=True)
    site.origin_family = "collapse"
    source = SimpleNamespace(
        event_id=site.source_event_id, kind="historical_site.origin.collapse", sect_id=sect_id,
        payload={"site_origin_facts": {
            "family": "collapse", "subject_id": str(site.source_subject_id),
            "region_id": str(site.region_id), "origin_sect_id": str(sect_id),
            "visibility_scope": "private", "collapse_state": "committed", "terminal": True,
            "perception_difficulty": 48,
        }},
    )
    from wuxia.domain.agents.route_detection import site_origin_detection_fact

    fact = site_origin_detection_fact(
        source_event_id=source.event_id, source_event_kind=source.kind,
        source_sect_id=sect_id, source_payload=source.payload, sect_id=sect_id,
        subject_id=site.source_subject_id, region_id=site.region_id,
        origin_family="collapse", visibility_scope="private",
    )
    route = SimpleNamespace(
        id=uuid.uuid4(), site_id=site.id, sect_id=sect_id, traversable=True,
        detection_kind="clue", detection_threshold=48, detection_fact_id=uuid.uuid4(),
        detection_fact=fact, route_version=1, base_duration_seconds=900,
    )
    captured = {}

    class Rows:
        def __init__(self, rows):
            self.rows = rows

        def scalars(self):
            return self

        def all(self):
            return self.rows

    class Session:
        def __init__(self):
            self.scalar_rows = iter((route, source, SimpleNamespace(current_value=49)))
            self.execute_rows = iter(([member_id], [], []))

        async def scalar(self, _query):
            return next(self.scalar_rows)

        async def execute(self, _query):
            return Rows(next(self.execute_rows))

        async def scalars(self, _query):
            return Rows([])

    async def no_existing(*args, **kwargs):
        return None

    async def visible(*args, **kwargs):
        return site

    async def record(_session, **kwargs):
        captured.update(kwargs)
        return SimpleNamespace(id=uuid.uuid4(), request_hash=kwargs["request_hash"])

    monkeypatch.setattr(sects_api.settings, "exploration_route_traversal_enabled", True)
    monkeypatch.setattr(sects_api.settings, "perception_detection_enabled", True)
    monkeypatch.setattr(sects_api, "get_expedition_submission_by_key", no_existing)
    monkeypatch.setattr(sects_api, "_require_same_sect_route_source", no_existing)
    monkeypatch.setattr(sects_api, "get_visible_site_for_sect", visible)
    monkeypatch.setattr(sects_api, "record_expedition_submission", record)
    monkeypatch.setattr(sects_api, "_record_engagement_event", lambda **kwargs: None)
    monkeypatch.setattr(sects_api, "_expedition_submission_read", lambda row: row)
    await sects_api.submit_expedition(
        sect_id=sect_id, site_id=site.id,
        payload=sects_api.ExpeditionSubmissionRequest(
            leader_agent_id=member_id, member_agent_ids=[member_id],
            route_id=route.id, detector_agent_id=member_id, strategy="grouped",
        ),
        session=Session(),
        principal=Principal(
            user_id=uuid.uuid4(), player_id=player_id, session_id=uuid.uuid4(), jti=uuid.uuid4()
        ),
        auth_service=_AuthService(), idempotency_key="valid-detection",
    )
    assert captured["detector_agent_id"] == member_id
    assert captured["detection_snapshot"]["detection_fact"] == fact
    assert captured["detection_snapshot"]["detection_threshold"] == 48
    assert captured["detection_snapshot"]["perception_value"] == 49


@pytest.fixture(autouse=True)
def _enable_history_layer(monkeypatch):
    monkeypatch.setattr(sects_api.settings, "alpha_history_layer_enabled", True)


def _site(
    *, visibility_scope: str, origin_sect_id: uuid.UUID | None, has_resolution_profile: bool = False
):
    return SimpleNamespace(
        id=uuid.uuid4(),
        source_event_id=uuid.uuid4(),
        site_kind="archive_ruin",
        origin_family="disaster",
        source_subject_id=uuid.uuid4(),
        region_id=uuid.uuid4(),
        origin_sect_id=origin_sect_id,
        visibility_scope=visibility_scope,
        lifecycle_state="ruined",
        version=1,
        last_transition_event_id=uuid.uuid4(),
        resolution_profile={"site_name": "private detail"} if has_resolution_profile else None,
        created_at=datetime.now(UTC),
    )


@pytest.mark.asyncio
async def test_historical_sites_endpoint_returns_repository_visibility_projection(monkeypatch):
    player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    private_site = _site(
        visibility_scope="private", origin_sect_id=sect_id, has_resolution_profile=True
    )
    regional_site = _site(visibility_scope="regional", origin_sect_id=uuid.uuid4())
    captured = {}

    async def _principal() -> Principal:
        return Principal(
            user_id=uuid.uuid4(), player_id=player_id, session_id=uuid.uuid4(), jti=uuid.uuid4()
        )

    async def _sites(_session, requested_sect_id):
        captured["sect_id"] = requested_sect_id
        return [private_site, regional_site]

    monkeypatch.setattr(sects_api, "list_sites_for_sect", _sites)
    app.dependency_overrides[dependencies.get_current_principal] = _principal
    app.dependency_overrides[dependencies.get_session] = _Session
    app.dependency_overrides[dependencies.get_auth_service] = _AuthService
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(f"/api/v1/sects/{sect_id}/historical-sites")
        assert response.status_code == 200
        assert captured["sect_id"] == sect_id
        body = response.json()
        assert len(body) == 2
        assert body[0]["visibility_scope"] == "private"
        assert body[0]["origin_sect_id"] == str(sect_id)
        assert body[1]["visibility_scope"] == "regional"
        assert body[1]["lifecycle_state"] == "ruined"
        assert body[0]["origin_family"] == "disaster"
        assert body[0]["last_transition_event_id"] is not None
        assert body[0]["has_resolution_profile"] is True
        assert body[1]["has_resolution_profile"] is False
        assert "resolution_profile" not in body[0]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_historical_sites_endpoint_denies_before_reading(monkeypatch):
    sect_id = uuid.uuid4()

    class _Denied:
        async def ensure_sect_owner(self, *, player_id: uuid.UUID, sect_id: uuid.UUID) -> None:
            raise ApiError(code="AUTH_FORBIDDEN", message="not owner", status=403)

    async def _principal() -> Principal:
        return Principal(
            user_id=uuid.uuid4(), player_id=uuid.uuid4(), session_id=uuid.uuid4(), jti=uuid.uuid4()
        )

    async def _unexpected_read(*_args):
        raise AssertionError("site records must not be queried before ownership succeeds")

    monkeypatch.setattr(sects_api, "list_sites_for_sect", _unexpected_read)
    app.dependency_overrides[dependencies.get_current_principal] = _principal
    app.dependency_overrides[dependencies.get_session] = _Session
    app.dependency_overrides[dependencies.get_auth_service] = _Denied
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(f"/api/v1/sects/{sect_id}/historical-sites")
        assert response.status_code == 403
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_historical_sites_are_hidden_when_feature_flag_is_off(monkeypatch):
    sect_id = uuid.uuid4()
    monkeypatch.setattr(sects_api.settings, "alpha_history_layer_enabled", False)

    async def _principal() -> Principal:
        return Principal(
            user_id=uuid.uuid4(), player_id=uuid.uuid4(), session_id=uuid.uuid4(), jti=uuid.uuid4()
        )

    app.dependency_overrides[dependencies.get_current_principal] = _principal
    app.dependency_overrides[dependencies.get_session] = _Session
    app.dependency_overrides[dependencies.get_auth_service] = _AuthService
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(f"/api/v1/sects/{sect_id}/historical-sites")
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "FEATURE_NOT_FOUND"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_route_detection_rejects_detector_outside_roster(monkeypatch):
    player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    site_id = uuid.uuid4()
    route_id = uuid.uuid4()
    member_id = uuid.uuid4()
    other_agent_id = uuid.uuid4()
    site = _site(
        visibility_scope="private",
        origin_sect_id=sect_id,
        has_resolution_profile=True,
    )
    site.id = site_id
    route = SimpleNamespace(
        id=route_id,
        sect_id=sect_id,
        site_id=site_id,
        traversable=True,
        detection_kind="clue",
        detection_threshold=50,
        detection_fact={"schema_version": 1},
    )

    class _OwnedRows:
        def scalars(self):
            return self

        def all(self):
            return [member_id]

    class _DetectorSession:
        async def scalar(self, _query):
            return route

        async def execute(self, _query):
            return _OwnedRows()

    async def _principal() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    async def _visible_site(_session, *, sect_id, site_id):
        return site

    async def _same_sect_source(*_args, **_kwargs):
        return None

    async def _no_existing(*_args, **_kwargs):
        return None

    async def _unexpected_record(*_args, **_kwargs):
        raise AssertionError("an invalid detector must not persist a submission")

    monkeypatch.setattr(sects_api.settings, "exploration_route_traversal_enabled", True)
    monkeypatch.setattr(sects_api.settings, "perception_detection_enabled", True)
    monkeypatch.setattr(sects_api, "get_visible_site_for_sect", _visible_site)
    monkeypatch.setattr(sects_api, "_require_same_sect_route_source", _same_sect_source)
    monkeypatch.setattr(sects_api, "get_expedition_submission_by_key", _no_existing)
    monkeypatch.setattr(sects_api, "record_expedition_submission", _unexpected_record)
    app.dependency_overrides[dependencies.get_current_principal] = _principal
    app.dependency_overrides[dependencies.get_session] = _DetectorSession
    app.dependency_overrides[dependencies.get_auth_service] = _AuthService
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                f"/api/v1/sects/{sect_id}/historical-sites/{site_id}/expeditions",
                headers={"Idempotency-Key": "invalid-detector"},
                json={
                    "leader_agent_id": str(member_id),
                    "member_agent_ids": [str(member_id)],
                    "route_id": str(route_id),
                    "detector_agent_id": str(other_agent_id),
                    "strategy": "grouped",
                },
            )
        assert response.status_code == 422
        assert response.json()["error"]["code"] == "DETECTOR_NOT_IN_ROSTER"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_expedition_history_endpoint_returns_resolution_state(monkeypatch):
    player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    site_id = uuid.uuid4()
    submission_id = uuid.uuid4()
    captured = {}
    row = SimpleNamespace(
        id=submission_id,
        site_id=site_id,
        sect_id=sect_id,
        leader_agent_id=uuid.uuid4(),
        recovery_agent_id=None,
        member_agent_ids=[str(uuid.uuid4())],
        strategy="grouped",
        status="submitted",
        resolution_status="pending",
        submitted_at=datetime.now(UTC),
        outcome=None,
        resolution_event_id=None,
        discovery_event_ids=[],
        resolution_blockers=["site_not_expedition_ready"],
        resolved_at=None,
    )

    async def _principal() -> Principal:
        return Principal(
            user_id=uuid.uuid4(), player_id=player_id, session_id=uuid.uuid4(), jti=uuid.uuid4()
        )

    async def _submissions(_session, *, player_id: uuid.UUID, sect_id: uuid.UUID, limit: int):
        captured.update(player_id=player_id, sect_id=sect_id, limit=limit)
        return [row]

    monkeypatch.setattr(sects_api, "list_expedition_submissions", _submissions)
    app.dependency_overrides[dependencies.get_current_principal] = _principal
    app.dependency_overrides[dependencies.get_session] = _Session
    app.dependency_overrides[dependencies.get_auth_service] = _AuthService
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(f"/api/v1/sects/{sect_id}/expeditions")
        assert response.status_code == 200
        assert response.headers["cache-control"] == "private, no-store"
        assert captured == {"player_id": player_id, "sect_id": sect_id, "limit": 50}
        payload = response.json()[0]
        assert payload["id"] == str(submission_id)
        assert payload["resolution_status"] == "pending"
        assert payload["resolution_blockers"] == ["site_not_expedition_ready"]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_expedition_result_view_requires_resolution_and_records_telemetry(monkeypatch):
    player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    submission_id = uuid.uuid4()
    row = SimpleNamespace(resolution_status="resolved")
    captured = {}

    class _ResultSession(_Session):
        async def scalar(self, _query):
            return row

    async def _principal() -> Principal:
        return Principal(
            user_id=uuid.uuid4(), player_id=player_id, session_id=uuid.uuid4(), jti=uuid.uuid4()
        )

    def _record(**kwargs):
        captured.update(kwargs)

    monkeypatch.setattr(sects_api, "_record_engagement_event", _record)
    app.dependency_overrides[dependencies.get_current_principal] = _principal
    app.dependency_overrides[dependencies.get_session] = _ResultSession
    app.dependency_overrides[dependencies.get_auth_service] = _AuthService
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                f"/api/v1/sects/{sect_id}/expeditions/{submission_id}/viewed"
            )
        assert response.status_code == 204
        assert captured["event_type"] == "historical_expedition_result_viewed"
        assert captured["metadata"] == {"submission_id": str(submission_id)}
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_exploration_routes_are_owner_scoped_uncached_and_feature_gated(monkeypatch):
    player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    site_id = uuid.uuid4()
    route = SimpleNamespace(
        id=uuid.uuid4(),
        site_id=site_id,
        route_version=1,
        base_duration_seconds=900,
        traversable=True,
        created_at=datetime.now(UTC),
    )
    captured = {}

    async def _principal() -> Principal:
        return Principal(
            user_id=uuid.uuid4(), player_id=player_id, session_id=uuid.uuid4(), jti=uuid.uuid4()
        )

    async def _visible_site(_session, *, sect_id, site_id):
        captured.update(sect_id=sect_id, site_id=site_id)
        return _site(
            visibility_scope="private",
            origin_sect_id=sect_id,
            has_resolution_profile=True,
        )

    async def _routes(_session, *, sect_id, site_id):
        captured.update(sect_id=sect_id, site_id=site_id)
        return [route]

    monkeypatch.setattr(sects_api.settings, "exploration_route_traversal_enabled", True)
    monkeypatch.setattr(sects_api, "get_visible_site_for_sect", _visible_site)
    monkeypatch.setattr(sects_api, "list_routes_for_sect_site", _routes)
    app.dependency_overrides[dependencies.get_current_principal] = _principal
    app.dependency_overrides[dependencies.get_session] = _Session
    app.dependency_overrides[dependencies.get_auth_service] = _AuthService
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(
                f"/api/v1/sects/{sect_id}/historical-sites/{site_id}/routes"
            )
        assert response.status_code == 200
        assert response.headers["cache-control"] == "private, no-store"
        assert captured == {"sect_id": sect_id, "site_id": site_id}
        assert response.json()[0]["id"] == str(route.id)

        monkeypatch.setattr(sects_api.settings, "exploration_route_traversal_enabled", False)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            disabled = await client.get(
                f"/api/v1/sects/{sect_id}/historical-sites/{site_id}/routes"
            )
        assert disabled.status_code == 404
        assert disabled.json()["error"]["code"] == "FEATURE_NOT_FOUND"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_exploration_routes_reject_sites_from_another_sect(monkeypatch):
    sect_id = uuid.uuid4()
    site_id = uuid.uuid4()

    async def _principal() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=uuid.uuid4(),
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    async def _visible_site(_session, *, sect_id, site_id):
        site = _site(
            visibility_scope="regional",
            origin_sect_id=uuid.uuid4(),
            has_resolution_profile=True,
        )
        site.id = site_id
        return site

    async def _unexpected_routes(*_args, **_kwargs):
        raise AssertionError("foreign-source routes must be rejected before listing")

    monkeypatch.setattr(sects_api.settings, "exploration_route_traversal_enabled", True)
    monkeypatch.setattr(sects_api, "get_visible_site_for_sect", _visible_site)
    monkeypatch.setattr(sects_api, "list_routes_for_sect_site", _unexpected_routes)
    app.dependency_overrides[dependencies.get_current_principal] = _principal
    app.dependency_overrides[dependencies.get_session] = _Session
    app.dependency_overrides[dependencies.get_auth_service] = _AuthService
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(
                f"/api/v1/sects/{sect_id}/historical-sites/{site_id}/routes"
            )
        assert response.status_code == 409
        assert response.json()["error"]["code"] == "CROSS_SECT_ROUTE_PROVENANCE_UNSUPPORTED"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_exploration_route_creation_requires_an_existing_eligible_site(monkeypatch):
    player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    site_id = uuid.uuid4()
    captured = {}
    site = _site(
        visibility_scope="private", origin_sect_id=sect_id, has_resolution_profile=True
    )
    site.id = site_id
    site.source_subject_id = uuid.uuid4()
    site.region_id = uuid.uuid4()
    site.origin_family = "collapse"
    source = SimpleNamespace(
        event_id=site.source_event_id,
        kind="historical_site.origin.collapse",
        sect_id=sect_id,
        payload={"site_origin_facts": {
            "family": "collapse",
            "subject_id": str(site.source_subject_id),
            "region_id": str(site.region_id),
            "origin_sect_id": str(sect_id),
            "visibility_scope": "private",
            "collapse_state": "committed",
            "terminal": True,
        }},
    )

    class _SourceSession:
        async def scalar(self, _query):
            return source

    async def _principal() -> Principal:
        return Principal(
            user_id=uuid.uuid4(), player_id=player_id, session_id=uuid.uuid4(), jti=uuid.uuid4()
        )

    async def _visible_site(_session, *, sect_id, site_id):
        assert site_id == site.id
        return site

    async def _record(
        _session,
        *,
        sect_id,
        site_id,
        author_player_id,
        detection_kind=None,
        detection_threshold=None,
        detection_fact=None,
    ):
        captured.update(
            sect_id=sect_id,
            site_id=site_id,
            author_player_id=author_player_id,
            detection_kind=detection_kind,
            detection_threshold=detection_threshold,
            detection_fact=detection_fact,
        )
        return SimpleNamespace(
            id=uuid.uuid4(),
            site_id=site_id,
            route_version=1,
            base_duration_seconds=900,
            traversable=True,
            detection_kind=detection_kind,
            detection_threshold=detection_threshold,
            detection_fact_id=uuid.uuid4() if detection_kind is not None else None,
            detection_fact=detection_fact,
            created_at=datetime.now(UTC),
        )

    monkeypatch.setattr(sects_api.settings, "exploration_route_traversal_enabled", True)
    monkeypatch.setattr(sects_api.settings, "perception_detection_enabled", False)
    monkeypatch.setattr(sects_api, "get_visible_site_for_sect", _visible_site)
    monkeypatch.setattr(sects_api, "record_exploration_route", _record)
    app.dependency_overrides[dependencies.get_current_principal] = _principal
    app.dependency_overrides[dependencies.get_session] = _SourceSession
    app.dependency_overrides[dependencies.get_auth_service] = _AuthService
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                f"/api/v1/sects/{sect_id}/historical-sites/{site_id}/routes", json={}
            )
            assert response.status_code == 201
            assert captured == {
                "sect_id": sect_id,
                "site_id": site_id,
                "author_player_id": player_id,
                "detection_kind": None,
                "detection_threshold": None,
                "detection_fact": None,
            }

            disabled = await client.post(
                f"/api/v1/sects/{sect_id}/historical-sites/{site_id}/routes",
                json={"detection_kind": "clue"},
            )
            assert disabled.status_code == 404
            assert disabled.json()["error"]["code"] == "FEATURE_NOT_FOUND"

            monkeypatch.setattr(sects_api.settings, "perception_detection_enabled", True)
            unavailable = await client.post(
                f"/api/v1/sects/{sect_id}/historical-sites/{site_id}/routes",
                json={"detection_kind": "clue"},
            )
            assert unavailable.status_code == 409
            assert unavailable.json()["error"]["code"] == "DETECTION_RULE_UNAVAILABLE"
            assert "subject_id" not in unavailable.text
            assert captured["detection_kind"] is None

            override = await client.post(
                f"/api/v1/sects/{sect_id}/historical-sites/{site_id}/routes",
                json={"detection_kind": "clue", "detection_threshold": 0},
            )
            assert override.status_code == 422

            source.payload["site_origin_facts"]["perception_difficulty"] = 37
            clue = await client.post(
                f"/api/v1/sects/{sect_id}/historical-sites/{site_id}/routes",
                json={"detection_kind": "clue"},
            )
            assert clue.status_code == 201
            assert captured["detection_threshold"] == 37
            assert captured["detection_fact"]["fact_type"] == "site_origin_record"

            source.kind = "historical_site.hazard_recorded"
            source.payload = {"site_hazard_facts": {
                "site_id": str(site.id),
                "subject_id": str(site.source_subject_id),
                "region_id": str(site.region_id),
                "origin_sect_id": str(sect_id),
                "visibility_scope": "private",
                "public_exposure": False,
                "hazard_type": "unstable_passage",
                "active": True,
                "perception_difficulty": 61,
            }}
            hazard = await client.post(
                f"/api/v1/sects/{sect_id}/historical-sites/{site_id}/routes",
                json={"detection_kind": "hazard"},
            )
            assert hazard.status_code == 201
            assert captured["detection_threshold"] == 61
            assert captured["detection_fact"]["fact_type"] == "active_site_hazard"
            source.payload["site_hazard_facts"]["active"] = False
            inactive = await client.post(
                f"/api/v1/sects/{sect_id}/historical-sites/{site_id}/routes",
                json={"detection_kind": "hazard"},
            )
            assert inactive.status_code == 409
            assert inactive.json()["error"]["code"] == "DETECTION_RULE_UNAVAILABLE"

            site.resolution_profile = None
            rejected = await client.post(
                f"/api/v1/sects/{sect_id}/historical-sites/{site_id}/routes", json={}
            )
            assert rejected.status_code == 409
            assert rejected.json()["error"]["code"] == "SITE_NOT_EXPEDITION_READY"
    finally:
        app.dependency_overrides.clear()
