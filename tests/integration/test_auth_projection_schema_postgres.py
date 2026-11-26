"""Verify auth and projection metadata on disposable PostgreSQL."""

import os
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import inspect
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

import wuxia.infrastructure.database.orm  # noqa: F401
from wuxia.infrastructure.database.base import Base
from wuxia.infrastructure.database.orm.auth import (
    AuthRateLimitBucketORM,
    RefreshTokenFamilyORM,
    RefreshTokenORM,
    UserORM,
)
from wuxia.infrastructure.database.orm.players import PlayerORM


def disposable_url():
    raw_url = os.getenv("WUXIA_DISPOSABLE_SCHEMA_TEST_URL")
    if not raw_url:
        pytest.skip("Set WUXIA_DISPOSABLE_SCHEMA_TEST_URL to a private disposable cluster")
    url = make_url(raw_url)
    socket_dir = Path(url.query.get("host", ""))
    assert url.drivername == "postgresql+asyncpg" and url.host is None
    assert socket_dir.parent == Path("/tmp") and socket_dir.name.startswith("wuxia-drift-")
    assert not socket_dir.is_symlink() and socket_dir.is_dir()
    assert socket_dir.stat().st_uid == os.getuid() and socket_dir.stat().st_mode & 0o077 == 0
    return url


@pytest.mark.asyncio
async def test_auth_projection_metadata_matches_migrations() -> None:
    tables = {
        "users", "players", "player_accounts", "refresh_tokens", "auth_rate_limit_buckets",
        "player_notifications", "worker_failure_ticks", "story_issue_threads",
        "story_issue_thread_events", "story_issue_participants",
    }
    indexes = {
        "users": {"uq_users_email_lower": None, "ix_users_email": ["email"]},
        "players": {
            "uq_players_email_lower": None, "ix_players_email": ["email"],
            "ix_players_username": ["username"],
        },
        "player_accounts": {"ix_player_accounts_user_id": ["user_id"]},
        "refresh_tokens": {
            "ix_refresh_tokens_jti": ["jti"], "ix_refresh_tokens_token_hash": ["token_hash"],
        },
        "auth_rate_limit_buckets": {
            "ix_auth_rate_limit_buckets_scope_updated": ["scope", "updated_at"],
            "ix_auth_rate_limit_buckets_blocked_until": ["blocked_until"],
        },
        "player_notifications": {
            "ix_player_notifications_unread": ["player_id", "dismissed_at", "acknowledged_at"],
        },
    }
    unique_names = {
        "users": {"uq_users_email"},
        "players": {"uq_players_email", "uq_players_username"},
        "player_accounts": {"uq_player_accounts_user_id"},
        "refresh_tokens": {"uq_refresh_tokens_token_hash", "uq_refresh_tokens_jti"},
        "auth_rate_limit_buckets": {"uq_auth_rate_limit_scope_key"},
        "player_notifications": {"uq_player_notifications_player_event"},
    }
    checks = {
        "worker_failure_ticks": {"worker_failure_ticks_failure_count_check"},
        "story_issue_threads": {"story_issue_threads_status_check"},
        "story_issue_thread_events": {"story_issue_thread_events_transition_check"},
    }
    engine = create_async_engine(disposable_url())
    try:
        async with engine.connect() as connection:
            def compare(sync_connection):
                inspector = inspect(sync_connection)
                for table in tables:
                    reflected = {
                        item["name"]: item for item in inspector.get_indexes(table)
                        if not item.get("duplicates_constraint")
                    }
                    for name, columns in indexes.get(table, {}).items():
                        item = reflected[name]
                        if columns is None:
                            assert item["unique"] and "lower" in item["expressions"][0]
                        else:
                            assert not item["unique"] and item["column_names"] == columns
                    if table in unique_names:
                        assert {
                            item["name"] for item in inspector.get_unique_constraints(table)
                        } == unique_names[table]
                    if table in checks:
                        assert {
                            item["name"] for item in inspector.get_check_constraints(table)
                        } == checks[table]
                operations = compare_metadata(
                    MigrationContext.configure(
                        sync_connection, opts={"compare_server_default": True}
                    ),
                    Base.metadata,
                )
                flat = [
                    item for operation in operations
                    for item in (operation if isinstance(operation, list) else [operation])
                ]
                drift = []
                for operation in flat:
                    kind = operation[0]
                    if kind.startswith("modify_") or kind in {"add_column", "remove_column"}:
                        table = operation[2]
                    else:
                        table = getattr(getattr(operation[1], "table", None), "name", None)
                    if table in tables:
                        drift.append(operation)
                assert not drift, drift

            await connection.run_sync(compare)
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_auth_identity_and_retry_constraints_are_preserved() -> None:
    engine = create_async_engine(disposable_url())
    try:
        async with engine.connect() as connection:
            transaction = await connection.begin()
            async with AsyncSession(connection, expire_on_commit=False) as session:
                now = datetime.now(UTC)
                email = f"schema-{uuid.uuid4()}@example.test"
                user = UserORM(
                    id=uuid.uuid4(), email=email, password_hash="synthetic",
                    password_changed_at=now, created_at=now, updated_at=now,
                )
                session.add(user)
                await session.flush()
                with pytest.raises(IntegrityError):
                    async with session.begin_nested():
                        session.add(UserORM(
                            id=uuid.uuid4(), email=email.upper(), password_hash="synthetic",
                            password_changed_at=now, created_at=now, updated_at=now,
                        ))
                        await session.flush()
                player_email = f"schema-{uuid.uuid4()}@example.test"
                session.add(PlayerORM(
                    id=uuid.uuid4(), email=player_email, username=f"user-{uuid.uuid4()}",
                    created_at=now, last_active_at=now,
                ))
                await session.flush()
                with pytest.raises(IntegrityError):
                    async with session.begin_nested():
                        session.add(PlayerORM(
                            id=uuid.uuid4(), email=player_email.upper(),
                            username=f"user-{uuid.uuid4()}",
                            created_at=now, last_active_at=now,
                        ))
                        await session.flush()
                family = RefreshTokenFamilyORM(id=uuid.uuid4(), user_id=user.id, created_at=now)
                session.add(family)
                await session.flush()
                token = RefreshTokenORM(
                    id=uuid.uuid4(), family_id=family.id, user_id=user.id,
                    token_hash="synthetic-hash", jti=uuid.uuid4(), issued_at=now,
                    expires_at=now + timedelta(days=1),
                )
                bucket = AuthRateLimitBucketORM(
                    id=uuid.uuid4(), scope="synthetic", bucket_key="synthetic",
                    window_started_at=now, last_request_at=now, created_at=now, updated_at=now,
                )
                session.add_all((token, bucket))
                await session.flush()
                for duplicate in (
                    RefreshTokenORM(
                        id=uuid.uuid4(), family_id=family.id, user_id=user.id,
                        token_hash=token.token_hash, jti=uuid.uuid4(), issued_at=now,
                        expires_at=now + timedelta(days=1),
                    ),
                    AuthRateLimitBucketORM(
                        id=uuid.uuid4(), scope=bucket.scope, bucket_key=bucket.bucket_key,
                        window_started_at=now, last_request_at=now, created_at=now, updated_at=now,
                    ),
                ):
                    with pytest.raises(IntegrityError):
                        async with session.begin_nested():
                            session.add(duplicate)
                            await session.flush()
            await transaction.rollback()
    finally:
        await engine.dispose()
