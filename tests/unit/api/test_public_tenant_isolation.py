from __future__ import annotations

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from fastapi import Response
from httpx import ASGITransport, AsyncClient

from wuxia.api import dependencies, public
from wuxia.application.auth_service import Principal
from wuxia.domain.agents.models import CultivationStage
from wuxia.domain.sect.models import SectTier
from wuxia.infrastructure.database.orm.player_mutation_idempotency import (
    PlayerMutationIdempotencyORM,
)
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.main import app


class _AgentQueryStub:
    def __init__(self, expected_player_id: uuid.UUID) -> None:
        self.expected_player_id = expected_player_id

    async def list_agents(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID | None,
        limit: int,
        offset: int,
    ) -> list[SimpleNamespace]:
        assert sect_id is None
        assert player_id == self.expected_player_id
        return [
            SimpleNamespace(
                id=uuid.uuid4(),
                sect_id=uuid.uuid4(),
                name="Lin Mei",
                cultivation_stage=CultivationStage.FOUNDATION,
                qi_affinity=1.1,
                loyalty=0.8,
                traits=[],
                goals=[],
                created_at=datetime.now(tz=UTC),
            )
        ]


class _PlayerQueryStub:
    def __init__(self, expected_player_id: uuid.UUID) -> None:
        self.expected_player_id = expected_player_id

    async def get_player(
        self,
        *,
        player_id: uuid.UUID | None,
        username: str | None,
    ) -> SimpleNamespace:
        assert username is None
        assert player_id == self.expected_player_id
        return SimpleNamespace(
            id=self.expected_player_id,
            username="owner",
            email="owner@example.com",
            created_at=datetime.now(tz=UTC),
            last_active_at=datetime.now(tz=UTC),
            sects=[
                SimpleNamespace(
                    id=uuid.uuid4(),
                    name="Owner Sect",
                    tier=SectTier.MORTAL,
                    qi_current=100.0,
                    qi_lifetime_total=150.0,
                    momentum_current=40.0,
                    momentum_cap=100.0,
                    founding_responses_completed=6,
                    evolution_identity_summary={
                        "dominant_masteries": ["scholar", "diplomacy"],
                        "composite_identity": "Imperial Advisors",
                        "stage": "strong",
                    },
                )
            ],
        )


class _AuthServiceNoop:
    async def ensure_sect_owner(
        self, *, player_id: uuid.UUID, sect_id: uuid.UUID
    ) -> None:  # pragma: no cover
        return

    async def ensure_agent_owner(
        self, *, player_id: uuid.UUID, agent_id: uuid.UUID
    ) -> None:  # pragma: no cover
        return


@pytest.mark.asyncio
@pytest.mark.parametrize("field", ["target_agent_id", "event_id"])
@pytest.mark.parametrize("value", [{"invalid": True}, 0, False, {}, [], ""])
async def test_active_action_rejects_malformed_stored_uuid(field: str, value: object) -> None:
    class _Repository:
        async def list_active(self, **kwargs):
            return [
                SimpleNamespace(
                    response_payload={field: value},
                    id=uuid.uuid4(),
                    sect_id=uuid.uuid4(),
                    status="submitted",
                    timing_era="short",
                    created_at=datetime.now(UTC),
                    expected_return_at=None,
                    completed_at=None,
                )
            ]

    with pytest.raises(ValueError):
        await public.list_active_sect_actions(
            sect_id=uuid.uuid4(),
            response=Response(),
            repository=_Repository(),
            principal=SimpleNamespace(player_id=uuid.uuid4()),
            auth_service=_AuthServiceNoop(),
        )


class _ChronicleQueryStub:
    def __init__(self, expected_player_id: uuid.UUID, stories: list[SimpleNamespace]) -> None:
        self.expected_player_id = expected_player_id
        self.stories = stories

    async def list_chronicle(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID | None,
        limit: int,
        offset: int,
    ) -> list[SimpleNamespace]:
        assert player_id == self.expected_player_id
        assert sect_id is None
        assert limit == 50
        assert offset == 0
        return self.stories


class _NotificationSessionStub:
    def __init__(
        self, rows: list[tuple[SimpleNamespace, str]], unread_count: int | None = None
    ) -> None:
        self._rows = rows
        self._unread_count = unread_count if unread_count is not None else len(rows)
        self._states_by_event_id: dict[uuid.UUID, SimpleNamespace] = {}
        self._mutation_records: dict[tuple[uuid.UUID, str, str], PlayerMutationIdempotencyORM] = {}
        self.engagement_event_types: list[str] = []
        self.player = SimpleNamespace(id=uuid.UUID(int=1), arrival_letter_completed_at=None)

    async def get(self, model, ident):
        if model is PlayerORM and ident == self.player.id:
            return self.player
        return None

    async def execute(self, query, *args, **kwargs):
        class _Result:
            def __init__(self, rows):
                self._rows = rows

            def all(self):
                return self._rows

            def first(self):
                return self._rows[0] if self._rows else None

        query_text = str(query)
        if "pg_advisory_xact_lock" in query_text:
            return _Result([])
        if "LEFT OUTER JOIN" in query_text and "player_notifications" in query_text:
            result_rows = []
            for event, sect_name in self._rows:
                state = self._states_by_event_id.get(event.id)
                if (
                    state is not None
                    and getattr(state, "dismissed_at", None) is not None
                    and "dismissed_at IS NULL" in query_text
                ):
                    continue
                result_rows.append((event, sect_name, state))
            return _Result(result_rows)
        if "FROM events JOIN sects" in query_text and "events.id =" in query_text:
            return _Result(self._rows[:1])
        return _Result(self._rows)

    async def scalar(self, query):
        query_text = str(query)
        entity = getattr(query, "column_descriptions", [{}])[0].get("entity")
        if entity is PlayerMutationIdempotencyORM:
            params = query.compile().params
            key = (params["player_id_1"], params["operation_1"], params["idempotency_key_1"])
            return self._mutation_records.get(key)
        if "count(" in query_text:
            return self._unread_count
        for event, _sect_name in self._rows:
            if str(event.id) in query_text:
                return self._states_by_event_id.get(event.id)
        return None

    def add(self, obj):
        if isinstance(obj, PlayerMutationIdempotencyORM):
            key = (obj.player_id, obj.operation, obj.idempotency_key)
            self._mutation_records[key] = obj
            return
        event_type = getattr(obj, "event_type", None)
        if isinstance(event_type, str):
            self.engagement_event_types.append(event_type)
            return
        event_id = getattr(obj, "event_id", None)
        if isinstance(event_id, uuid.UUID):
            if getattr(obj, "id", None) is None:
                obj.id = uuid.uuid4()
            self._states_by_event_id[event_id] = obj

    async def flush(self):
        return None


@pytest.mark.asyncio
async def test_agents_omitted_sect_id_are_scoped_to_authenticated_player() -> None:
    owner_player_id = uuid.uuid4()

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    def _agent_query_override() -> _AgentQueryStub:
        return _AgentQueryStub(expected_player_id=owner_player_id)

    def _auth_service_override() -> _AuthServiceNoop:
        return _AuthServiceNoop()

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_agent_query_service] = _agent_query_override
    app.dependency_overrides[dependencies.get_auth_service] = _auth_service_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/agents")
        assert response.status_code == 200
        body = response.json()
        assert len(body) == 1
        assert body[0]["name"] == "Lin Mei"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_public_routes_are_single_mounted_under_v1() -> None:
    owner_player_id = uuid.uuid4()

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    def _agent_query_override() -> _AgentQueryStub:
        return _AgentQueryStub(expected_player_id=owner_player_id)

    def _auth_service_override() -> _AuthServiceNoop:
        return _AuthServiceNoop()

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_agent_query_service] = _agent_query_override
    app.dependency_overrides[dependencies.get_auth_service] = _auth_service_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/agents")
            assert response.status_code == 200
            assert response.json()[0]["name"] == "Lin Mei"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_legacy_public_paths_redirect_to_v1() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        for legacy_path, canonical_path in {
            "/player": "/api/v1/player",
            "/notifications": "/api/v1/notifications",
            "/agents": "/api/v1/agents",
            "/events": "/api/v1/events",
            "/chronicle": "/api/v1/chronicle",
            "/steps": "/api/v1/steps",
            "/allocate-qi": "/api/v1/allocate-qi",
            "/relationships/interactions": "/api/v1/relationships/interactions",
        }.items():
            response = await client.get(legacy_path, follow_redirects=False)
            assert response.status_code == 307
            assert response.headers["location"] == canonical_path


@pytest.mark.asyncio
async def test_player_endpoint_ignores_foreign_player_selector() -> None:
    owner_player_id = uuid.uuid4()
    foreign_player_id = uuid.uuid4()

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    def _player_query_override() -> _PlayerQueryStub:
        return _PlayerQueryStub(expected_player_id=owner_player_id)

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_player_query_service] = _player_query_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(f"/api/v1/player?player_id={foreign_player_id}")
        assert response.status_code == 200
        body = response.json()
        assert body["id"] == str(owner_player_id)
        assert body["username"] == "owner"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_player_endpoint_exposes_sect_identity_summary() -> None:
    owner_player_id = uuid.uuid4()

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    def _player_query_override() -> _PlayerQueryStub:
        return _PlayerQueryStub(expected_player_id=owner_player_id)

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_player_query_service] = _player_query_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/player")
        assert response.status_code == 200
        body = response.json()
        assert body["sects"][0]["identity_summary"]["composite_identity"] == "Imperial Advisors"
        assert body["sects"][0]["identity_summary"]["dominant_masteries"] == [
            "scholar",
            "diplomacy",
        ]
        assert body["sects"][0]["identity_trend"]["direction"] == "emerging"
        assert (
            "composite identity forming" in body["sects"][0]["identity_trend"]["headline"].lower()
        )
        assert body["sects"][0]["identity_trend"]["source"] == "summary"
        assert body["sects"][0]["founding_responses_completed"] == 6
        assert body["sects"][0]["prestige"] is None
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_notifications_endpoint_returns_sect_evolution_inbox_items() -> None:
    owner_player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    now = datetime.now(tz=UTC)
    rows = [
        (
            SimpleNamespace(
                id=uuid.uuid4(),
                sect_id=sect_id,
                occurred_at=now,
                context={
                    "system": "sect_evolution",
                    "summary": "Sect identity recognized as Imperial Advisors.",
                    "stage": "discovered",
                    "prior_stage": None,
                    "discovery_type": "composite",
                    "is_drift": False,
                    "composite_identity": "Imperial Advisors",
                },
            ),
            "Owner Sect",
        ),
        (
            SimpleNamespace(
                id=uuid.uuid4(),
                sect_id=sect_id,
                occurred_at=now,
                context={
                    "system": "sect_evolution",
                    "summary": "Sect mastery in sword recedes from public recognition.",
                    "stage": "strong",
                    "prior_stage": "discovered",
                    "discovery_type": "mastery_drift",
                    "is_drift": True,
                    "mastery": "sword",
                },
            ),
            "Owner Sect",
        ),
    ]

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    async def _session_override() -> _NotificationSessionStub:
        return _NotificationSessionStub(rows)

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_session] = _session_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/notifications?limit=10")
        assert response.status_code == 200
        body = response.json()
        assert len(body) == 2
        assert body[0]["sect_name"] == "Owner Sect"
        assert body[0]["headline"] == "Owner Sect has evolved into the Imperial Advisors path."
        assert body[1]["is_drift"] is True
        assert body[1]["headline"] == "Owner Sect is drifting from sword."
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_notifications_endpoint_supports_page_and_page_size_defaults() -> None:
    owner_player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    now = datetime.now(tz=UTC)
    rows = [
        (
            SimpleNamespace(
                id=uuid.uuid4(),
                sect_id=sect_id,
                occurred_at=now,
                context={
                    "system": "sect_evolution",
                    "summary": "Sect identity recognized as Imperial Advisors.",
                    "stage": "discovered",
                    "prior_stage": None,
                    "discovery_type": "composite",
                    "is_drift": False,
                    "composite_identity": "Imperial Advisors",
                },
            ),
            "Owner Sect",
        )
    ]

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    async def _session_override() -> _NotificationSessionStub:
        return _NotificationSessionStub(rows)

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_session] = _session_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/notifications?page=1&page_size=25")
        assert response.status_code == 200
        body = response.json()
        assert len(body) == 1
        assert body[0]["sect_name"] == "Owner Sect"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_chronicle_endpoint_records_open_telemetry(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(dependencies.settings, "enable_server_telemetry", True)
    owner_player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    event_id = uuid.uuid4()
    now = datetime.now(tz=UTC)
    session = _NotificationSessionStub([])
    stories = [
        SimpleNamespace(
            id=uuid.uuid4(),
            event_id=event_id,
            sect_id=sect_id,
            narrative="The sect archives a meaningful day.",
            generation_mode="llm",
            used_fallback=False,
            prompt_tokens=120,
            completion_tokens=80,
            model_deployment="gpt-story",
            generated_at=now,
            event=None,
        )
    ]

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    def _chronicle_query_override() -> _ChronicleQueryStub:
        return _ChronicleQueryStub(expected_player_id=owner_player_id, stories=stories)

    async def _session_override() -> _NotificationSessionStub:
        return session

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_chronicle_query_service] = _chronicle_query_override
    app.dependency_overrides[dependencies.get_session] = _session_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/chronicle")

        assert response.status_code == 200
        assert len(response.json()) == 1
        assert response.json()[0]["generation_mode"] == "llm"
        assert response.json()[0]["used_fallback"] is False
        assert session.engagement_event_types == ["chronicle_open"]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_relationship_history_records_view_telemetry(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(dependencies.settings, "enable_server_telemetry", True)
    owner_player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    source_agent_id = uuid.uuid4()
    target_agent_id = uuid.uuid4()
    session = _NotificationSessionStub([])

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    class _RelationshipServiceStub:
        async def list_history(
            self,
            *,
            sect_id: uuid.UUID,
            source_agent_id: uuid.UUID | None,
            target_agent_id: uuid.UUID | None,
            limit: int,
            offset: int,
        ) -> list[SimpleNamespace]:
            assert sect_id == sect_id
            assert source_agent_id == source_agent_id
            assert target_agent_id == target_agent_id
            assert limit == 50
            assert offset == 0
            return [
                SimpleNamespace(
                    id=uuid.uuid4(),
                    sect_id=sect_id,
                    source_agent_id=source_agent_id,
                    target_agent_id=target_agent_id,
                    relationship_event_id=uuid.uuid4(),
                    interaction_kind="teaching_exchange",
                    score_before=18,
                    score_after=32,
                    delta=14,
                    old_type="distant",
                    new_type="respectful",
                    story_hook="A difficult lesson settled the room.",
                    occurred_at=datetime.now(tz=UTC),
                )
            ]

    async def _session_override() -> _NotificationSessionStub:
        return session

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_session] = _session_override
    app.dependency_overrides[dependencies.get_relationship_service] = lambda: (
        _RelationshipServiceStub()
    )
    app.dependency_overrides[dependencies.get_auth_service] = lambda: _AuthServiceNoop()

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get(
                "/api/v1/relationships/history",
                params={
                    "sect_id": str(sect_id),
                    "source_agent_id": str(source_agent_id),
                    "target_agent_id": str(target_agent_id),
                },
            )

        assert response.status_code == 200
        assert len(response.json()) == 1
        assert session.engagement_event_types == ["relationship_history_loaded"]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_chronicle_endpoint_skips_telemetry_when_disabled() -> None:
    owner_player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    event_id = uuid.uuid4()
    now = datetime.now(tz=UTC)
    session = _NotificationSessionStub([])
    stories = [
        SimpleNamespace(
            id=uuid.uuid4(),
            event_id=event_id,
            sect_id=sect_id,
            narrative="The sect archives a meaningful day.",
            prompt_tokens=120,
            completion_tokens=80,
            model_deployment="gpt-story",
            generated_at=now,
            event=None,
        )
    ]

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    def _chronicle_query_override() -> _ChronicleQueryStub:
        return _ChronicleQueryStub(expected_player_id=owner_player_id, stories=stories)

    async def _session_override() -> _NotificationSessionStub:
        return session

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_chronicle_query_service] = _chronicle_query_override
    app.dependency_overrides[dependencies.get_session] = _session_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/chronicle")

        assert response.status_code == 200
        assert len(response.json()) == 1
        assert session.engagement_event_types == []
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_arrival_letter_completion_replays_original_response() -> None:
    owner_player_id = uuid.uuid4()
    session = _NotificationSessionStub([], unread_count=0)
    session.player.id = owner_player_id

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    async def _session_override() -> _NotificationSessionStub:
        return session

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_session] = _session_override
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            headers = {"Idempotency-Key": "arrival-letter-replay-001"}
            first = await client.post("/api/v1/player/onboarding/arrival-letter", headers=headers)
            first_payload = first.json()
            # Simulate the caller losing the successful response and retrying the same key.
            replay = await client.post("/api/v1/player/onboarding/arrival-letter", headers=headers)

        assert first.status_code == 200
        assert replay.status_code == 200
        assert replay.json() == first_payload
        assert session.player.arrival_letter_completed_at.isoformat().replace(
            "+00:00", "Z"
        ) == first_payload["completed_at"].replace("+00:00", "Z")
        assert len(session._mutation_records) == 1
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_arrival_letter_completion_requires_idempotency_key() -> None:
    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(), player_id=uuid.uuid4(), session_id=uuid.uuid4(), jti=uuid.uuid4()
        )

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post("/api/v1/player/onboarding/arrival-letter")
        assert response.status_code == 422
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_notification_summary_acknowledge_and_dismiss_flow() -> None:
    owner_player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    event_id = uuid.uuid4()
    now = datetime.now(tz=UTC)
    session = _NotificationSessionStub(
        [
            (
                SimpleNamespace(
                    id=event_id,
                    sect_id=sect_id,
                    occurred_at=now,
                    context={
                        "system": "sect_evolution",
                        "summary": "Sect identity recognized as Imperial Advisors.",
                        "stage": "discovered",
                        "prior_stage": None,
                        "discovery_type": "composite",
                        "is_drift": False,
                        "composite_identity": "Imperial Advisors",
                    },
                ),
                "Owner Sect",
            )
        ],
        unread_count=1,
    )

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    async def _session_override() -> _NotificationSessionStub:
        return session

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_session] = _session_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            summary_response = await client.get("/api/v1/notifications/summary")
            acknowledge_response = await client.post(
                f"/api/v1/notifications/{event_id}/acknowledge",
                headers={"Idempotency-Key": "notice-ack-key-001"},
            )
            dismiss_response = await client.post(
                f"/api/v1/notifications/{event_id}/dismiss",
                headers={"Idempotency-Key": "notice-dismiss-key-001"},
            )
            acknowledge_replay = await client.post(
                f"/api/v1/notifications/{event_id}/acknowledge",
                headers={"Idempotency-Key": "notice-ack-key-001"},
            )
            acknowledge_conflict = await client.post(
                f"/api/v1/notifications/{uuid.uuid4()}/acknowledge",
                headers={"Idempotency-Key": "notice-ack-key-001"},
            )
        assert summary_response.status_code == 200
        assert summary_response.json()["unread_count"] == 1
        assert acknowledge_response.status_code == 200
        assert acknowledge_response.json()["event_id"] == str(event_id)
        assert acknowledge_response.json()["acknowledged_at"] is not None
        assert dismiss_response.status_code == 200
        assert dismiss_response.json()["dismissed_at"] is not None
        assert dismiss_response.json()["acknowledged_at"] is not None
        assert acknowledge_replay.status_code == 200
        assert acknowledge_replay.json() == acknowledge_response.json()
        assert acknowledge_conflict.status_code == 409
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_notification_mutation_requires_idempotency_key() -> None:
    event_id = uuid.uuid4()

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(), player_id=uuid.uuid4(), session_id=uuid.uuid4(), jti=uuid.uuid4()
        )

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            single = await client.post(f"/api/v1/notifications/{event_id}/acknowledge")
            batch = await client.post(
                "/api/v1/notifications/dismiss/batch", json={"event_ids": [str(event_id)]}
            )
        assert single.status_code == 422
        assert batch.status_code == 422
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_notification_batch_acknowledge_and_dismiss_flow() -> None:
    owner_player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    first_event_id = uuid.uuid4()
    second_event_id = uuid.uuid4()
    now = datetime.now(tz=UTC)
    session = _NotificationSessionStub(
        [
            (
                SimpleNamespace(
                    id=first_event_id,
                    sect_id=sect_id,
                    occurred_at=now,
                    context={
                        "system": "sect_evolution",
                        "summary": "Sect identity recognized as Imperial Advisors.",
                        "stage": "discovered",
                        "prior_stage": None,
                        "discovery_type": "composite",
                        "is_drift": False,
                        "composite_identity": "Imperial Advisors",
                    },
                ),
                "Owner Sect",
            ),
            (
                SimpleNamespace(
                    id=second_event_id,
                    sect_id=sect_id,
                    occurred_at=now,
                    context={
                        "system": "sect_evolution",
                        "summary": "Sect mastery in sword recedes from public recognition.",
                        "stage": "strong",
                        "prior_stage": "discovered",
                        "discovery_type": "mastery_drift",
                        "is_drift": True,
                        "mastery": "sword",
                    },
                ),
                "Owner Sect",
            ),
        ],
        unread_count=2,
    )

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    async def _session_override() -> _NotificationSessionStub:
        return session

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_session] = _session_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            acknowledge_response = await client.post(
                "/api/v1/notifications/acknowledge/batch",
                json={
                    "event_ids": [str(first_event_id), str(first_event_id), str(second_event_id)]
                },
                headers={"Idempotency-Key": "notice-batch-ack-key-001"},
            )
            dismiss_response = await client.post(
                "/api/v1/notifications/dismiss/batch",
                json={"event_ids": [str(first_event_id), str(second_event_id)]},
                headers={"Idempotency-Key": "notice-batch-dismiss-key-001"},
            )
            acknowledge_replay = await client.post(
                "/api/v1/notifications/acknowledge/batch",
                json={"event_ids": [str(second_event_id), str(first_event_id)]},
                headers={"Idempotency-Key": "notice-batch-ack-key-001"},
            )
            acknowledge_conflict = await client.post(
                "/api/v1/notifications/acknowledge/batch",
                json={"event_ids": [str(first_event_id)]},
                headers={"Idempotency-Key": "notice-batch-ack-key-001"},
            )

        assert acknowledge_response.status_code == 200
        acknowledge_body = acknowledge_response.json()
        assert acknowledge_body["requested_count"] == 3
        assert acknowledge_body["updated_count"] == 2
        assert acknowledge_body["missing_count"] == 0
        assert acknowledge_body["missing_event_ids"] == []
        assert acknowledge_body["updated"][0]["event_id"] == str(first_event_id)
        assert acknowledge_body["updated"][0]["acknowledged_at"] is not None

        assert dismiss_response.status_code == 200
        dismiss_body = dismiss_response.json()
        assert dismiss_body["requested_count"] == 2
        assert dismiss_body["updated_count"] == 2
        assert dismiss_body["missing_count"] == 0
        assert len(dismiss_body["updated"]) == 2
        for row in dismiss_body["updated"]:
            assert row["dismissed_at"] is not None
            assert row["acknowledged_at"] is not None
        assert acknowledge_replay.status_code == 200
        assert acknowledge_replay.json() == acknowledge_body
        assert acknowledge_conflict.status_code == 409
    finally:
        app.dependency_overrides.clear()
