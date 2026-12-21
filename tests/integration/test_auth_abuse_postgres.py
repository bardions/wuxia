"""Production-style Postgres integration checks for auth abuse controls.

Set the Sprint 18 disposable-target variables documented in
``tests/integration/conftest.py`` before running destructive cases.
"""

from __future__ import annotations

import asyncio
import os
import secrets
import shutil
import signal
import socket
import uuid
from contextlib import suppress
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import pytest_asyncio
import uvicorn
from fastapi import Header, HTTPException
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

import wuxia.application.worker_plane as worker_plane_module
import wuxia.infrastructure.database.session as session_module
import wuxia.main as main_module
from wuxia.application.agent_development_service import record_assigned_research_wisdom
from wuxia.application.worker_plane import WorkerPlane, WorkerPlaneConfig
from wuxia.core.config import settings
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.infrastructure.database.orm.agent_development import (
    AgentAttributeGrowthORM,
    AgentAttributeStateORM,
)
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.auth import UserORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.sect_action_idempotency import SectActionIdempotencyORM
from wuxia.infrastructure.database.orm.sects import SectORM

POSTGRES_INTEGRATION_URL = os.getenv("POSTGRES_INTEGRATION_URL")

pytestmark = pytest.mark.skipif(
    not POSTGRES_INTEGRATION_URL,
    reason="POSTGRES_INTEGRATION_URL is not configured for integration tests.",
)


@pytest_asyncio.fixture(scope="function")
async def integration_engine(sprint18_migrated_postgres_engine):
    yield sprint18_migrated_postgres_engine


@pytest_asyncio.fixture
async def session_factory(integration_engine):
    return async_sessionmaker(bind=integration_engine, class_=AsyncSession, expire_on_commit=False)


@pytest_asyncio.fixture
async def _clean_auth_tables(session_factory):
    async with session_factory() as session:
        await session.execute(
            text(
                """
                TRUNCATE TABLE
                    auth_rate_limit_buckets,
                    auth_audit_events,
                    refresh_tokens,
                    refresh_token_families,
                    player_accounts,
                    users,
                    players
                RESTART IDENTITY CASCADE
                """
            )
        )
        await session.commit()
    yield
    async with session_factory() as session:
        await session.execute(
            text(
                """
                TRUNCATE TABLE
                    auth_rate_limit_buckets,
                    auth_audit_events,
                    refresh_tokens,
                    refresh_token_families,
                    player_accounts,
                    users,
                    players
                RESTART IDENTITY CASCADE
                """
            )
        )
        await session.commit()


@pytest.fixture
def _tight_auth_abuse_thresholds(monkeypatch):
    overrides = {
        "auth_rate_limit_window_seconds": 60,
        "auth_rate_limit_register_per_ip": 2,
        "auth_rate_limit_login_per_ip": 4,
        "auth_rate_limit_login_per_account": 4,
        "auth_rate_limit_refresh_per_ip": 10,
        "auth_rate_limit_refresh_per_token": 2,
        "auth_rate_limit_logout_per_ip": 6,
        "auth_rate_limit_block_base_seconds": 1,
        "auth_rate_limit_block_max_seconds": 8,
        "auth_login_lockout_threshold": 3,
        "auth_login_lockout_base_seconds": 2,
        "auth_login_lockout_max_seconds": 8,
        "auth_login_failure_window_seconds": 900,
    }
    for key, value in overrides.items():
        monkeypatch.setattr(settings, key, value)


@pytest_asyncio.fixture
async def auth_client(
    session_factory, monkeypatch, _tight_auth_abuse_thresholds, _clean_auth_tables
):
    monkeypatch.setattr(session_module, "AsyncSessionLocal", session_factory)
    monkeypatch.setattr(main_module, "AsyncSessionLocal", session_factory)
    async with AsyncClient(
        transport=ASGITransport(app=main_module.app), base_url="http://test"
    ) as client:
        yield client


def _auth_headers(ip: str, request_id: str) -> dict[str, str]:
    return {
        "x-forwarded-for": ip,
        "user-agent": "pytest-auth-abuse",
        "x-request-id": request_id,
    }


async def _register_user(
    client: AsyncClient,
    *,
    email: str,
    username: str,
    password: str = "TestPassword!123",
    ip: str = "198.51.100.30",
) -> dict:
    response = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": username, "password": password},
        headers=_auth_headers(ip, f"register-{email}"),
    )
    assert response.status_code == 201
    return response.json()


@pytest.mark.asyncio
async def test_register_abuse_rate_limited_with_retry_after(auth_client: AsyncClient) -> None:
    ip = "203.0.113.40"

    for idx in range(settings.auth_rate_limit_register_per_ip):
        response = await auth_client.post(
            "/api/v1/auth/register",
            json={
                "email": f"register-abuse-{idx}@example.com",
                "username": f"register_abuse_{idx}",
                "password": "TestPassword!123",
            },
            headers=_auth_headers(ip, f"register-burst-{idx}"),
        )
        assert response.status_code == 201

    blocked = await auth_client.post(
        "/api/v1/auth/register",
        json={
            "email": "register-abuse-blocked@example.com",
            "username": "register_abuse_blocked",
            "password": "TestPassword!123",
        },
        headers=_auth_headers(ip, "register-burst-blocked"),
    )
    assert blocked.status_code == 429
    payload = blocked.json()["error"]
    assert payload["code"] == "AUTH_RATE_LIMITED"
    assert payload["details"]["scope"] == "register_ip"
    assert payload["details"]["retry_after_seconds"] >= 1


@pytest.mark.asyncio
async def test_new_player_notifications_read_on_clean_migrated_schema(
    auth_client: AsyncClient,
) -> None:
    registration = await _register_user(
        auth_client,
        email="fresh-notices@example.com",
        username="fresh_notices",
    )
    token = registration["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    inbox = await auth_client.get(
        "/api/v1/notifications?page=1&page_size=25&include_dismissed=false",
        headers=headers,
    )
    summary = await auth_client.get("/api/v1/notifications/summary", headers=headers)

    assert inbox.status_code == 200, inbox.text
    assert inbox.json() == []
    assert summary.status_code == 200, summary.text
    assert summary.json() == {"unread_count": 0}


@pytest.mark.asyncio
async def test_registration_persists_canonical_opening_scene_and_founding_cast(
    auth_client: AsyncClient,
    session_factory,
) -> None:
    registration = await _register_user(
        auth_client,
        email="fresh-opening-scene@example.com",
        username="fresh_opening_scene",
    )
    token = registration["access_token"]
    player_response = await auth_client.get(
        "/api/v1/player",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert player_response.status_code == 200, player_response.text
    sect_id = player_response.json()["sects"][0]["id"]

    async with session_factory() as session:
        opening_event = await session.scalar(
            select(EventORM).where(
                EventORM.sect_id == sect_id,
                EventORM.context["system"].as_string() == "founding_era",
                EventORM.context["resolution_mode"].as_string() == "founding_scene",
            )
        )
        assert opening_event is not None
        assert opening_event.context["scene"]
        assert opening_event.context["next_question"]
        assert len(opening_event.context["response_options"]) == 3
        participant_rows = (
            await session.execute(
                select(EventParticipantORM, AgentORM)
                .join(AgentORM, AgentORM.id == EventParticipantORM.agent_id)
                .where(EventParticipantORM.event_id == opening_event.id)
            )
        ).all()
        participant_roles = {
            agent.traits[0]["founding_order"]: (agent.name, participant.role)
            for participant, agent in participant_rows
        }
        assert len(participant_roles) == 5
        assert len({name for name, _ in participant_roles.values()}) == 5
        assert participant_roles[0][1] == "witness"
        assert participant_roles[1][1] == "initiator"
        assert participant_roles[2][1] == "target"
        assert opening_event.context["who_noticed"] == participant_roles[1][0]
        scene_names = [participant_roles[order][0] for order in (1, 2, 3)]
        assert all(name in opening_event.context["scene"] for name in scene_names)
        assert opening_event.context["tension"]
        assert participant_roles[2][0] in opening_event.context["response_options"][0]["label"]


@pytest.mark.asyncio
async def test_login_abuse_rate_limited_for_invalid_credentials(auth_client: AsyncClient) -> None:
    ip = "203.0.113.41"
    email = "unknown-auth-target@example.com"

    blocked_response = None
    for idx in range(settings.auth_rate_limit_login_per_ip + 1):
        response = await auth_client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "bad-password"},
            headers=_auth_headers(ip, f"login-abuse-{idx}"),
        )
        if idx < settings.auth_rate_limit_login_per_ip:
            assert response.status_code == 401
        else:
            blocked_response = response

    assert blocked_response is not None
    assert blocked_response.status_code == 429
    payload = blocked_response.json()["error"]
    assert payload["code"] == "AUTH_RATE_LIMITED"
    assert payload["details"]["scope"] in {"login_ip", "login_account"}
    assert payload["details"]["retry_after_seconds"] >= 1


@pytest.mark.asyncio
async def test_refresh_abuse_reuse_detection_and_rate_limit(auth_client: AsyncClient) -> None:
    ip = "203.0.113.42"
    registration = await _register_user(
        auth_client,
        email="refresh-abuse@example.com",
        username="refresh_abuse",
        ip=ip,
    )
    initial_refresh = registration["refresh_token"]

    refreshed = await auth_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": initial_refresh},
        headers=_auth_headers(ip, "refresh-valid-1"),
    )
    assert refreshed.status_code == 200
    rotated_refresh = refreshed.json()["refresh_token"]

    reused = await auth_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": initial_refresh},
        headers=_auth_headers(ip, "refresh-reuse"),
    )
    assert reused.status_code == 401
    assert reused.json()["error"]["code"] == "AUTH_REFRESH_REUSED"

    family_revoked = await auth_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": rotated_refresh},
        headers=_auth_headers(ip, "refresh-after-family-revoked"),
    )
    assert family_revoked.status_code == 401
    assert family_revoked.json()["error"]["code"] == "AUTH_REFRESH_REVOKED"

    invalid_token = "x" * 24
    first_invalid = await auth_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": invalid_token},
        headers=_auth_headers(ip, "refresh-invalid-1"),
    )
    second_invalid = await auth_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": invalid_token},
        headers=_auth_headers(ip, "refresh-invalid-2"),
    )
    blocked = await auth_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": invalid_token},
        headers=_auth_headers(ip, "refresh-invalid-3"),
    )

    assert first_invalid.status_code == 401
    assert second_invalid.status_code == 401
    assert blocked.status_code == 429
    payload = blocked.json()["error"]
    assert payload["code"] == "AUTH_RATE_LIMITED"
    assert payload["details"]["scope"] == "refresh_token"
    assert payload["details"]["retry_after_seconds"] >= 1


@pytest.mark.asyncio
async def test_login_lockout_unlock_and_retry_after(
    auth_client: AsyncClient, session_factory
) -> None:
    ip = "203.0.113.43"
    email = "lockout-flow@example.com"
    password = "TestPassword!123"

    await _register_user(
        auth_client, email=email, username="lockout_flow", password=password, ip=ip
    )

    for idx in range(settings.auth_login_lockout_threshold):
        failed = await auth_client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "wrong-password"},
            headers=_auth_headers(ip, f"lockout-fail-{idx}"),
        )
        assert failed.status_code == 401
        assert failed.json()["error"]["code"] == "AUTH_INVALID_CREDENTIALS"

    locked = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
        headers=_auth_headers(ip, "lockout-locked-attempt"),
    )
    assert locked.status_code == 429
    lock_payload = locked.json()["error"]
    assert lock_payload["code"] == "AUTH_ACCOUNT_LOCKED"
    assert lock_payload["details"]["retry_after_seconds"] >= 1

    async with session_factory() as session:
        user = await session.scalar(select(UserORM).where(UserORM.email == email))
        assert user is not None
        user.lockout_until = datetime.now(tz=UTC) - timedelta(seconds=1)
        await session.execute(
            text(
                """
                DELETE FROM auth_rate_limit_buckets
                WHERE scope IN ('login_ip', 'login_account')
                """
            )
        )
        await session.commit()

    unlocked = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
        headers=_auth_headers(ip, "lockout-unlocked-attempt"),
    )
    assert unlocked.status_code == 200
    unlocked_payload = unlocked.json()
    assert unlocked_payload["access_token"]
    assert unlocked_payload["refresh_token"]


@pytest.mark.asyncio
async def test_concurrent_login_attack_triggers_protection(
    auth_client: AsyncClient, session_factory
) -> None:
    ip = "203.0.113.44"
    email = "concurrency-attack@example.com"
    password = "TestPassword!123"
    attempts = 16

    await _register_user(
        auth_client, email=email, username="concurrency_attack", password=password, ip=ip
    )

    # Prime login buckets once so the parallel burst exercises update paths,
    # avoiding first-insert races that are not the focus of this scenario.
    priming = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "wrong-password"},
        headers=_auth_headers(ip, "concurrency-prime"),
    )
    assert priming.status_code == 401

    async def _attack_request(index: int):
        return await auth_client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "wrong-password"},
            headers=_auth_headers(ip, f"concurrent-login-{index}"),
        )

    responses = await asyncio.gather(*[_attack_request(i) for i in range(attempts)])
    codes = [response.json()["error"]["code"] for response in responses]

    assert any(code in {"AUTH_RATE_LIMITED", "AUTH_ACCOUNT_LOCKED"} for code in codes)
    assert any(code == "AUTH_INVALID_CREDENTIALS" for code in codes)

    async with session_factory() as session:
        rate_limited_events = await session.scalar(
            text(
                """
                SELECT COUNT(*)
                FROM auth_audit_events
                WHERE event_type IN ('login_rate_limited', 'login_locked')
                """
            )
        )
    assert int(rate_limited_events or 0) > 0


@pytest.mark.asyncio
async def test_concurrent_refresh_consumes_token_once_and_revokes_family(
    auth_client: AsyncClient,
) -> None:
    ip = "203.0.113.44"
    registration = await _register_user(
        auth_client,
        email="refresh-concurrent@example.com",
        username="refresh_concurrent",
        ip=ip,
    )
    initial_refresh = registration["refresh_token"]
    payload = {"refresh_token": initial_refresh}

    responses = await asyncio.gather(
        auth_client.post(
            "/api/v1/auth/refresh", json=payload, headers=_auth_headers(ip, "refresh-race-1")
        ),
        auth_client.post(
            "/api/v1/auth/refresh", json=payload, headers=_auth_headers(ip, "refresh-race-2")
        ),
    )

    successful = [response for response in responses if response.status_code == 200]
    rejected = [response for response in responses if response.status_code == 401]
    assert len(successful) == 1
    assert len(rejected) == 1
    assert rejected[0].json()["error"]["code"] == "AUTH_REFRESH_REUSED"

    rotated_refresh = successful[0].json()["refresh_token"]
    after_reuse = await auth_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": rotated_refresh},
        headers=_auth_headers(ip, "refresh-family-revoked"),
    )
    assert after_reuse.status_code == 401
    assert after_reuse.json()["error"]["code"] == "AUTH_REFRESH_REVOKED"


@pytest.mark.asyncio
@pytest.mark.parametrize("completion_delay", [0, 2])
@pytest.mark.parametrize(
    ("wisdom", "enabled", "assigned", "base_seconds", "seconds"),
    [
        (0, True, True, 14400, 14400),
        (60, True, True, 14400, 13968),
        (100, True, True, 900, 855),
        (100, True, True, 14400, 13680),
        (100, True, True, 43200, 41040),
        (60, False, True, 14400, 14400),
        (None, True, True, 14400, 14400),
        (None, True, False, 14400, 14400),
    ],
)
async def test_research_timing_committed_api_replay_and_controlled_worker_deadline(
    auth_client,
    session_factory,
    monkeypatch,
    wisdom,
    enabled,
    assigned,
    base_seconds,
    seconds,
    completion_delay,
) -> None:
    owner = await _register_user(
        auth_client,
        email="timing-owner@example.com",
        username="timing_owner",
        ip="198.51.100.61",
    )
    headers = {"Authorization": f"Bearer {owner['access_token']}"}
    player = (await auth_client.get("/api/v1/player", headers=headers)).json()
    sect_id = uuid.UUID(player["sects"][0]["id"])
    submitted_at = datetime(2026, 12, 21, 12, 0, 0, 123456, tzinfo=UTC)
    async with session_factory() as session:
        sect = await session.get(SectORM, sect_id)
        age_days = {900: 0, 14400: 8, 43200: 14}[base_seconds]
        sect.created_at = submitted_at - timedelta(days=age_days)
        actor_id = await session.scalar(
            select(AgentORM.id).where(AgentORM.sect_id == sect_id).limit(1)
        )
        if wisdom is not None:
            session.add(
                AgentAttributeStateORM(
                    agent_id=actor_id, attribute_key="wisdom", current_value=wisdom
                )
            )
        await session.commit()
    monkeypatch.setattr(settings, "wisdom_research_effect_enabled", enabled)
    headers["Idempotency-Key"] = f"timing-{uuid.uuid4()}"
    request = {
        "sect_id": str(sect_id),
        "action": "research",
        "occurred_at": submitted_at.isoformat(),
    }
    if assigned:
        request["acting_agent_id"] = str(actor_id)
    response = await auth_client.post("/api/v1/sect-actions", json=request, headers=headers)
    assert response.status_code == 201, response.text
    facts = response.json()
    assert facts["action_id"]
    audit = facts["research_timing_effect"]
    assert audit["researcher_id"] == (str(actor_id) if assigned else None)
    assert audit["base_duration_seconds"] == base_seconds
    assert audit["effective_duration_seconds"] == seconds
    assert audit["saved_duration_seconds"] == base_seconds - seconds
    assert audit["wisdom_snapshot"] == wisdom
    assert audit["wisdom_state"] == (
        "unassigned" if not assigned else "missing" if wisdom is None else "recorded"
    )
    deadline = datetime.fromisoformat(facts["occurred_at"]) + timedelta(seconds=seconds)
    assert datetime.fromisoformat(facts["expected_return_at"]) == deadline
    assert response.headers["cache-control"] == "private, no-store"
    active = await auth_client.get(
        "/api/v1/sect-actions/active", params={"sect_id": str(sect_id)}, headers=headers
    )
    assert active.status_code == 200, active.text
    assert active.json()[0]["research_timing_effect"] == audit
    status_path = f"/api/v1/sect-actions/{facts['action_id']}"
    pending_status = await auth_client.get(status_path, headers=headers)
    assert pending_status.status_code == 200, pending_status.text
    assert pending_status.json()["status"] == "committed"
    assert pending_status.json()["research_timing_effect"] == audit
    assert pending_status.headers["cache-control"] == "private, no-store"
    foreign_owner = await _register_user(
        auth_client,
        email="timing-foreign@example.com",
        username="timing_foreign",
        ip="198.51.100.62",
    )
    foreign_status = await auth_client.get(
        status_path, headers={"Authorization": f"Bearer {foreign_owner['access_token']}"}
    )
    assert foreign_status.status_code == 404
    monkeypatch.setattr(settings, "wisdom_research_effect_enabled", not enabled)
    replay = await auth_client.post("/api/v1/sect-actions", json=request, headers=headers)
    assert replay.status_code == 201
    assert replay.json() == facts
    clock = [deadline - timedelta(microseconds=1)]
    plane = WorkerPlane(
        session_factory,
        WorkerPlaneConfig(worker_id=f"timing-{uuid.uuid4()}"),
        clock=lambda: clock[0],
    )
    assert await plane.run_action_lifecycle_once(limit=1) == 0
    # A different post-commit value must not alter eligibility or event timing facts.
    if assigned and wisdom is not None:
        async with session_factory() as session:
            state = await session.get(AgentAttributeStateORM, (actor_id, "wisdom"))
            state.current_value = 80
            await session.commit()
    clock[0] = deadline + timedelta(seconds=completion_delay)
    assert await plane.run_action_lifecycle_once(limit=1) == 1
    assert await plane.run_action_lifecycle_once(limit=1) == 0
    async with session_factory() as session:
        action = await session.scalar(
            select(SectActionIdempotencyORM).where(
                SectActionIdempotencyORM.idempotency_key == headers["Idempotency-Key"]
            )
        )
        event = await session.get(EventORM, action.resolution_event_id)
        assert event.context["research_timing_effect"] == audit
        assert event.occurred_at.replace(tzinfo=UTC) == deadline
        assert (action.completed_at - action.expected_return_at).total_seconds() == completion_delay
        assert action.response_payload["status"] == "resolved"
        worker_completed_at = action.completed_at
        assert (await session.get(SectORM, sect_id)).momentum_current == facts["momentum_after"]
    completed = await auth_client.post("/api/v1/sect-actions", json=request, headers=headers)
    assert completed.json()["status"] == "resolved"
    assert completed.json()["research_timing_effect"] == audit
    assert completed.json()["event_id"] == facts["event_id"]
    completed_status = await auth_client.get(status_path, headers=headers)
    assert completed_status.status_code == 200, completed_status.text
    assert completed_status.json()["status"] == "resolved"
    assert datetime.fromisoformat(
        completed_status.json()["completed_at"].replace("Z", "+00:00")
    ) == worker_completed_at
    assert completed_status.json()["event_id"] == facts["event_id"]


@pytest.mark.asyncio
@pytest.mark.parametrize("corruption", ["audit", "actor", "owner"])
async def test_audited_research_completion_rejects_corruption_atomically(
    auth_client, session_factory, monkeypatch, corruption
) -> None:
    owner = await _register_user(
        auth_client,
        email="timing-corrupt@example.com",
        username="timing_corrupt",
        ip="198.51.100.61",
    )
    headers = {
        "Authorization": f"Bearer {owner['access_token']}",
        "Idempotency-Key": f"timing-corrupt-{uuid.uuid4()}",
    }
    player = (await auth_client.get("/api/v1/player", headers=headers)).json()
    sect_id = uuid.UUID(player["sects"][0]["id"])
    async with session_factory() as session:
        actor_id = await session.scalar(
            select(AgentORM.id).where(AgentORM.sect_id == sect_id).limit(1)
        )
    monkeypatch.setattr(settings, "wisdom_research_effect_enabled", True)
    response = await auth_client.post(
        "/api/v1/sect-actions",
        headers=headers,
        json={"sect_id": str(sect_id), "action": "research", "acting_agent_id": str(actor_id)},
    )
    assert response.status_code == 201, response.text
    async with session_factory() as session:
        action = await session.scalar(
            select(SectActionIdempotencyORM).where(
                SectActionIdempotencyORM.idempotency_key == headers["Idempotency-Key"]
            )
        )
        payload = dict(action.response_payload)
        if corruption == "audit":
            payload["research_timing_effect"] = {
                **payload["research_timing_effect"],
                "effective_duration_seconds": 1,
            }
        elif corruption == "actor":
            payload["acting_agent_id"] = str(uuid.uuid4())
            payload["research_timing_effect"] = {
                **payload["research_timing_effect"],
                "researcher_id": payload["acting_agent_id"],
            }
        else:
            other = await _register_user(
                auth_client,
                email="timing-foreign@example.com",
                username="timing_foreign",
                ip="198.51.100.62",
            )
            foreign = (
                await auth_client.get(
                    "/api/v1/player",
                    headers={
                        "Authorization": f"Bearer {other['access_token']}",
                    },
                )
            ).json()
            sect = await session.get(SectORM, sect_id)
            sect.player_id = uuid.UUID(foreign["id"])
        action.response_payload = payload
        action_id, event_id, deadline = (
            action.id,
            action.resolution_event_id,
            action.expected_return_at,
        )
        await session.commit()
    plane = WorkerPlane(
        session_factory,
        WorkerPlaneConfig(worker_id=f"timing-corrupt-{uuid.uuid4()}"),
        clock=lambda: deadline,
    )
    with pytest.raises(ValueError):
        await plane.run_action_lifecycle_once(limit=1)
    async with session_factory() as session:
        action = await session.get(SectActionIdempotencyORM, action_id)
        assert action.status == "committed" and action.completed_at is None
        assert await session.get(EventORM, event_id) is None
        assert (
            await session.scalar(
                select(func.count())
                .select_from(AgentAttributeGrowthORM)
                .where(AgentAttributeGrowthORM.source_action_id == action_id)
            )
            == 0
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("initial_wisdom", [None, 60])
async def test_research_snapshot_serializes_concurrent_state_writer(
    auth_client, session_factory, monkeypatch, initial_wisdom
) -> None:
    from wuxia.application.backend_services import SectActionService
    from wuxia.infrastructure.database.repositories import (
        SQLAlchemyAgentRepository,
        SQLAlchemySectActionIdempotencyRepository,
        SQLAlchemySectRepository,
    )

    owner = await _register_user(
        auth_client,
        email="timing-lock@example.com",
        username="timing_lock",
        ip="198.51.100.61",
    )
    player = (
        await auth_client.get(
            "/api/v1/player",
            headers={
                "Authorization": f"Bearer {owner['access_token']}",
            },
        )
    ).json()
    player_id, sect_id = uuid.UUID(player["id"]), uuid.UUID(player["sects"][0]["id"])
    now = datetime.now(UTC)
    async with session_factory() as session:
        sect = await session.get(SectORM, sect_id)
        sect.created_at = now - timedelta(days=8)
        actor_id = await session.scalar(
            select(AgentORM.id).where(AgentORM.sect_id == sect_id).limit(1)
        )
        if initial_wisdom is not None:
            session.add(
                AgentAttributeStateORM(
                    agent_id=actor_id, attribute_key="wisdom", current_value=initial_wisdom
                )
            )
        await session.commit()
    monkeypatch.setattr(settings, "wisdom_research_effect_enabled", True)
    acquired, release, writer_started = asyncio.Event(), asyncio.Event(), asyncio.Event()
    original_snapshot = SQLAlchemyAgentRepository.research_wisdom_snapshot
    writer_pid = []

    async def held_snapshot(repository, **kwargs):
        result = await original_snapshot(repository, **kwargs)
        acquired.set()
        await release.wait()
        return result

    monkeypatch.setattr(SQLAlchemyAgentRepository, "research_wisdom_snapshot", held_snapshot)

    async def schedule():
        async with session_factory() as session, session.begin():
            return await SectActionService(
                sect_repository=SQLAlchemySectRepository(session),
                agent_repository=SQLAlchemyAgentRepository(session),
                idempotency_repository=SQLAlchemySectActionIdempotencyRepository(session),
            ).execute_action(
                player_id=player_id,
                sect_id=sect_id,
                action="research",
                acting_agent_id=actor_id,
                idempotency_key=f"timing-lock-{uuid.uuid4()}",
                occurred_at=now,
            )

    async def write_state():
        await acquired.wait()
        async with session_factory() as session, session.begin():
            writer_pid.append(await session.scalar(text("SELECT pg_backend_pid()")))
            writer_started.set()
            await session.scalar(select(AgentORM).where(AgentORM.id == actor_id).with_for_update())
            state = await session.scalar(
                select(AgentAttributeStateORM)
                .where(
                    AgentAttributeStateORM.agent_id == actor_id,
                    AgentAttributeStateORM.attribute_key == "wisdom",
                )
                .with_for_update()
            )
            if state is None:
                session.add(AgentAttributeStateORM(
                    agent_id=actor_id, attribute_key="wisdom", current_value=80
                ))
            else:
                state.current_value = 80

    schedule_task, writer_task = asyncio.create_task(schedule()), asyncio.create_task(write_state())
    try:
        await asyncio.wait_for(writer_started.wait(), timeout=10)
        blocked = False
        async with session_factory() as observer:
            for _ in range(100):
                blocked = bool(
                    await observer.scalar(
                        text("SELECT cardinality(pg_blocking_pids(:pid))"), {"pid": writer_pid[0]}
                    )
                )
                if blocked:
                    break
                await asyncio.sleep(0.01)
        assert blocked and not writer_task.done()
    finally:
        release.set()
        result, _ = await asyncio.wait_for(asyncio.gather(schedule_task, writer_task), timeout=10)
    assert result["research_timing_effect"]["wisdom_snapshot"] == initial_wisdom
    assert result["research_timing_effect"]["effective_duration_seconds"] == (
        13968 if initial_wisdom is not None else 14400
    )
    async with session_factory() as session:
        state = await session.get(AgentAttributeStateORM, (actor_id, "wisdom"))
        assert state.current_value == 80


@pytest.mark.asyncio
async def test_assigned_research_growth_is_transactional_replay_safe_and_owner_scoped(
    auth_client: AsyncClient,
    session_factory,
    monkeypatch,
) -> None:
    owner = await _register_user(
        auth_client,
        email="wisdom-owner@example.com",
        username="wisdom_owner",
        ip="198.51.100.61",
    )
    player_response = await auth_client.get(
        "/api/v1/player",
        headers={"Authorization": f"Bearer {owner['access_token']}"},
    )
    assert player_response.status_code == 200, player_response.text
    player_id = uuid.UUID(player_response.json()["id"])
    sect_id = uuid.UUID(player_response.json()["sects"][0]["id"])
    starting_momentum = player_response.json()["sects"][0]["momentum_current"]

    async with session_factory() as session:
        agent_id = await session.scalar(
            select(AgentORM.id)
            .where(AgentORM.sect_id == sect_id)
            .order_by(AgentORM.id.asc())
            .limit(1)
        )
        assert agent_id is not None
        initial_event_count = await session.scalar(
            select(func.count()).select_from(EventORM).where(EventORM.sect_id == sect_id)
        )
        assert initial_event_count is not None

    monkeypatch.setattr(settings, "research_focus_enabled", True)
    idempotency_key = f"wisdom-{uuid.uuid4()}"
    research_request = {
        "sect_id": str(sect_id),
        "action": "research",
        "acting_agent_id": str(agent_id),
        "research_focus": "archive_records",
    }
    submitted = await auth_client.post(
        "/api/v1/sect-actions",
        json=research_request,
        headers={
            "Authorization": f"Bearer {owner['access_token']}",
            "Idempotency-Key": idempotency_key,
        },
    )
    assert submitted.status_code == 201, submitted.text
    assert submitted.json()["momentum_after"] < starting_momentum

    async with session_factory() as session:
        action = await session.scalar(
            select(SectActionIdempotencyORM).where(
                SectActionIdempotencyORM.player_id == player_id,
                SectActionIdempotencyORM.idempotency_key == idempotency_key,
            )
        )
        assert action is not None
        assert action.status == "committed"
        action_id = action.id
        committed_event_id = action.resolution_event_id
        assert committed_event_id is not None
        worker_now = action.expected_return_at + timedelta(microseconds=1)

    plane = WorkerPlane(
        session_factory,
        WorkerPlaneConfig(worker_id=f"wisdom-integration-{action_id}"),
        clock=lambda: worker_now,
    )
    original_growth_writer = worker_plane_module.record_assigned_research_wisdom

    async def fail_growth_writer(*_args, **_kwargs) -> bool:
        raise RuntimeError("forced Wisdom write failure")

    monkeypatch.setattr(
        worker_plane_module,
        "record_assigned_research_wisdom",
        fail_growth_writer,
    )
    with pytest.raises(RuntimeError, match="forced Wisdom write failure"):
        await plane.run_action_lifecycle_once(limit=1)

    async with session_factory() as session:
        action = await session.get(SectActionIdempotencyORM, action_id)
        event_count = await session.scalar(
            select(func.count()).select_from(EventORM).where(EventORM.sect_id == sect_id)
        )
        assert action is not None
        assert action.status == "committed"
        assert action.resolution_event_id == committed_event_id
        assert await session.get(EventORM, committed_event_id) is None
        assert event_count == initial_event_count
        assert await session.scalar(
            select(func.count()).select_from(EventParticipantORM).where(
                EventParticipantORM.event_id == committed_event_id,
            )
        ) == 0
        assert await session.scalar(
            select(func.count()).select_from(AgentAttributeGrowthORM).where(
                AgentAttributeGrowthORM.source_action_id == action_id,
            )
        ) == 0
        assert (await session.get(SectORM, sect_id)).momentum_current == (
            submitted.json()["momentum_after"]
        )
        assert await session.scalar(
            select(AgentAttributeStateORM).where(
                AgentAttributeStateORM.agent_id == agent_id,
                AgentAttributeStateORM.attribute_key == "wisdom",
            )
        ) is None

    monkeypatch.setattr(
        worker_plane_module,
        "record_assigned_research_wisdom",
        original_growth_writer,
    )
    assert await plane.run_action_lifecycle_once(limit=1) == 1
    assert await plane.run_action_lifecycle_once(limit=1) == 0

    async with session_factory() as session:
        action = await session.get(SectActionIdempotencyORM, action_id)
        state = await session.scalar(
            select(AgentAttributeStateORM).where(
                AgentAttributeStateORM.agent_id == agent_id,
                AgentAttributeStateORM.attribute_key == "wisdom",
            )
        )
        growth_records = (
            await session.execute(
                select(AgentAttributeGrowthORM).where(
                    AgentAttributeGrowthORM.source_action_id == action_id,
                    AgentAttributeGrowthORM.attribute_key == "wisdom",
                )
            )
        ).scalars().all()
        assert action is not None
        assert action.status == "resolved"
        assert action.resolution_event_id == committed_event_id
        resolution_event = await session.get(EventORM, action.resolution_event_id)
        assert resolution_event is not None
        assert resolution_event.context["research_focus"] == "archive_records"
        assert state is not None
        assert state.current_value == 5
        assert (
            resolution_event.context["research_timing_effect"]
            == (submitted.json()["research_timing_effect"])
        )
        assert len(growth_records) == 1
        assert growth_records[0].source_event_id == action.resolution_event_id
        assert growth_records[0].source_occurred_at == action.expected_return_at
        initiator = await session.scalar(
            select(EventParticipantORM).where(
                EventParticipantORM.event_id == action.resolution_event_id,
                EventParticipantORM.agent_id == agent_id,
                EventParticipantORM.role == EventParticipantRole.INITIATOR,
            )
        )
        assert initiator is not None

    replay = await auth_client.post(
        "/api/v1/sect-actions",
        json=research_request,
        headers={
            "Authorization": f"Bearer {owner['access_token']}",
            "Idempotency-Key": idempotency_key,
        },
    )
    assert replay.status_code == 201, replay.text
    # Resolution adds its committed completion timestamp to the saved receipt;
    # the original action, source identity, actor, focus, and spend stay unchanged.
    replay_payload = replay.json()
    completed_at = replay_payload.pop("completed_at")
    submitted_payload = submitted.json()
    assert submitted_payload.pop("completed_at") is None
    assert replay_payload.pop("status") == "resolved"
    assert submitted_payload.pop("status") == "committed"
    assert replay_payload == submitted_payload
    assert datetime.fromisoformat(completed_at) == action.completed_at
    refreshed_player = await auth_client.get(
        "/api/v1/player",
        headers={"Authorization": f"Bearer {owner['access_token']}"},
    )
    assert refreshed_player.status_code == 200
    assert refreshed_player.json()["sects"][0]["momentum_current"] == (
        submitted.json()["momentum_after"]
    )

    development_response = await auth_client.get(
        f"/api/v1/agents/{agent_id}/development",
        headers={"Authorization": f"Bearer {owner['access_token']}"},
    )
    assert development_response.status_code == 200, development_response.text
    assert development_response.headers["cache-control"] == "private, no-store"
    wisdom = development_response.json()["wisdom"]
    assert wisdom["status"] == "available"
    assert wisdom["value"] == 5
    assert wisdom["recent_changes"][0]["source_event_id"] == str(action.resolution_event_id)
    assert wisdom["recent_changes"][0]["research_focus"] == "archive_records"

    # Exercise migrated guards on real committed provenance; each rejected write
    # uses a savepoint so later checks and the owner read keep their original data.
    state_updates = [
        ("current_value = -1", "ck_agent_attribute_states_value_range"),
        ("current_value = 101", "ck_agent_attribute_states_value_range"),
        ("attribute_key = 'strength'", "ck_agent_attribute_states_supported_key"),
        ("agent_id = :missing_id", "fk_agent_attribute_states_agent"),
    ]
    growth_updates = [
        ("attribute_key = 'strength'", "ck_agent_attribute_growth_records_supported_key"),
        ("previous_value = -1, new_value = 4", "ck_agent_attribute_growth_records_previous_range"),
        ("previous_value = 100, gained_value = 1, new_value = 101",
         "ck_agent_attribute_growth_records_previous_range"),
        ("gained_value = 0, new_value = previous_value",
         "ck_agent_attribute_growth_records_value_transition"),
        ("new_value = 6", "ck_agent_attribute_growth_records_value_transition"),
        ("previous_value = 99, gained_value = 2, new_value = 101",
         "ck_agent_attribute_growth_records_value_transition"),
        ("source_action_id = :missing_id", "fk_agent_attribute_growth_action"),
        ("source_event_id = :missing_id", "fk_agent_attribute_growth_event"),
        ("agent_id = :missing_id", "fk_agent_attribute_growth_records_agent"),
    ]
    guards = [
        (f"UPDATE agent_attribute_states SET {update} WHERE agent_id = :agent_id", constraint)
        for update, constraint in state_updates
    ] + [
        (f"UPDATE agent_attribute_growth_records SET {update} "
         "WHERE source_action_id = :action_id", constraint)
        for update, constraint in growth_updates
    ] + [
        ("INSERT INTO agent_attribute_growth_records "
         "(id, agent_id, attribute_key, source_action_id, source_event_id, previous_value, "
         "gained_value, new_value, ruleset_version, source_occurred_at) "
         "SELECT :missing_id, agent_id, attribute_key, source_action_id, source_event_id, "
         "previous_value, gained_value, new_value, ruleset_version, source_occurred_at "
         "FROM agent_attribute_growth_records WHERE source_action_id = :action_id",
         "uq_agent_attribute_growth_source"),
        ("DELETE FROM sect_action_idempotency WHERE id = :action_id",
         "fk_agent_attribute_growth_action"),
        ("DELETE FROM events WHERE id = :event_id", "fk_agent_attribute_growth_event"),
    ]
    async with session_factory() as session:
        for statement, constraint in guards:
            with pytest.raises(IntegrityError, match=constraint):
                async with session.begin_nested():
                    await session.execute(
                        text(statement),
                        {"agent_id": agent_id, "action_id": action_id,
                         "event_id": committed_event_id, "missing_id": uuid.uuid4()},
                    )
        assert await session.scalar(
            select(func.count()).select_from(AgentAttributeGrowthORM).where(
                AgentAttributeGrowthORM.source_action_id == action_id,
            )
        ) == 1
        assert await session.scalar(
            select(AgentAttributeStateORM.current_value).where(
                AgentAttributeStateORM.agent_id == agent_id,
                AgentAttributeStateORM.attribute_key == "wisdom",
            )
        ) == 5

    other_owner = await _register_user(
        auth_client,
        email="wisdom-other-owner@example.com",
        username="wisdom_other_owner",
        ip="198.51.100.62",
    )
    forbidden_response = await auth_client.get(
        f"/api/v1/agents/{agent_id}/development",
        headers={"Authorization": f"Bearer {other_owner['access_token']}"},
    )
    assert forbidden_response.status_code == 403


@pytest.mark.asyncio
async def test_research_wisdom_rejects_foreign_actor_and_skips_unassigned_or_capped_growth(
    auth_client: AsyncClient,
    session_factory,
    monkeypatch,
) -> None:
    owner = await _register_user(
        auth_client,
        email="wisdom-boundary-owner@example.com",
        username="wisdom_boundary_owner",
        ip="198.51.100.63",
    )
    player_response = await auth_client.get(
        "/api/v1/player",
        headers={"Authorization": f"Bearer {owner['access_token']}"},
    )
    assert player_response.status_code == 200, player_response.text
    player_id = uuid.UUID(player_response.json()["id"])
    sect_id = uuid.UUID(player_response.json()["sects"][0]["id"])
    owner_sect = player_response.json()["sects"][0]

    foreign_owner = await _register_user(
        auth_client,
        email="wisdom-boundary-foreign@example.com",
        username="wisdom_boundary_foreign",
        ip="198.51.100.64",
    )
    foreign_player = await auth_client.get(
        "/api/v1/player",
        headers={"Authorization": f"Bearer {foreign_owner['access_token']}"},
    )
    assert foreign_player.status_code == 200, foreign_player.text
    foreign_sect_id = uuid.UUID(foreign_player.json()["sects"][0]["id"])
    async with session_factory() as session:
        agent_id = await session.scalar(
            select(AgentORM.id)
            .where(AgentORM.sect_id == sect_id)
            .order_by(AgentORM.id.asc())
            .limit(1)
        )
        foreign_agent_id = await session.scalar(
            select(AgentORM.id)
            .where(AgentORM.sect_id == foreign_sect_id)
            .order_by(AgentORM.id.asc())
            .limit(1)
        )
        assert agent_id is not None
        assert foreign_agent_id is not None

    owner_headers = {"Authorization": f"Bearer {owner['access_token']}"}
    foreign_actor_response = await auth_client.post(
        "/api/v1/sect-actions",
        json={
            "sect_id": str(sect_id),
            "action": "research",
            "acting_agent_id": str(foreign_agent_id),
        },
        headers={**owner_headers, "Idempotency-Key": f"foreign-actor-{uuid.uuid4()}"},
    )
    assert foreign_actor_response.status_code == 400
    unchanged_player = await auth_client.get("/api/v1/player", headers=owner_headers)
    assert unchanged_player.status_code == 200
    assert unchanged_player.json()["sects"][0]["momentum_current"] == (
        owner_sect["momentum_current"]
    )

    monkeypatch.setattr(settings, "research_focus_enabled", True)

    async def submit_and_resolve(
        *,
        key: str,
        acting_agent_id: uuid.UUID | None,
        research_focus: str | None = None,
    ) -> uuid.UUID:
        payload = {"sect_id": str(sect_id), "action": "research"}
        if acting_agent_id is not None:
            payload["acting_agent_id"] = str(acting_agent_id)
        if research_focus is not None:
            payload["research_focus"] = research_focus
        response = await auth_client.post(
            "/api/v1/sect-actions",
            json=payload,
            headers={**owner_headers, "Idempotency-Key": key},
        )
        assert response.status_code == 201, response.text
        async with session_factory() as session:
            action = await session.scalar(
                select(SectActionIdempotencyORM).where(
                    SectActionIdempotencyORM.player_id == player_id,
                    SectActionIdempotencyORM.idempotency_key == key,
                )
            )
            assert action is not None
            action_id = action.id
            worker_now = action.expected_return_at + timedelta(microseconds=1)
        plane = WorkerPlane(
            session_factory,
            WorkerPlaneConfig(worker_id=f"wisdom-boundary-{action_id}"),
            clock=lambda: worker_now,
        )
        assert await plane.run_action_lifecycle_once(limit=1) == 1
        return action_id

    unassigned_action_id = await submit_and_resolve(
        key=f"unassigned-research-{uuid.uuid4()}",
        acting_agent_id=None,
    )

    async with session_factory() as session:
        state = AgentAttributeStateORM(
            agent_id=agent_id,
            attribute_key="wisdom",
            current_value=100,
        )
        session.add(state)
        await session.commit()

    capped_action_id = await submit_and_resolve(
        key=f"capped-research-{uuid.uuid4()}",
        acting_agent_id=agent_id,
        research_focus="archive_records",
    )

    async with session_factory() as session:
        unassigned_action = await session.get(
            SectActionIdempotencyORM, unassigned_action_id
        )
        capped_action = await session.get(SectActionIdempotencyORM, capped_action_id)
        assert unassigned_action is not None
        assert capped_action is not None
        assert unassigned_action.status == "resolved"
        assert capped_action.status == "resolved"
        unassigned_event = await session.get(EventORM, unassigned_action.resolution_event_id)
        assert unassigned_event is not None
        assert "evidence_types" not in unassigned_event.context
        state = await session.scalar(
            select(AgentAttributeStateORM).where(
                AgentAttributeStateORM.agent_id == agent_id,
                AgentAttributeStateORM.attribute_key == "wisdom",
            )
        )
        assert state is not None
        assert state.current_value == 100
        growth_records = (
            await session.execute(
                select(AgentAttributeGrowthORM).where(
                    AgentAttributeGrowthORM.source_action_id.in_(
                        [unassigned_action_id, capped_action_id]
                    ),
                    AgentAttributeGrowthORM.attribute_key == "wisdom",
                )
            )
        ).scalars().all()
        assert growth_records == []

        capped_action.response_payload = {
            **capped_action.response_payload,
            "research_focus": "natural_observation",
        }
        await session.flush()
        with pytest.raises(ValueError, match="focus do not match"):
            await record_assigned_research_wisdom(session, capped_action)
        await session.rollback()


@pytest.mark.asyncio
async def test_research_focus_http_gate_preserves_committed_identity(
    auth_client: AsyncClient,
    session_factory,
    monkeypatch,
) -> None:
    owner = await _register_user(
        auth_client,
        email="focus-contract@example.com",
        username="focus_contract",
        ip="198.51.100.63",
    )
    authorization = {"Authorization": f"Bearer {owner['access_token']}"}
    player = await auth_client.get("/api/v1/player", headers=authorization)
    assert player.status_code == 200
    player_id = uuid.UUID(player.json()["id"])
    sect = player.json()["sects"][0]
    sect_id = uuid.UUID(sect["id"])
    payload = {"sect_id": str(sect_id), "action": "research"}

    async def submit(body: dict, key: str):
        return await auth_client.post(
            "/api/v1/sect-actions",
            json=body,
            headers={**authorization, "Idempotency-Key": key},
        )

    async def persisted():
        async with session_factory() as session:
            balance = await session.scalar(
                select(SectORM.momentum_current).where(SectORM.id == sect_id)
            )
            count = await session.scalar(
                select(func.count()).select_from(SectActionIdempotencyORM).where(
                    SectActionIdempotencyORM.player_id == player_id,
                )
            )
            return balance, count

    monkeypatch.setattr(settings, "research_focus_enabled", False)
    assert (await submit(
        {**payload, "research_focus": "unbounded_free_text"}, "unknown"
    )).status_code == 422
    assert (await submit(
        {**payload, "action": "train_disciple", "research_focus": "archive_records"},
        "non-research",
    )).status_code == 400
    assert (await submit(
        {**payload, "research_focus": "archive_records"}, "disabled-new"
    )).status_code == 400
    assert await persisted() == (sect["momentum_current"], 0)

    legacy = await submit(payload, "no-focus")
    assert legacy.status_code == 201, legacy.text
    null_replay = await submit({**payload, "research_focus": None}, "no-focus")
    assert null_replay.status_code == 201
    assert null_replay.json() == legacy.json()
    balance = legacy.json()["momentum_after"]
    assert await persisted() == (balance, 1)

    monkeypatch.setattr(settings, "research_focus_enabled", True)
    receipts = []
    for focus in ("archive_records", "natural_observation", "methods_and_practice"):
        response = await submit({**payload, "research_focus": focus}, focus)
        assert response.status_code == 201, response.text
        receipt = response.json()
        assert receipt["research_focus"] == focus
        assert receipt["cost"] == legacy.json()["cost"]
        assert (
            datetime.fromisoformat(receipt["expected_return_at"])
            - datetime.fromisoformat(receipt["occurred_at"])
        ) == (
            datetime.fromisoformat(legacy.json()["expected_return_at"])
            - datetime.fromisoformat(legacy.json()["occurred_at"])
        )
        balance -= receipt["cost"]
        receipts.append(receipt)
    assert await persisted() == (balance, 4)

    monkeypatch.setattr(settings, "research_focus_enabled", False)
    focused = {**payload, "research_focus": "archive_records"}
    replay = await submit(focused, "archive_records")
    assert replay.status_code == 201
    assert replay.json() == receipts[0]
    for changed in (
        {**payload, "research_focus": "natural_observation"},
        {**payload, "research_focus": None},
        payload,
    ):
        assert (await submit(changed, "archive_records")).status_code == 409
    assert (await submit(focused, "another-disabled-new")).status_code == 400
    assert await persisted() == (balance, 4)


@pytest.mark.skipif(
    os.getenv("SPRINT18_REAL_BROWSER_TEST") != "1",
    reason="Real browser stack requires explicit SPRINT18_REAL_BROWSER_TEST=1 opt-in.",
)
@pytest.mark.parametrize("focus_enabled", [False, True])
@pytest.mark.asyncio
async def test_real_browser_committed_research_response_loss(
    session_factory,
    _clean_auth_tables,
    monkeypatch,
    tmp_path: Path,
    focus_enabled: bool,
) -> None:
    repo_root = Path(__file__).resolve().parents[2]
    frontend = repo_root / "frontend"
    assert (frontend / "node_modules/.bin/playwright").exists(), (
        "The existing frontend Playwright dependencies must be installed first."
    )
    isolated_frontend = tmp_path / "frontend"
    shutil.copytree(
        frontend,
        isolated_frontend,
        ignore=shutil.ignore_patterns(
            "node_modules",
            ".next*",
            ".env*",
            "tsconfig.tsbuildinfo",
            "test-results",
            "playwright-report",
        ),
    )
    (isolated_frontend / "node_modules").symlink_to(
        frontend / "node_modules", target_is_directory=True
    )
    monkeypatch.setattr(session_module, "AsyncSessionLocal", session_factory)
    monkeypatch.setattr(main_module, "AsyncSessionLocal", session_factory)
    monkeypatch.setattr(settings, "research_focus_enabled", focus_enabled)
    app = main_module.create_app()
    control_token = secrets.token_urlsafe(32)

    async def prepare_decisions(
        player_id: uuid.UUID,
        sect_id: uuid.UUID,
        token: str = Header(alias="X-Sprint18-Test-Token"),
    ) -> dict[str, bool]:
        if not secrets.compare_digest(token, control_token):
            raise HTTPException(status_code=403, detail="Test-control token required.")
        async with session_factory() as session:
            sect = await session.get(SectORM, sect_id)
            if sect is None or sect.player_id != player_id:
                raise HTTPException(status_code=404, detail="Test sect not found.")
            session.add(
                EventORM(
                    id=uuid.uuid4(),
                    sect_id=sect_id,
                    event_type=EventType.TRAINING,
                    severity=0.0,
                    context={"system": "decision", "test_fixture": "s18_decisions_unlock"},
                    occurred_at=datetime.now(UTC),
                )
            )
            await session.commit()
        return {"prepared": True}

    async def snapshot(
        player_id: uuid.UUID,
        sect_id: uuid.UUID,
        agent_id: uuid.UUID,
        key: str,
        token: str = Header(alias="X-Sprint18-Test-Token"),
    ) -> dict[str, object]:
        if not secrets.compare_digest(token, control_token):
            raise HTTPException(status_code=403, detail="Test-control token required.")
        async with session_factory() as session:
            action = await session.scalar(
                select(SectActionIdempotencyORM).where(
                    SectActionIdempotencyORM.player_id == player_id,
                    SectActionIdempotencyORM.sect_id == sect_id,
                    SectActionIdempotencyORM.idempotency_key == key,
                )
            )
            if action is None or action.response_payload.get("acting_agent_id") != str(agent_id):
                raise HTTPException(status_code=404, detail="Assigned test action not found.")
            sect = await session.get(SectORM, sect_id)
            assert sect is not None
            event_id = action.resolution_event_id
            event = await session.get(EventORM, event_id) if event_id is not None else None
            growth = (
                await session.scalars(
                    select(AgentAttributeGrowthORM).where(
                        AgentAttributeGrowthORM.source_action_id == action.id,
                    )
                )
            ).all()
            return {
                "action_id": str(action.id),
                "action_count": await session.scalar(
                    select(func.count())
                    .select_from(SectActionIdempotencyORM)
                    .where(
                        SectActionIdempotencyORM.player_id == player_id,
                    )
                ),
                "status": action.status,
                "momentum": sect.momentum_current,
                "cost": action.response_payload["cost"],
                "event_id": str(event_id) if event_id is not None else None,
                "event_count": await session.scalar(
                    select(func.count())
                    .select_from(EventORM)
                    .where(
                        EventORM.sect_id == sect_id,
                        EventORM.context["system"].astext == "sect_action_lifecycle",
                        EventORM.context["action"].astext == "research",
                    )
                ),
                "initiator_count": await session.scalar(
                    select(func.count())
                    .select_from(EventParticipantORM)
                    .where(
                        EventParticipantORM.event_id == event_id,
                        EventParticipantORM.agent_id == agent_id,
                        EventParticipantORM.role == EventParticipantRole.INITIATOR,
                    )
                ),
                "growth_count": len(growth),
                "growth_event_ids": [str(row.source_event_id) for row in growth],
                "wisdom_value": await session.scalar(
                    select(AgentAttributeStateORM.current_value).where(
                        AgentAttributeStateORM.agent_id == agent_id,
                        AgentAttributeStateORM.attribute_key == "wisdom",
                    )
                ),
                "event_focus": event.context.get("research_focus") if event is not None else None,
            }

    async def resolve(
        player_id: uuid.UUID,
        sect_id: uuid.UUID,
        agent_id: uuid.UUID,
        key: str,
        token: str = Header(alias="X-Sprint18-Test-Token"),
    ) -> dict[str, object]:
        before = await snapshot(player_id, sect_id, agent_id, key, token)
        async with session_factory() as session:
            action = await session.get(
                SectActionIdempotencyORM, uuid.UUID(str(before["action_id"]))
            )
            assert action is not None
            worker_now = action.expected_return_at + timedelta(microseconds=1)
        plane = WorkerPlane(
            session_factory,
            WorkerPlaneConfig(worker_id=f"response-loss-{before['action_id']}"),
            clock=lambda: worker_now,
        )
        processed = await plane.run_action_lifecycle_once(limit=1)
        replay_processed = await plane.run_action_lifecycle_once(limit=1)
        return {
            **await snapshot(player_id, sect_id, agent_id, key, token),
            "worker_processed": processed,
            "worker_replay_processed": replay_processed,
        }

    app.add_api_route("/__sprint18_test/snapshot", snapshot, methods=["GET"])
    app.add_api_route("/__sprint18_test/prepare", prepare_decisions, methods=["POST"])
    app.add_api_route("/__sprint18_test/resolve", resolve, methods=["POST"])
    backend_socket = socket.socket()
    backend_socket.bind(("127.0.0.1", 0))
    backend_port = backend_socket.getsockname()[1]
    with socket.socket() as frontend_socket:
        frontend_socket.bind(("127.0.0.1", 0))
        frontend_port = frontend_socket.getsockname()[1]
    server = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=backend_port, access_log=False)
    )
    server_task = asyncio.create_task(server.serve(sockets=[backend_socket]))
    process = None
    try:
        async with asyncio.timeout(10):
            while not server.started:
                if server_task.done():
                    await server_task
                    pytest.fail("The test-owned API exited before readiness.")
                await asyncio.sleep(0.05)
        async with AsyncClient() as client:
            health = await client.get(f"http://127.0.0.1:{backend_port}/healthz")
            assert health.status_code == 200
        environment = {
            **os.environ,
            "SPRINT18_REAL_BACKEND_URL": f"http://127.0.0.1:{backend_port}",
            "SPRINT18_REAL_FRONTEND_PORT": str(frontend_port),
            "SPRINT18_REAL_CONTROL_TOKEN": control_token,
            "SPRINT18_REAL_OUTPUT_DIR": str(tmp_path / "playwright-results"),
            "NEXT_DIST_DIR": ".next-sprint18-real",
            "NEXT_PUBLIC_RESEARCH_FOCUS_ENABLED": str(focus_enabled).lower(),
            "NEXT_PUBLIC_DEMO_MODE": "false",
            "NEXT_TELEMETRY_DISABLED": "1",
            "NODE_ENV": "development",
        }
        process = await asyncio.create_subprocess_exec(
            str(frontend / "node_modules/.bin/playwright"),
            "test",
            "--config",
            "playwright.research-real.config.ts",
            cwd=isolated_frontend,
            env=environment,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
            start_new_session=True,
        )
        output, _ = await asyncio.wait_for(process.communicate(), timeout=500)
        print(output.decode(errors="replace"))
        assert process.returncode == 0, output.decode(errors="replace")
    finally:
        try:
            if process is not None:
                with suppress(ProcessLookupError):
                    os.killpg(process.pid, signal.SIGTERM)
                try:
                    await asyncio.wait_for(process.wait(), timeout=10)
                except TimeoutError:
                    with suppress(ProcessLookupError):
                        os.killpg(process.pid, signal.SIGKILL)
                    await process.wait()
        finally:
            server.should_exit = True
            try:
                await asyncio.wait_for(server_task, timeout=10)
            finally:
                backend_socket.close()
