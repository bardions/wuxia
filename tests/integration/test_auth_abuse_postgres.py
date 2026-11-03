"""Production-style Postgres integration checks for auth abuse controls.

Set POSTGRES_INTEGRATION_URL (and DATABASE_URL) to run this suite.
"""

from __future__ import annotations

import asyncio
import os
from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import wuxia.infrastructure.database.session as session_module
import wuxia.main as main_module
from wuxia.core.config import settings
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.auth import UserORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM

POSTGRES_INTEGRATION_URL = os.getenv("POSTGRES_INTEGRATION_URL")

pytestmark = pytest.mark.skipif(
    not POSTGRES_INTEGRATION_URL,
    reason="POSTGRES_INTEGRATION_URL is not configured for integration tests.",
)


@pytest_asyncio.fixture(scope="function")
async def integration_engine():
    assert POSTGRES_INTEGRATION_URL is not None
    engine = create_async_engine(POSTGRES_INTEGRATION_URL, echo=False)
    try:
        yield engine
    finally:
        await engine.dispose()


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
