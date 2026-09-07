from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from wuxia.application.auth_service import AuthService
from wuxia.core.api_errors import ApiError
from wuxia.core.security import issue_access_token
from wuxia.infrastructure.database.orm.auth import RefreshTokenFamilyORM, UserORM


class _AuthSessionStub:
    def __init__(
        self,
        *,
        user: object | None,
        family: object | None,
        linked_player_id: uuid.UUID | None,
    ) -> None:
        self._user = user
        self._family = family
        self._linked_player_id = linked_player_id

    async def get(self, model, _id):
        if model is UserORM:
            return self._user
        if model is RefreshTokenFamilyORM:
            return self._family
        return None

    async def scalar(self, _query):
        return self._linked_player_id


@pytest.mark.asyncio
async def test_authenticate_access_token_rejects_inactive_user() -> None:
    now = datetime.now(tz=timezone.utc)
    user_id = uuid.uuid4()
    player_id = uuid.uuid4()
    session_id = uuid.uuid4()

    token, _ = issue_access_token(
        user_id=user_id,
        player_id=player_id,
        session_id=session_id,
        ttl_minutes=5,
    )

    user = SimpleNamespace(id=user_id, is_active=False)
    family = SimpleNamespace(id=session_id, user_id=user_id, revoked_at=None)

    service = AuthService(
        _AuthSessionStub(user=user, family=family, linked_player_id=player_id)  # type: ignore[arg-type]
    )

    with pytest.raises(ApiError) as exc:
        await service.authenticate_access_token(bearer_token=token)

    assert exc.value.code == "AUTH_INVALID_TOKEN"
    assert exc.value.status == 401


@pytest.mark.asyncio
async def test_authenticate_access_token_rejects_revoked_family() -> None:
    now = datetime.now(tz=timezone.utc)
    user_id = uuid.uuid4()
    player_id = uuid.uuid4()
    session_id = uuid.uuid4()

    token, _ = issue_access_token(
        user_id=user_id,
        player_id=player_id,
        session_id=session_id,
        ttl_minutes=5,
    )

    user = SimpleNamespace(id=user_id, is_active=True)
    family = SimpleNamespace(
        id=session_id,
        user_id=user_id,
        revoked_at=now - timedelta(minutes=1),
    )

    service = AuthService(
        _AuthSessionStub(user=user, family=family, linked_player_id=player_id)  # type: ignore[arg-type]
    )

    with pytest.raises(ApiError) as exc:
        await service.authenticate_access_token(bearer_token=token)

    assert exc.value.code == "AUTH_INVALID_TOKEN"
    assert exc.value.status == 401
