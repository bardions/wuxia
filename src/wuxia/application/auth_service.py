"""Authentication and authorization application service."""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import and_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.core.api_errors import ApiError
from wuxia.core.config import settings
from wuxia.core.security import (
    decode_access_token,
    hash_password,
    hash_request_fingerprint,
    hash_refresh_token,
    issue_access_token,
    issue_refresh_token,
    verify_password,
)
from wuxia.domain.sect.models import (
    SectSpecialization,
    SectSpecializationTier,
    SectTier,
)
from wuxia.infrastructure.database.orm.auth import (
    AuthAuditEventORM,
    AuthRateLimitBucketORM,
    PlayerAccountORM,
    RefreshTokenFamilyORM,
    RefreshTokenORM,
    UserORM,
)
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.domain.events.models import EventParticipantRole, EventType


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


@dataclass(slots=True)
class AuthRequestMetadata:
    request_id: str
    ip_hash: str
    user_agent_hash: str


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def persist_security_side_effects(self) -> None:
        """Persist audit/rate-limit/lockout changes for handled auth failures."""
        await self._session.commit()

    async def register(
        self,
        *,
        email: str,
        username: str,
        password: str,
        sect_name: str | None = None,
        metadata: AuthRequestMetadata | None = None,
    ) -> AuthTokens:
        email = email.strip().lower()
        try:
            await self._apply_rate_limit(
                scope="register_ip",
                bucket_key=self._ip_bucket_key(metadata),
                limit=settings.auth_rate_limit_register_per_ip,
            )
        except ApiError:
            await self._log_audit(
                user_id=None,
                event_type="register_rate_limited",
                metadata=metadata,
            )
            raise

        existing_user = await self._session.scalar(select(UserORM).where(UserORM.email == email))
        if existing_user is not None:
            await self._log_audit(
                user_id=existing_user.id,
                event_type="register_failed",
                metadata=metadata,
                event_details={"reason": "email_exists"},
            )
            raise ApiError(code="AUTH_EMAIL_EXISTS", message="Email is already registered.", status=409)

        existing_player_email = await self._session.scalar(select(PlayerORM.id).where(PlayerORM.email == email))
        if existing_player_email is not None:
            await self._log_audit(
                user_id=None,
                event_type="register_failed",
                metadata=metadata,
                event_details={"reason": "email_exists"},
            )
            raise ApiError(code="AUTH_EMAIL_EXISTS", message="Email is already registered.", status=409)

        existing_username = await self._session.scalar(select(PlayerORM.id).where(PlayerORM.username == username))
        if existing_username is not None:
            await self._log_audit(
                user_id=None,
                event_type="register_failed",
                metadata=metadata,
                event_details={"reason": "username_exists"},
            )
            raise ApiError(code="AUTH_USERNAME_EXISTS", message="Username is already registered.", status=409)

        # Validate sect name if provided
        chosen_sect_name = (sect_name or "").strip()
        if chosen_sect_name:
            existing_sect = await self._session.scalar(
                select(SectORM.id).where(SectORM.name == chosen_sect_name)
            )
            if existing_sect is not None:
                await self._log_audit(
                    user_id=None,
                    event_type="register_failed",
                    metadata=metadata,
                    event_details={"reason": "sect_name_exists"},
                )
                raise ApiError(
                    code="SECT_NAME_EXISTS",
                    message=f"A sect named '{chosen_sect_name}' already exists. Please choose a different name.",
                    status=409,
                )
            final_sect_name = chosen_sect_name
        else:
            default_name = f"{username}'s Sect"
            existing_sect = await self._session.scalar(
                select(SectORM.id).where(SectORM.name == default_name)
            )
            if existing_sect is not None:
                final_sect_name = f"{username}'s Sect {str(uuid.uuid4())[:4]}"
            else:
                final_sect_name = default_name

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

        sect = SectORM(
            player_id=player.id,
            name=final_sect_name,
            tier=SectTier.MORTAL,
            qi_current=0.0,
            qi_lifetime_total=0.0,
            qi_last_updated=now,
            created_at=now,
            momentum_current=100.0,
            momentum_cap=100.0,
            momentum_last_updated=now,
            specialization=SectSpecialization.BALANCED,
            specialization_tier=SectSpecializationTier.FOUNDER,
            evolution_mastery_states={},
            evolution_identity_summary={},
        )
        self._session.add(sect)
        await self._session.flush()
        await self._provision_founder_roster(sect_id=sect.id, created_at=now)
        await self._record_foundation_scene(sect_id=sect.id, occurred_at=now)

        tokens = await self._issue_session_tokens(
            user_id=user.id,
            player_id=player.id,
            metadata=metadata,
        )
        await self._log_audit(user_id=user.id, event_type="register_success", metadata=metadata)
        return tokens

    async def _provision_founder_roster(
        self,
        *,
        sect_id: uuid.UUID,
        created_at: datetime,
    ) -> None:
        """Create the deterministic five-member cast for a new sect."""
        from wuxia.domain.agents.models import CultivationStage

        roster = (
            (
                "Sect Master",
                CultivationStage.FOUNDATION,
                {
                    "role": "sect_master",
                    "temperament": "balanced",
                    "leadership": "high",
                    "title": "Patriarch",
                    "dilemma": "Must balance the immediate safety of raw recruits with the long-term survival of the mountain lineage.",
                    "fear": "Failing the founding vow before the young disciples take root.",
                    "ambition": "Forge an enduring legacy that outlasts the turmoil of the realm.",
                    "behavior_cue": "Speaks with quiet, deliberate authority.",
                    "relationship_stake": "Holds final responsibility for every soul sheltered under the sect roof.",
                    "opening_line": "The mountain wind asks nothing of us. Our disciples, however, will ask for everything we have.",
                },
            ),
            (
                "Founding Elder",
                CultivationStage.FOUNDATION,
                {
                    "role": "founding_elder",
                    "temperament": "mentor",
                    "cultivation_rank": "high",
                    "latent_discipline": "alchemy",
                    "title": "Elder Ren",
                    "dilemma": "Watched an ancient archive burn in his youth; insists on disciplined rigor lest forgotten mistakes be repeated.",
                    "fear": "Seeing eager youths break their meridians on reckless shortcuts.",
                    "ambition": "Codify a pristine foundational canon and pass down uncorrupted techniques.",
                    "behavior_cue": "Inspects hand stances with unblinking scrutiny before speaking.",
                    "relationship_stake": "Demands obedience not out of pride, but out of memory of who was lost.",
                    "opening_line": "Form without discipline is mere flailing. Let us see if their breath matches their resolve.",
                },
            ),
            (
                "Martial Seed Disciple",
                CultivationStage.QI_CONDENSATION,
                {
                    "role": "disciple",
                    "latent_affinity": {"category": "weapon", "value": "spear"},
                    "title": "Mei",
                    "dilemma": "Fled a disgraced merchant clan; practices past exhaustion because she has nowhere else to turn.",
                    "fear": "Being dismissed as unworthy of the sect's deeper arts.",
                    "ambition": "Master the soaring spear form and protect the first home that gave her sanctuary.",
                    "behavior_cue": "Wraps calloused knuckles tightly and avoids meeting an elder's gaze when uncertain.",
                    "relationship_stake": "Seeks Elder Ren's approval while quietly dreading his disappointment.",
                    "opening_line": "If I repeat the form ten more times before sundown, my hands will remember what my fear forgets.",
                },
            ),
            (
                "Elemental Seed Disciple",
                CultivationStage.QI_CONDENSATION,
                {
                    "role": "disciple",
                    "latent_affinity": {"category": "element", "value": "fire"},
                    "title": "Li Shen",
                    "dilemma": "Carries an unpredictable fiery qi talent that surges when challenged; torn between cautious restraint and blazing ambition.",
                    "fear": "Losing control during a breakthrough and injuring a fellow disciple.",
                    "ambition": "Tame the inner flame and forge a signature technique recognized across the provinces.",
                    "behavior_cue": "Constantly rolls a warm copper token between his fingers when meditating.",
                    "relationship_stake": "Competes with Mei for first honors while secretly watching her back during drills.",
                    "opening_line": "The fire inside does not want to wait for tomorrow. But I will hold it if the Master commands.",
                },
            ),
            (
                "Discipline Seed Disciple",
                CultivationStage.QI_CONDENSATION,
                {
                    "role": "disciple",
                    "latent_affinity": {"category": "discipline", "value": "scholar"},
                    "title": "Han Zhen",
                    "dilemma": "Prefers ancient commentary and diagram study over brute drills; feels out of place among weapon masters.",
                    "fear": "Being judged as fragile or useless in times of sect conflict.",
                    "ambition": "Decipher forgotten cultivation treatises and unlock the tactical edge of the lineage.",
                    "behavior_cue": "Annotates parchment margins even while resting between martial sets.",
                    "relationship_stake": "Relies on fellow disciples for physical protection while offering them strategic counsel.",
                    "opening_line": "Every stance is an equation written in balance. If the angle is correct, the strike cannot fail.",
                },
            ),
        )
        existing_names = set(
            (
                await self._session.scalars(
                    select(AgentORM.name).where(AgentORM.sect_id == sect_id)
                )
            ).all()
        )
        agents = [
            AgentORM(
                sect_id=sect_id,
                name=name,
                cultivation_stage=stage,
                qi_affinity=1.0,
                loyalty=0.8 if role_metadata["role"] != "sect_master" else 1.0,
                traits=[role_metadata],
                goals=[],
                created_at=created_at,
            )
            for name, stage, role_metadata in roster
            if name not in existing_names
        ]
        if agents:
            self._session.add_all(agents)

    async def _record_foundation_scene(self, *, sect_id: uuid.UUID, occurred_at: datetime) -> None:
        agents = list(
            (
                await self._session.scalars(
                    select(AgentORM).where(AgentORM.sect_id == sect_id).order_by(AgentORM.created_at.asc(), AgentORM.id.asc())
                )
            ).all()
        )
        if len(agents) < 5:
            return
        event = EventORM(
            sect_id=sect_id,
            event_type=EventType.RITUAL,
            severity=0.2,
            context={
                "system": "founding_era",
                "scene": "Before the first lesson, the founding circle gathered beneath the new roof. The elder corrected a disciple's stance while two others watched from the steps.",
                "tension": "The young disciples are waiting to learn whether this place will ask them to obey, compete, or speak.",
                "who_noticed": agents[1].name,
                "next_question": f"Who will you meet first, and how will you meet them?",
                "response_options": [
                    {"kind": "stay_with_them", "label": "Stay with them", "description": "Remain after practice and let them try again."},
                    {"kind": "ask_what_they_saw", "label": "Ask what they saw", "description": "Listen for what the elder may have missed."},
                    {"kind": "invite_them_to_speak", "label": "Invite them to speak", "description": "Give their first honest opinion room to be heard."},
                ],
                "resolution_mode": "founding_scene",
            },
            occurred_at=occurred_at,
        )
        self._session.add(event)
        await self._session.flush()
        roles = [EventParticipantRole.INITIATOR, EventParticipantRole.WITNESS, EventParticipantRole.TARGET, EventParticipantRole.TARGET, EventParticipantRole.TARGET]
        for agent, role in zip(agents, roles, strict=False):
            self._session.add(EventParticipantORM(event_id=event.id, agent_id=agent.id, role=role))
        await self._session.flush()

    async def login(
        self,
        *,
        email: str,
        password: str,
        metadata: AuthRequestMetadata | None = None,
    ) -> AuthTokens:
        normalized_email = email.strip().lower()
        account_key = self._email_bucket_key(normalized_email)

        try:
            await self._apply_rate_limit(
                scope="login_ip",
                bucket_key=self._ip_bucket_key(metadata),
                limit=settings.auth_rate_limit_login_per_ip,
            )
            await self._apply_rate_limit(
                scope="login_account",
                bucket_key=account_key,
                limit=settings.auth_rate_limit_login_per_account,
            )
        except ApiError:
            await self._log_audit(
                user_id=None,
                event_type="login_rate_limited",
                metadata=metadata,
                event_details={"email_key": account_key},
            )
            raise

        user = await self._session.scalar(select(UserORM).where(UserORM.email == normalized_email))

        now = datetime.now(tz=timezone.utc)
        if user is not None and user.lockout_until is not None and user.lockout_until > now:
            retry_after_seconds = int((user.lockout_until - now).total_seconds())
            await self._log_audit(
                user_id=user.id,
                event_type="login_locked",
                metadata=metadata,
                event_details={"retry_after_seconds": max(1, retry_after_seconds)},
            )
            raise ApiError(
                code="AUTH_ACCOUNT_LOCKED",
                message="Too many failed attempts. Try again later.",
                status=429,
                details={"retry_after_seconds": max(1, retry_after_seconds)},
            )

        if user is None or not verify_password(password, user.password_hash):
            lockout_seconds = 0
            if user is not None:
                lockout_seconds = self._record_failed_login_attempt(user=user, now=now)
            await self._log_audit(
                user_id=user.id if user else None,
                event_type="login_failed",
                metadata=metadata,
                event_details={"lockout_seconds": lockout_seconds},
            )
            raise ApiError(code="AUTH_INVALID_CREDENTIALS", message="Invalid credentials.", status=401)
        if not user.is_active:
            await self._log_audit(user_id=user.id, event_type="login_inactive_user", metadata=metadata)
            raise ApiError(code="AUTH_INACTIVE_USER", message="User is inactive.", status=403)

        self._reset_failed_login_state(user)

        player_account = await self._session.scalar(
            select(PlayerAccountORM).where(PlayerAccountORM.user_id == user.id)
        )
        if player_account is None:
            raise ApiError(code="AUTH_PLAYER_LINK_MISSING", message="Player account is not linked.", status=500)

        tokens = await self._issue_session_tokens(
            user_id=user.id,
            player_id=player_account.player_id,
            metadata=metadata,
        )
        await self._log_audit(user_id=user.id, event_type="login_success", metadata=metadata)
        return tokens

    async def refresh(
        self,
        *,
        refresh_token: str,
        metadata: AuthRequestMetadata | None = None,
    ) -> AuthTokens:
        try:
            await self._apply_rate_limit(
                scope="refresh_ip",
                bucket_key=self._ip_bucket_key(metadata),
                limit=settings.auth_rate_limit_refresh_per_ip,
            )
        except ApiError:
            await self._log_audit(user_id=None, event_type="refresh_rate_limited", metadata=metadata)
            raise

        token_hash = hash_refresh_token(refresh_token)
        try:
            await self._apply_rate_limit(
                scope="refresh_token",
                bucket_key=f"refresh:{token_hash[:32]}",
                limit=settings.auth_rate_limit_refresh_per_token,
            )
        except ApiError:
            await self._log_audit(
                user_id=None,
                event_type="refresh_rate_limited",
                metadata=metadata,
                event_details={"token_key": token_hash[:16]},
            )
            raise

        token_row = await self._session.scalar(
            select(RefreshTokenORM)
            .where(RefreshTokenORM.token_hash == token_hash)
            .with_for_update()
        )
        if token_row is None:
            await self._log_audit(user_id=None, event_type="refresh_failed", metadata=metadata)
            raise ApiError(code="AUTH_REFRESH_INVALID", message="Refresh token is invalid.", status=401)
        family = await self._session.get(RefreshTokenFamilyORM, token_row.family_id)
        if family is None or family.revoked_at is not None:
            await self._log_audit(
                user_id=token_row.user_id,
                event_type="refresh_failed",
                metadata=metadata,
                event_details={"reason": "family_revoked"},
            )
            raise ApiError(code="AUTH_REFRESH_REVOKED", message="Refresh token is revoked or expired.", status=401)
        now = datetime.now(tz=timezone.utc)
        if token_row.revoked_at is not None or token_row.expires_at <= now:
            await self._log_audit(
                user_id=token_row.user_id,
                event_type="refresh_failed",
                metadata=metadata,
                event_details={"reason": "revoked_or_expired"},
            )
            raise ApiError(code="AUTH_REFRESH_REVOKED", message="Refresh token is revoked or expired.", status=401)
        if token_row.consumed_at is not None:
            if family is not None and family.revoked_at is None:
                family.revoked_at = now
                family.revoke_reason = "refresh_reuse_detected"
            token_row.reuse_detected = True
            await self._log_audit(
                user_id=token_row.user_id,
                event_type="refresh_reuse_detected",
                metadata=metadata,
            )
            raise ApiError(code="AUTH_REFRESH_REUSED", message="Refresh token reuse detected.", status=401)

        token_row.consumed_at = now

        player_account = await self._session.scalar(
            select(PlayerAccountORM).where(PlayerAccountORM.user_id == token_row.user_id)
        )
        if player_account is None:
            raise ApiError(code="AUTH_PLAYER_LINK_MISSING", message="Player account is not linked.", status=500)

        tokens = await self._issue_session_tokens(
            user_id=token_row.user_id,
            player_id=player_account.player_id,
            family_id=token_row.family_id,
            rotated_from=token_row.id,
            metadata=metadata,
        )
        await self._log_audit(user_id=token_row.user_id, event_type="refresh_success", metadata=metadata)
        return tokens

    async def logout(self, *, refresh_token: str, metadata: AuthRequestMetadata | None = None) -> None:
        try:
            await self._apply_rate_limit(
                scope="logout_ip",
                bucket_key=self._ip_bucket_key(metadata),
                limit=settings.auth_rate_limit_logout_per_ip,
            )
        except ApiError:
            await self._log_audit(user_id=None, event_type="logout_rate_limited", metadata=metadata)
            raise

        token_hash = hash_refresh_token(refresh_token)
        token_row = await self._session.scalar(
            select(RefreshTokenORM).where(RefreshTokenORM.token_hash == token_hash)
        )
        if token_row is None:
            await self._log_audit(user_id=None, event_type="logout_success", metadata=metadata)
            return
        now = datetime.now(tz=timezone.utc)
        token_row.revoked_at = now
        family = await self._session.get(RefreshTokenFamilyORM, token_row.family_id)
        if family is not None and family.revoked_at is None:
            family.revoked_at = now
            family.revoke_reason = "logout"
        await self._log_audit(user_id=token_row.user_id, event_type="logout_success", metadata=metadata)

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
        metadata: AuthRequestMetadata | None = None,
    ) -> AuthTokens:
        now = datetime.now(tz=timezone.utc)
        family = None
        if family_id is not None:
            family = await self._session.get(RefreshTokenFamilyORM, family_id)
        if family is None:
            family = RefreshTokenFamilyORM(
                user_id=user_id,
                created_at=now,
                user_agent_hash=metadata.user_agent_hash if metadata else None,
                ip_hash=metadata.ip_hash if metadata else None,
            )
            self._session.add(family)
            await self._session.flush()
        elif metadata is not None:
            if family.user_agent_hash is None:
                family.user_agent_hash = metadata.user_agent_hash
            if family.ip_hash is None:
                family.ip_hash = metadata.ip_hash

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

    async def _log_audit(
        self,
        *,
        user_id: uuid.UUID | None,
        event_type: str,
        metadata: AuthRequestMetadata | None = None,
        event_details: dict | None = None,
    ) -> None:
        self._session.add(
            AuthAuditEventORM(
                user_id=user_id,
                event_type=event_type,
                occurred_at=datetime.now(tz=timezone.utc),
                request_id=metadata.request_id if metadata else None,
                ip_hash=metadata.ip_hash if metadata else None,
                user_agent_hash=metadata.user_agent_hash if metadata else None,
                metadata_json=event_details or {},
            )
        )

    async def _apply_rate_limit(self, *, scope: str, bucket_key: str, limit: int) -> None:
        now = datetime.now(tz=timezone.utc)
        lock_identity = f"auth-rate-limit:{scope}:{bucket_key}"
        await self._session.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:lock_identity, 0))"),
            {"lock_identity": lock_identity},
        )
        bucket = await self._session.scalar(
            select(AuthRateLimitBucketORM)
            .where(
                AuthRateLimitBucketORM.scope == scope,
                AuthRateLimitBucketORM.bucket_key == bucket_key,
            )
            .with_for_update()
        )

        if bucket is None:
            bucket = AuthRateLimitBucketORM(
                scope=scope,
                bucket_key=bucket_key,
                window_started_at=now,
                request_count=0,
                blocked_until=None,
                last_request_at=now,
                created_at=now,
                updated_at=now,
            )
            self._session.add(bucket)
            await self._session.flush()

        if bucket.blocked_until is not None and bucket.blocked_until > now:
            retry_after_seconds = int((bucket.blocked_until - now).total_seconds())
            raise ApiError(
                code="AUTH_RATE_LIMITED",
                message="Too many authentication requests. Slow down and retry later.",
                status=429,
                details={"retry_after_seconds": max(1, retry_after_seconds), "scope": scope},
            )

        window_seconds = settings.auth_rate_limit_window_seconds
        if (now - bucket.window_started_at).total_seconds() >= window_seconds:
            bucket.window_started_at = now
            bucket.request_count = 0
            bucket.blocked_until = None

        bucket.request_count += 1
        bucket.last_request_at = now
        bucket.updated_at = now

        if bucket.request_count > limit:
            overflow_attempts = bucket.request_count - limit
            block_seconds = self._compute_exponential_backoff_seconds(
                overflow_attempts=overflow_attempts,
                base_seconds=settings.auth_rate_limit_block_base_seconds,
                max_seconds=settings.auth_rate_limit_block_max_seconds,
            )
            bucket.blocked_until = now + timedelta(seconds=block_seconds)
            raise ApiError(
                code="AUTH_RATE_LIMITED",
                message="Too many authentication requests. Slow down and retry later.",
                status=429,
                details={"retry_after_seconds": block_seconds, "scope": scope},
            )

    @staticmethod
    def _compute_exponential_backoff_seconds(*, overflow_attempts: int, base_seconds: int, max_seconds: int) -> int:
        steps = max(1, overflow_attempts)
        return min(max_seconds, base_seconds * (2 ** (steps - 1)))

    @staticmethod
    def _reset_failed_login_state(user: UserORM) -> None:
        user.failed_login_attempts = 0
        user.last_failed_login_at = None
        user.lockout_until = None

    @staticmethod
    def _compute_lockout_seconds(*, failed_attempts: int) -> int:
        overflow = failed_attempts - settings.auth_login_lockout_threshold
        if overflow < 0:
            return 0
        return AuthService._compute_exponential_backoff_seconds(
            overflow_attempts=overflow + 1,
            base_seconds=settings.auth_login_lockout_base_seconds,
            max_seconds=settings.auth_login_lockout_max_seconds,
        )

    def _record_failed_login_attempt(self, *, user: UserORM, now: datetime) -> int:
        prior_failure = user.last_failed_login_at
        if (
            prior_failure is None
            or (now - prior_failure).total_seconds() > settings.auth_login_failure_window_seconds
        ):
            user.failed_login_attempts = 0

        user.failed_login_attempts += 1
        user.last_failed_login_at = now

        lockout_seconds = self._compute_lockout_seconds(failed_attempts=user.failed_login_attempts)
        if lockout_seconds > 0:
            user.lockout_until = now + timedelta(seconds=lockout_seconds)
        return lockout_seconds

    @staticmethod
    def _ip_bucket_key(metadata: AuthRequestMetadata | None) -> str:
        return metadata.ip_hash if metadata else "ip:unknown"

    @staticmethod
    def _email_bucket_key(email: str) -> str:
        return f"email:{hash_request_fingerprint(email, purpose='auth_email')}"
