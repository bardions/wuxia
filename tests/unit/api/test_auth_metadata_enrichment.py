from __future__ import annotations

from typing import Any

import pytest

from wuxia.api import dependencies
from wuxia.application.auth_service import AuthTokens
from wuxia.core.security import hash_request_fingerprint
from wuxia.main import app


class _AuthServiceMetadataStub:
    def __init__(self) -> None:
        self.calls: list[tuple[str, Any]] = []

    async def register(
        self,
        *,
        email: str,
        username: str,
        password: str,
        sect_name: str | None = None,
        metadata=None,
    ) -> AuthTokens:
        self.calls.append(("register", metadata))
        return AuthTokens(access_token="access", refresh_token="refresh")

    async def login(self, *, email: str, password: str, metadata=None) -> AuthTokens:
        self.calls.append(("login", metadata))
        return AuthTokens(access_token="access", refresh_token="refresh")

    async def refresh(self, *, refresh_token: str, metadata=None) -> AuthTokens:
        self.calls.append(("refresh", metadata))
        return AuthTokens(access_token="access", refresh_token="refresh")

    async def logout(self, *, refresh_token: str, metadata=None) -> None:
        self.calls.append(("logout", metadata))

    async def persist_security_side_effects(self) -> None:
        self.calls.append(("persist", None))


@pytest.mark.asyncio
async def test_auth_routes_forward_hashed_request_metadata(client) -> None:
    stub = _AuthServiceMetadataStub()

    def _auth_service_override() -> _AuthServiceMetadataStub:
        return stub

    app.dependency_overrides[dependencies.get_auth_service] = _auth_service_override

    headers = {
        "x-request-id": "req-auth-123",
        "x-forwarded-for": "198.51.100.10",
        "user-agent": "pytest-agent",
    }

    try:
        register_response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "user@example.com",
                "username": "user-one",
                "password": "strong-pass-123",
            },
            headers=headers,
        )
        login_response = await client.post(
            "/api/v1/auth/login",
            json={"email": "user@example.com", "password": "strong-pass-123"},
            headers=headers,
        )
        refresh_response = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": "r" * 24},
            headers=headers,
        )
        logout_response = await client.post(
            "/api/v1/auth/logout",
            json={"refresh_token": "r" * 24},
            headers=headers,
        )
    finally:
        app.dependency_overrides.pop(dependencies.get_auth_service, None)

    assert register_response.status_code == 201
    assert login_response.status_code == 200
    assert refresh_response.status_code == 200
    assert logout_response.status_code == 204

    assert [name for name, _ in stub.calls] == [
        "register",
        "persist",
        "login",
        "persist",
        "refresh",
        "persist",
        "logout",
        "persist",
    ]

    expected_ip_hash = hash_request_fingerprint("198.51.100.10", purpose="auth_ip")
    expected_ua_hash = hash_request_fingerprint("pytest-agent", purpose="auth_user_agent")

    for _, metadata in stub.calls:
        if metadata is None:
            continue
        assert metadata is not None
        assert metadata.request_id == "req-auth-123"
        assert metadata.ip_hash == expected_ip_hash
        assert metadata.user_agent_hash == expected_ua_hash
