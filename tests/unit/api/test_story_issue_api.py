from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from types import SimpleNamespace

import pytest
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError

import wuxia.api.public as public_api
import wuxia.api.v1.sects as sects_api
from wuxia.api import dependencies
from wuxia.api.schemas import FoundingSituationResponseRequest
from wuxia.application.auth_service import Principal
from wuxia.core.api_errors import ApiError
from wuxia.domain.events.models import EventType
from wuxia.domain.story_prioritization import (
    StoryCharacterUpdate,
    StoryIssueCandidate,
    StoryIssueSelection,
    StoryThread,
    StoryThreadStatus,
)
from wuxia.main import app


class _AuthServiceNoop:
    async def ensure_sect_owner(self, *, player_id: uuid.UUID, sect_id: uuid.UUID) -> None:
        return


class _UnusedSession:
    pass


def test_founding_request_schema_enforces_review_lifecycle() -> None:
    base = {
        "sect_id": uuid.uuid4(),
        "schema_version": 1,
        "situation_key": "founding.courtyard_record.v1",
        "root_event_id": uuid.uuid4(),
    }
    with pytest.raises(ValidationError):
        FoundingSituationResponseRequest(
            **base,
            response_kind="defer_for_review",
            review_disposition="dispute_preserved",
        )
    completed = FoundingSituationResponseRequest(
        **base,
        response_kind="complete_review",
    )
    dispute_preserved = FoundingSituationResponseRequest(
        **base,
        response_kind="dispute_preserved",
    )

    assert completed.review_disposition is None
    assert dispute_preserved.response_kind == "dispute_preserved"


@pytest.fixture(autouse=True)
def _enable_story_issue_validation(monkeypatch):
    monkeypatch.setattr(sects_api.settings, "story_issues_enabled", True)


@pytest.mark.asyncio
async def test_story_issue_interactions_are_allowlisted_and_exclude_prose(monkeypatch) -> None:
    calls = []
    monkeypatch.setattr(
        sects_api, "_record_engagement_event", lambda **kwargs: calls.append(kwargs)
    )
    monkeypatch.setattr(sects_api.settings, "enable_server_telemetry", True)

    async def principal() -> Principal:
        return Principal(
            user_id=uuid.uuid4(), player_id=uuid.uuid4(), session_id=uuid.uuid4(), jti=uuid.uuid4()
        )

    app.dependency_overrides[dependencies.get_current_principal] = principal
    app.dependency_overrides[dependencies.get_session] = _UnusedSession
    app.dependency_overrides[dependencies.get_auth_service] = _AuthServiceNoop
    payload = {
        "snapshot_id": str(uuid.uuid4()),
        "policy_version": "story-issue-v1",
        "interaction": "comprehension_unclear",
    }
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            path = f"/api/v1/sects/{uuid.uuid4()}/story-issue/interactions"
            response = await client.post(path, json=payload)
            assert response.status_code == 200
            assert response.json() == {"recorded": True}
            assert (
                await client.post(path, json={**payload, "interaction": "story_resolved"})
            ).status_code == 422
            assert (
                await client.post(path, json={**payload, "prose": "private text"})
            ).status_code == 422
        assert len(calls) == 1
        assert calls[0]["event_type"] == "story_issue_comprehension_unclear"
        assert calls[0]["metadata"] == {
            "snapshot_id": payload["snapshot_id"],
            "policy_version": "story-issue-v1",
        }
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_founding_response_route_checks_owner_and_forwards_typed_command(monkeypatch) -> None:
    calls: list[dict[str, object]] = []
    sect_id, actor_id, root_event_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()

    async def allow_owner(**kwargs) -> None:
        calls.append({"ownership": kwargs})

    class _FoundingService:
        def __init__(self, session) -> None:
            calls.append({"session": session})

        async def record_response(self, **kwargs):
            calls.append({"service": kwargs})
            now = datetime.now(tz=UTC)
            return {
                "sect_id": sect_id,
                "player_id": actor_id,
                "action": "founding_response",
                "cost": 0,
                "momentum_before": 0,
                "momentum_after": 0,
                "qi_current": 0,
                "momentum_current": 0,
                "occurred_at": now,
                "event_id": uuid.uuid4(),
                "status": "resolved",
            }

    monkeypatch.setattr(public_api, "enforce_sect_ownership", allow_owner)
    monkeypatch.setattr(public_api, "FoundingSituationService", _FoundingService)
    principal = Principal(
        user_id=uuid.uuid4(), player_id=actor_id, session_id=uuid.uuid4(), jti=uuid.uuid4()
    )
    payload = FoundingSituationResponseRequest(
        sect_id=sect_id,
        schema_version=1,
        situation_key="founding.courtyard_record.v1",
        root_event_id=root_event_id,
        response_kind="defer_for_review",
    )
    session = _UnusedSession()

    result = await public_api.record_founding_situation_response(
        payload=payload,
        session=session,
        principal=principal,
        auth_service=_AuthServiceNoop(),
        idempotency_key="founding-api-001",
    )

    assert result.cost == 0
    assert calls[0]["ownership"]["sect_id"] == sect_id
    forwarded = next(call["service"] for call in calls if "service" in call)
    assert forwarded["actor_id"] == actor_id
    assert forwarded["sect_id"] == sect_id
    assert forwarded["response"].root_event_id == root_event_id
    assert forwarded["response"].response_kind == "defer_for_review"
    assert forwarded["idempotency_key"] == "founding-api-001"


@pytest.mark.asyncio
async def test_founding_response_route_rejects_non_owner_before_service(monkeypatch) -> None:
    service_constructed = False
    sect_id = uuid.uuid4()

    async def reject_owner(**_kwargs) -> None:
        raise ApiError(code="FORBIDDEN", message="Sect is not owned by this player.", status=403)

    class _UnexpectedService:
        def __init__(self, _session) -> None:
            nonlocal service_constructed
            service_constructed = True

    monkeypatch.setattr(public_api, "enforce_sect_ownership", reject_owner)
    monkeypatch.setattr(public_api, "FoundingSituationService", _UnexpectedService)
    payload = FoundingSituationResponseRequest(
        sect_id=sect_id,
        schema_version=1,
        situation_key="founding.courtyard_record.v1",
        root_event_id=uuid.uuid4(),
        response_kind="record_both_accounts",
    )

    with pytest.raises(ApiError, match="not owned"):
        await public_api.record_founding_situation_response(
            payload=payload,
            session=_UnusedSession(),
            principal=Principal(
                user_id=uuid.uuid4(),
                player_id=uuid.uuid4(),
                session_id=uuid.uuid4(),
                jti=uuid.uuid4(),
            ),
            auth_service=_AuthServiceNoop(),
            idempotency_key="founding-api-non-owner-001",
        )

    assert not service_constructed


@pytest.mark.asyncio
async def test_founding_response_route_is_default_off(monkeypatch) -> None:
    monkeypatch.setattr(public_api.settings, "story_issues_enabled", False)

    class _UnexpectedService:
        def __init__(self, _session) -> None:
            raise AssertionError("Feature gate must run before service construction.")

    monkeypatch.setattr(public_api, "FoundingSituationService", _UnexpectedService)
    payload = FoundingSituationResponseRequest(
        sect_id=uuid.uuid4(),
        schema_version=1,
        situation_key="founding.courtyard_record.v1",
        root_event_id=uuid.uuid4(),
        response_kind="record_both_accounts",
    )

    with pytest.raises(ApiError, match="Story Issues are not enabled"):
        await public_api.record_founding_situation_response(
            payload=payload,
            session=_UnusedSession(),
            principal=Principal(
                user_id=uuid.uuid4(),
                player_id=uuid.uuid4(),
                session_id=uuid.uuid4(),
                jti=uuid.uuid4(),
            ),
            auth_service=_AuthServiceNoop(),
            idempotency_key="founding-feature-off-001",
        )


@pytest.mark.asyncio
async def test_story_issue_default_off_blocks_reads_before_query(monkeypatch) -> None:
    monkeypatch.setattr(sects_api.settings, "story_issues_enabled", False)

    async def principal() -> Principal:
        return Principal(
            user_id=uuid.uuid4(), player_id=uuid.uuid4(), session_id=uuid.uuid4(), jti=uuid.uuid4()
        )

    app.dependency_overrides[dependencies.get_current_principal] = principal
    app.dependency_overrides[dependencies.get_session] = _UnusedSession
    app.dependency_overrides[dependencies.get_auth_service] = _AuthServiceNoop
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(f"/api/v1/sects/{uuid.uuid4()}/story-issue")
        assert response.status_code == 404
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_story_issue_endpoint_returns_bounded_source_linked_projection(monkeypatch) -> None:
    sect_id = uuid.uuid4()
    thread_id = uuid.uuid4()
    root_event_id = uuid.uuid4()
    latest_event_id = uuid.uuid4()
    participant_id = uuid.uuid4()
    update_agent_id = uuid.uuid4()
    occurred_at = datetime(2026, 11, 2, 12, 0, tzinfo=UTC)
    thread = StoryThread(
        thread_id=thread_id,
        sect_id=sect_id,
        status=StoryThreadStatus.ACTIVE,
        root_event_id=root_event_id,
        source_event_ids=(root_event_id, latest_event_id),
        participant_ids=(participant_id,),
        unresolved_question="What changes after this event?",
        unresolved_consequence_event_id=root_event_id,
        opened_simulation_date=date(2026, 11, 1),
        last_advanced_simulation_date=date(2026, 11, 2),
    )
    candidate = StoryIssueCandidate(
        thread=thread,
        human_stakes=5,
        consequence_visibility=80,
        relationship_impact=12,
        continuity=1,
        novelty=0,
        latest_event_id=latest_event_id,
        latest_event_at=occurred_at,
    )
    selection = StoryIssueSelection(
        snapshot_id=uuid.uuid4(),
        as_of_simulation_date=date(2026, 11, 2),
        policy_version="story-issue-v1",
        main_story=candidate,
        secondary_stories=(),
        character_updates=(
            StoryCharacterUpdate(
                agent_id=update_agent_id,
                source_event_id=uuid.uuid4(),
                occurred_at=occurred_at,
            ),
        ),
    )
    event = SimpleNamespace(
        id=latest_event_id,
        event_type=EventType.CONFLICT,
        occurred_at=occurred_at,
    )

    async def _principal() -> Principal:
        return Principal(
            user_id=uuid.uuid4(), player_id=uuid.uuid4(), session_id=uuid.uuid4(), jti=uuid.uuid4()
        )

    async def _snapshot(_session, *, sect_id: uuid.UUID):
        assert sect_id == expected_sect_id
        return SimpleNamespace(
            selection=selection,
            latest_events={latest_event_id: event},
            source_event_ids_by_thread={thread_id: (root_event_id, latest_event_id)},
        )

    expected_sect_id = sect_id
    monkeypatch.setattr(sects_api, "get_story_issue_snapshot", _snapshot)
    app.dependency_overrides[dependencies.get_current_principal] = _principal
    app.dependency_overrides[dependencies.get_session] = _UnusedSession
    app.dependency_overrides[dependencies.get_auth_service] = _AuthServiceNoop
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(f"/api/v1/sects/{sect_id}/story-issue")
        assert response.status_code == 200
        payload = response.json()
        assert payload["as_of_simulation_date"] == "2026-11-02"
        assert payload["policy_version"] == "story-issue-v1"
        assert payload["main_story"]["thread_id"] == str(thread_id)
        assert payload["main_story"]["root_event_id"] == str(root_event_id)
        assert payload["main_story"]["source_event_ids"] == [
            str(root_event_id),
            str(latest_event_id),
        ]
        assert payload["main_story"]["participant_ids"] == [str(participant_id)]
        assert payload["main_story"]["latest_event_type"] == "conflict"
        assert payload["character_updates"][0]["agent_id"] == str(update_agent_id)
        assert "human_stakes" not in payload["main_story"]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_story_issue_endpoint_checks_ownership_before_reading(monkeypatch) -> None:
    sect_id = uuid.uuid4()

    class _DeniedAuthService:
        async def ensure_sect_owner(self, *, player_id: uuid.UUID, sect_id: uuid.UUID) -> None:
            raise ApiError(code="AUTH_FORBIDDEN", message="not owner", status=403)

    async def _principal() -> Principal:
        return Principal(
            user_id=uuid.uuid4(), player_id=uuid.uuid4(), session_id=uuid.uuid4(), jti=uuid.uuid4()
        )

    async def _unexpected_read(*_args, **_kwargs):
        raise AssertionError("Story Issue projection must not be queried before ownership succeeds")

    monkeypatch.setattr(sects_api, "get_story_issue_snapshot", _unexpected_read)
    app.dependency_overrides[dependencies.get_current_principal] = _principal
    app.dependency_overrides[dependencies.get_session] = _UnusedSession
    app.dependency_overrides[dependencies.get_auth_service] = _DeniedAuthService
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(f"/api/v1/sects/{sect_id}/story-issue")
        assert response.status_code == 403
    finally:
        app.dependency_overrides.clear()
