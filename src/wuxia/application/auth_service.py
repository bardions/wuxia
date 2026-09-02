"""Authentication and authorization application service."""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.core.api_errors import ApiError
from wuxia.core.config import settings
from wuxia.core.security import (
    decode_access_token,
    hash_password,
    hash_refresh_token,
    issue_access_token,
    issue_refresh_token,
    verify_password,
)
from wuxia.infrastructure.database.orm.auth import (
    AuthAuditEventORM,
    PlayerAccountORM,
    RefreshTokenFamilyORM,
    RefreshTokenORM,
    UserORM,
)
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.sects import SectORM


@dataclass(slots=True)
class AuthTokens:
    access_token: str
    refresh_token: str


@dataclass(slots=True)
class Principal:
    user_id: uuid.UUID
    player_id: uuid.UUID
    session_id: uuid.UUID
    jti: uuid.UUID


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def register(self, *, email: str, username: str, password: str) -> AuthTokens:
        existing_user = await self._session.scalar(select(UserORM).where(UserORM.email == email))
        if existing_user is not None:
            raise ApiError(code="AUTH_EMAIL_EXISTS", message="Email is already registered.", status=409)

        existing_player_email = await self._session.scalar(select(PlayerORM.id).where(PlayerORM.email == email))
        if existing_player_email is not None:
            raise ApiError(code="AUTH_EMAIL_EXISTS", message="Email is already registered.", status=409)

        existing_username = await self._session.scalar(select(PlayerORM.id).where(PlayerORM.username == username))
        if existing_username is not None:
            raise ApiError(code="AUTH_USERNAME_EXISTS", message="Username is already registered.", status=409)

        now = datetime.now(tz=timezone.utc)
        player = PlayerORM(
            username=username,
            email=email,
            created_at=now,
            last_active_at=now,
        )
        self._session.add(player)
        await self._session.flush()

        user = UserORM(
            email=email,
            password_hash=hash_password(password),
            is_active=True,
            password_changed_at=now,
            created_at=now,
            updated_at=now,
        )
        self._session.add(user)
        await self._session.flush()

        self._session.add(PlayerAccountORM(player_id=player.id, user_id=user.id, created_at=now))
        tokens = await self._issue_session_tokens(user_id=user.id, player_id=player.id)
        await self._log_audit(user_id=user.id, event_type="register_success")
        return tokens

    async def login(self, *, email: str, password: str) -> AuthTokens:
        user = await self._session.scalar(select(UserORM).where(UserORM.email == email))
        if user is None or not verify_password(password, user.password_hash):
            await self._log_audit(user_id=user.id if user else None, event_type="login_failed")
            raise ApiError(code="AUTH_INVALID_CREDENTIALS", message="Invalid credentials.", status=401)
        if not user.is_active:
            raise ApiError(code="AUTH_INACTIVE_USER", message="User is inactive.", status=403)

        player_account = await self._session.scalar(
            select(PlayerAccountORM).where(PlayerAccountORM.user_id == user.id)
        )
        if player_account is None:
            raise ApiError(code="AUTH_PLAYER_LINK_MISSING", message="Player account is not linked.", status=500)

        tokens = await self._issue_session_tokens(user_id=user.id, player_id=player_account.player_id)
        await self._log_audit(user_id=user.id, event_type="login_success")
        return tokens

    async def refresh(self, *, refresh_token: str) -> AuthTokens:
        token_hash = hash_refresh_token(refresh_token)
        token_row = await self._session.scalar(
            select(RefreshTokenORM).where(RefreshTokenORM.token_hash == token_hash)
        )
        if token_row is None:
            raise ApiError(code="AUTH_REFRESH_INVALID", message="Refresh token is invalid.", status=401)
        now = datetime.now(tz=timezone.utc)
        if token_row.revoked_at is not None or token_row.expires_at <= now:
            raise ApiError(code="AUTH_REFRESH_REVOKED", message="Refresh token is revoked or expired.", status=401)
        if token_row.consumed_at is not None:
            family = await self._session.get(RefreshTokenFamilyORM, token_row.family_id)
            if family is not None and family.revoked_at is None:
                family.revoked_at = now
                family.revoke_reason = "refresh_reuse_detected"
            token_row.reuse_detected = True
            raise ApiError(code="AUTH_REFRESH_REUSED", message="Refresh token reuse detected.", status=401)

        token_row.consumed_at = now

        player_account = await self._session.scalar(
            select(PlayerAccountORM).where(PlayerAccountORM.user_id == token_row.user_id)
        )
        if player_account is None:
            raise ApiError(code="AUTH_PLAYER_LINK_MISSING", message="Player account is not linked.", status=500)

        return await self._issue_session_tokens(
            user_id=token_row.user_id,
            player_id=player_account.player_id,
            family_id=token_row.family_id,
            rotated_from=token_row.id,
        )

    async def logout(self, *, refresh_token: str) -> None:
        token_hash = hash_refresh_token(refresh_token)
        token_row = await self._session.scalar(
            select(RefreshTokenORM).where(RefreshTokenORM.token_hash == token_hash)
        )
        if token_row is None:
            return
        now = datetime.now(tz=timezone.utc)
        token_row.revoked_at = now
        family = await self._session.get(RefreshTokenFamilyORM, token_row.family_id)
        if family is not None and family.revoked_at is None:
            family.revoked_at = now
            family.revoke_reason = "logout"

    async def authenticate_access_token(self, *, bearer_token: str) -> Principal:
        try:
            payload = decode_access_token(bearer_token)
        except Exception as exc:  # noqa: BLE001
            raise ApiError(code="AUTH_INVALID_TOKEN", message="Access token is invalid.", status=401) from exc

        user_id = uuid.UUID(str(payload["sub"]))
        player_id = uuid.UUID(str(payload["pid"]))
        session_id = uuid.UUID(str(payload["sid"]))
        jti = uuid.UUID(str(payload["jti"]))

        user = await self._session.get(UserORM, user_id)
        if user is None or not user.is_active:
            raise ApiError(code="AUTH_INVALID_TOKEN", message="Access token is invalid.", status=401)

        family = await self._session.get(RefreshTokenFamilyORM, session_id)
        if family is None or family.user_id != user_id or family.revoked_at is not None:
            raise ApiError(code="AUTH_INVALID_TOKEN", message="Access token is invalid.", status=401)

        account = await self._session.scalar(
            select(PlayerAccountORM.player_id).where(PlayerAccountORM.user_id == user_id)
        )
        if account is None or account != player_id:
            raise ApiError(code="AUTH_INVALID_TOKEN", message="Access token is invalid.", status=401)

        return Principal(
            user_id=user_id,
            player_id=player_id,
            session_id=session_id,
            jti=jti,
        )

    async def ensure_sect_owner(self, *, player_id: uuid.UUID, sect_id: uuid.UUID) -> None:
        sect = await self._session.scalar(
            select(SectORM.id).where(and_(SectORM.id == sect_id, SectORM.player_id == player_id))
        )
        if sect is None:
            raise ApiError(
                code="AUTH_OWNERSHIP_VIOLATION",
                message="You do not own this sect.",
                status=403,
                details={"sect_id": str(sect_id)},
            )

    async def ensure_agent_owner(self, *, player_id: uuid.UUID, agent_id: uuid.UUID) -> None:
        owned_agent = await self._session.scalar(
            select(AgentORM.id)
            .join(SectORM, SectORM.id == AgentORM.sect_id)
            .where(and_(AgentORM.id == agent_id, SectORM.player_id == player_id))
        )
        if owned_agent is None:
            raise ApiError(
                code="AUTH_OWNERSHIP_VIOLATION",
                message="You do not own this agent.",
                status=403,
                details={"agent_id": str(agent_id)},
            )

    async def _issue_session_tokens(
        self,
        *,
        user_id: uuid.UUID,
        player_id: uuid.UUID,
        family_id: uuid.UUID | None = None,
        rotated_from: uuid.UUID | None = None,
    ) -> AuthTokens:
        now = datetime.now(tz=timezone.utc)
        family = None
        if family_id is not None:
            family = await self._session.get(RefreshTokenFamilyORM, family_id)
        if family is None:
            family = RefreshTokenFamilyORM(user_id=user_id, created_at=now)
            self._session.add(family)
            await self._session.flush()

        access_token, jti = issue_access_token(
            user_id=user_id,
            player_id=player_id,
            session_id=family.id,
            ttl_minutes=settings.jwt_access_ttl_minutes,
        )
        refresh_token, refresh_expires_at = issue_refresh_token(ttl_days=settings.jwt_refresh_ttl_days)
        refresh_row = RefreshTokenORM(
            family_id=family.id,
            user_id=user_id,
            token_hash=hash_refresh_token(refresh_token),
            jti=uuid.UUID(jti),
            issued_at=now,
            expires_at=refresh_expires_at,
            rotated_from=rotated_from,
        )
        self._session.add(refresh_row)
        return AuthTokens(access_token=access_token, refresh_token=refresh_token)

    async def _log_audit(self, *, user_id: uuid.UUID | None, event_type: str) -> None:
        self._session.add(
            AuthAuditEventORM(
                user_id=user_id,
                event_type=event_type,
                occurred_at=datetime.now(tz=timezone.utc),
                metadata_json={},
            )
        )
