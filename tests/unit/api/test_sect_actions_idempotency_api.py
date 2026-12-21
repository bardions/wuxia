from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest
from httpx import ASGITransport, AsyncClient

from wuxia.api import dependencies
from wuxia.application.auth_service import Principal
from wuxia.core.exceptions import RequestIdempotencyConflictError
from wuxia.domain.agents.research_focus import ResearchFocus
from wuxia.main import app


def test_research_action_and_lifecycle_reject_inconsistent_audits() -> None:
    from datetime import timedelta

    from wuxia.api.schemas import SectActionLifecycleRead, SectActionRead
    from wuxia.domain.agents.research_timing import build_research_timing_effect

    actor_id = uuid.uuid4()
    now = datetime.now(UTC)
    audit = build_research_timing_effect(
        base_seconds=14400, researcher_id=actor_id, wisdom=60, enabled=True
    ).model_dump(mode="json")
    payload = dict(
        sect_id=uuid.uuid4(),
        player_id=uuid.uuid4(),
        action="research",
        cost=20,
        momentum_before=80,
        momentum_after=60,
        qi_current=0,
        momentum_current=60,
        occurred_at=now,
        expected_return_at=now + timedelta(seconds=13968),
        acting_agent_id=actor_id,
        research_timing_effect=audit,
    )
    assert SectActionRead(**payload).research_timing_effect.wisdom_snapshot == 60
    for bad in (
        {**payload, "acting_agent_id": uuid.uuid4()},
        {**payload, "action": "train_disciple"},
        {**payload, "expected_return_at": now + timedelta(seconds=14400)},
        {**payload, "research_timing_effect": {**audit, "effect_enabled": 1}},
        {**payload, "research_timing_effect": {**audit, "wisdom_snapshot": True}},
    ):
        with pytest.raises(ValueError):
            SectActionRead(**bad)
    with pytest.raises(ValueError):
        SectActionLifecycleRead(
            id=uuid.uuid4(),
            sect_id=payload["sect_id"],
            action="research",
            status="committed",
            timing_era="developing_sect",
            submitted_at=now,
            expected_return_at=payload["expected_return_at"],
            acting_agent_id=uuid.uuid4(),
            research_timing_effect=audit,
        )


class _AuthServiceNoop:
    async def ensure_sect_owner(self, *, player_id: uuid.UUID, sect_id: uuid.UUID) -> None:
        return


class _SectActionServiceReplayStub:
    def __init__(self) -> None:
        self._responses: dict[str, dict[str, object]] = {}

    async def execute_action(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID,
        action: str,
        idempotency_key: str | None = None,
        sect_size: int = 1,
        efficiency_bonus: float = 0.0,
        target_agent_id: uuid.UUID | None = None,
        acting_agent_id: uuid.UUID | None = None,
        research_focus: ResearchFocus | None = None,
        response_kind: str | None = None,
        occurred_at: datetime | None = None,
    ) -> dict[str, object]:
        key = idempotency_key or "none"
        if key not in self._responses:
            self._responses[key] = {
                "sect_id": sect_id,
                "player_id": player_id,
                "action": action,
                "cost": 10.0,
                "momentum_before": 80.0,
                "momentum_after": 70.0,
                "qi_current": 200.0,
                "momentum_current": 70.0,
                "occurred_at": occurred_at or datetime.now(tz=UTC),
                "target_agent_id": target_agent_id,
                "acting_agent_id": acting_agent_id,
                "research_focus": research_focus.value if research_focus else None,
                "event_id": uuid.uuid4() if target_agent_id else None,
                "consequence": "The first promise has been answered." if target_agent_id else None,
            }
        return self._responses[key]


class _SectActionServiceConflictStub:
    async def execute_action(
        self,
        *,
        player_id: uuid.UUID,
        sect_id: uuid.UUID,
        action: str,
        idempotency_key: str | None = None,
        sect_size: int = 1,
        efficiency_bonus: float = 0.0,
        target_agent_id: uuid.UUID | None = None,
        acting_agent_id: uuid.UUID | None = None,
        research_focus: ResearchFocus | None = None,
        response_kind: str | None = None,
        occurred_at: datetime | None = None,
    ) -> dict[str, object]:
        raise RequestIdempotencyConflictError(
            "Idempotency key was reused with a different daily decision payload."
        )


@pytest.mark.asyncio
async def test_sect_action_requires_idempotency_key_header() -> None:
    owner_player_id = uuid.uuid4()
    sect_id = uuid.uuid4()

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    def _auth_service_override() -> _AuthServiceNoop:
        return _AuthServiceNoop()

    def _action_service_override() -> _SectActionServiceReplayStub:
        return _SectActionServiceReplayStub()

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_auth_service] = _auth_service_override
    app.dependency_overrides[dependencies.get_sect_action_service] = _action_service_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/v1/sect-actions",
                json={
                    "sect_id": str(sect_id),
                    "action": "train_disciple",
                    "sect_size": 1,
                    "efficiency_bonus": 0,
                },
            )

        assert response.status_code == 422
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_sect_action_replay_returns_same_payload_for_same_idempotency_key() -> None:
    owner_player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    service = _SectActionServiceReplayStub()

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    def _auth_service_override() -> _AuthServiceNoop:
        return _AuthServiceNoop()

    def _action_service_override() -> _SectActionServiceReplayStub:
        return service

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_auth_service] = _auth_service_override
    app.dependency_overrides[dependencies.get_sect_action_service] = _action_service_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            headers = {"Idempotency-Key": "decision-123"}
            payload = {
                "sect_id": str(sect_id),
                "action": "train_disciple",
                "sect_size": 1,
                "efficiency_bonus": 0,
            }
            first = await client.post("/api/v1/sect-actions", json=payload, headers=headers)
            second = await client.post("/api/v1/sect-actions", json=payload, headers=headers)

        assert first.status_code == 201
        assert second.status_code == 201
        assert second.json()["cost"] == first.json()["cost"]
        assert second.json()["momentum_before"] == first.json()["momentum_before"]
        assert second.json()["momentum_after"] == first.json()["momentum_after"]
        assert second.json()["occurred_at"] == first.json()["occurred_at"]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_sect_action_accepts_target_agent_and_returns_consequence() -> None:
    owner_player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    target_agent_id = uuid.uuid4()
    service = _SectActionServiceReplayStub()

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_auth_service] = _AuthServiceNoop
    app.dependency_overrides[dependencies.get_sect_action_service] = lambda: service

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/v1/sect-actions",
                json={
                    "sect_id": str(sect_id),
                    "action": "train_disciple",
                    "target_agent_id": str(target_agent_id),
                },
                headers={"Idempotency-Key": "founding-action-123"},
            )

        assert response.status_code == 201
        assert response.json()["target_agent_id"] == str(target_agent_id)
        assert response.json()["consequence"] == "The first promise has been answered."
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_sect_action_accepts_and_returns_research_actor() -> None:
    owner_player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    acting_agent_id = uuid.uuid4()
    service = _SectActionServiceReplayStub()

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_auth_service] = _AuthServiceNoop
    app.dependency_overrides[dependencies.get_sect_action_service] = lambda: service

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/v1/sect-actions",
                json={
                    "sect_id": str(sect_id),
                    "action": "research",
                    "acting_agent_id": str(acting_agent_id),
                    "research_focus": "archive_records",
                },
                headers={"Idempotency-Key": "research-actor-123"},
            )

        assert response.status_code == 201
        assert response.json()["acting_agent_id"] == str(acting_agent_id)
        assert response.json()["research_focus"] == "archive_records"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_sect_action_rejects_unknown_research_focus_code() -> None:
    owner_player_id = uuid.uuid4()
    sect_id = uuid.uuid4()

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_auth_service] = _AuthServiceNoop
    app.dependency_overrides[dependencies.get_sect_action_service] = _SectActionServiceReplayStub

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/v1/sect-actions",
                json={
                    "sect_id": str(sect_id),
                    "action": "research",
                    "research_focus": "unbounded_free_text",
                },
                headers={"Idempotency-Key": "research-focus-invalid"},
            )

        assert response.status_code == 422
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_sect_action_idempotency_conflict_maps_to_409() -> None:
    owner_player_id = uuid.uuid4()
    sect_id = uuid.uuid4()

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    def _auth_service_override() -> _AuthServiceNoop:
        return _AuthServiceNoop()

    def _action_service_override() -> _SectActionServiceConflictStub:
        return _SectActionServiceConflictStub()

    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_auth_service] = _auth_service_override
    app.dependency_overrides[dependencies.get_sect_action_service] = _action_service_override

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/v1/sect-actions",
                json={
                    "sect_id": str(sect_id),
                    "action": "research",
                    "sect_size": 1,
                    "efficiency_bonus": 0,
                },
                headers={"Idempotency-Key": "decision-999"},
            )

        assert response.status_code == 409
        body = response.json()
        assert body["error"]["code"] == "IDEMPOTENCY_KEY_CONFLICT"
    finally:
        app.dependency_overrides.clear()
