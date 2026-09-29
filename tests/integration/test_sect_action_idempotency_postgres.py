"""Real Postgres integration checks for sect-action idempotency persistence."""

from __future__ import annotations

import asyncio
import os
import uuid
from datetime import UTC, datetime, timezone

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import wuxia.main as main_module
import wuxia.infrastructure.database.orm  # noqa: F401
from wuxia.api import dependencies
from wuxia.api.public import _get_player_mutation_replay, _store_player_mutation_response
from wuxia.application.auth_service import Principal
from wuxia.core.api_errors import ApiError
from wuxia.domain.sect.models import SectTier
from wuxia.infrastructure.database.base import Base
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.player_mutation_idempotency import PlayerMutationIdempotencyORM
from wuxia.infrastructure.database.orm.sect_action_idempotency import SectActionIdempotencyORM
from wuxia.infrastructure.database.orm.sects import SectORM

POSTGRES_INTEGRATION_URL = os.getenv("POSTGRES_INTEGRATION_URL")

pytestmark = pytest.mark.skipif(
    not POSTGRES_INTEGRATION_URL,
    reason="POSTGRES_INTEGRATION_URL is not configured for integration tests.",
)


@pytest_asyncio.fixture(scope="function")
async def integration_engine():
    assert POSTGRES_INTEGRATION_URL is not None
    engine = create_async_engine(POSTGRES_INTEGRATION_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    try:
        yield engine
    finally:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        await engine.dispose()


@pytest_asyncio.fixture
async def session_factory(integration_engine):
    return async_sessionmaker(bind=integration_engine, class_=AsyncSession, expire_on_commit=False)


@pytest_asyncio.fixture
async def clean_sect_action_tables(session_factory):
    async with session_factory() as session:
        await session.execute(
            text(
                """
                TRUNCATE TABLE
                    sect_action_idempotency,
                    player_mutation_idempotency,
                    sects,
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
                    sect_action_idempotency,
                    player_mutation_idempotency,
                    sects,
                    players
                RESTART IDENTITY CASCADE
                """
            )
        )
        await session.commit()


@pytest.mark.asyncio
async def test_sect_action_idempotency_persists_and_replays_with_real_db_session(
    session_factory,
    clean_sect_action_tables,
) -> None:
    owner_player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    async with session_factory() as session:
        session.add(
            PlayerORM(
                id=owner_player_id,
                username=f"keeper-{uuid.uuid4().hex[:8]}",
                email=f"keeper-{uuid.uuid4().hex[:8]}@example.com",
                created_at=now,
                last_active_at=now,
            )
        )
        session.add(
            SectORM(
                id=sect_id,
                player_id=owner_player_id,
                name=f"Iron Fist {uuid.uuid4().hex[:6]}",
                tier=SectTier.MORTAL,
                qi_current=200.0,
                qi_lifetime_total=500.0,
                qi_last_updated=now,
                created_at=now,
                momentum_current=80.0,
                momentum_cap=100.0,
                momentum_last_updated=now,
            )
        )
        await session.commit()

    async def _session_override() -> AsyncSession:
        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=owner_player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    class _AuthServiceNoop:
        async def ensure_sect_owner(self, *, player_id: uuid.UUID, sect_id: uuid.UUID) -> None:
            return

    app = main_module.app
    app.dependency_overrides[dependencies.get_session] = _session_override
    app.dependency_overrides[dependencies.get_current_principal] = _principal_override
    app.dependency_overrides[dependencies.get_auth_service] = lambda: _AuthServiceNoop()

    try:
        payload = {
            "sect_id": str(sect_id),
            "action": "train_disciple",
            "sect_size": 1,
            "efficiency_bonus": 0,
        }
        headers = {"Idempotency-Key": "decision-persist-001"}

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            first = await client.post("/api/v1/sect-actions", json=payload, headers=headers)
            first_payload = first.json()
            # Simulate a committed request whose response was lost by discarding it before retry.
            second = await client.post("/api/v1/sect-actions", json=payload, headers=headers)

        assert first.status_code == 201, first.text
        assert second.status_code == 201, second.text
        assert second.json() == first_payload

        async with session_factory() as session:
            rows = (
                await session.execute(
                    select(SectActionIdempotencyORM).where(
                        SectActionIdempotencyORM.player_id == owner_player_id,
                        SectActionIdempotencyORM.idempotency_key == "decision-persist-001",
                    )
                )
            ).scalars().all()

        assert len(rows) == 1
        assert rows[0].sect_id == sect_id
        assert rows[0].request_hash
        assert rows[0].response_payload["action"] == "train_disciple"

        async with session_factory() as session:
            persisted_sect = await session.get(SectORM, sect_id)

        assert persisted_sect is not None
        assert persisted_sect.momentum_current == first_payload["momentum_after"]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_arrival_letter_concurrent_same_key_requests_replay_once(
    session_factory,
    clean_sect_action_tables,
) -> None:
    player_id = uuid.uuid4()
    now = datetime.now(UTC)

    async with session_factory() as session:
        session.add(
            PlayerORM(
                id=player_id,
                username=f"arrival-{uuid.uuid4().hex[:8]}",
                email=f"arrival-{uuid.uuid4().hex[:8]}@example.com",
                created_at=now,
                last_active_at=now,
            )
        )
        await session.commit()

    async def _session_override() -> AsyncSession:
        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    async def _principal_override() -> Principal:
        return Principal(
            user_id=uuid.uuid4(),
            player_id=player_id,
            session_id=uuid.uuid4(),
            jti=uuid.uuid4(),
        )

    app = main_module.app
    app.dependency_overrides[dependencies.get_session] = _session_override
    app.dependency_overrides[dependencies.get_current_principal] = _principal_override

    try:
        headers = {"Idempotency-Key": "arrival-concurrent-001"}
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            first, second = await asyncio.gather(
                client.post("/api/v1/player/onboarding/arrival-letter", headers=headers),
                client.post("/api/v1/player/onboarding/arrival-letter", headers=headers),
            )

        assert first.status_code == 200, first.text
        assert second.status_code == 200, second.text
        assert second.json() == first.json()

        async with session_factory() as session:
            records = (
                await session.execute(
                    select(PlayerMutationIdempotencyORM).where(
                        PlayerMutationIdempotencyORM.player_id == player_id,
                        PlayerMutationIdempotencyORM.operation == "arrival_letter.complete",
                        PlayerMutationIdempotencyORM.idempotency_key == "arrival-concurrent-001",
                    )
                )
            ).scalars().all()
            persisted_player = await session.get(PlayerORM, player_id)

        assert len(records) == 1
        assert records[0].response_payload == first.json()
        assert persisted_player is not None
        assert persisted_player.arrival_letter_completed_at is not None
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_player_mutation_concurrent_payload_mismatch_conflicts_once(
    session_factory,
    clean_sect_action_tables,
) -> None:
    player_id = uuid.uuid4()
    now = datetime.now(UTC)
    async with session_factory() as session:
        session.add(
            PlayerORM(
                id=player_id,
                username=f"conflict-{uuid.uuid4().hex[:8]}",
                email=f"conflict-{uuid.uuid4().hex[:8]}@example.com",
                created_at=now,
                last_active_at=now,
            )
        )
        await session.commit()

    async def submit(payload: dict[str, object]) -> tuple[str, dict[str, object] | None]:
        async with session_factory() as session:
            try:
                replay = await _get_player_mutation_replay(
                    session=session,
                    player_id=player_id,
                    operation="notification.acknowledge",
                    idempotency_key="notification-race-001",
                    request_payload=payload,
                )
                if replay is not None:
                    await session.commit()
                    return "replay", replay
                response = {"accepted": True, "event_id": payload["event_id"]}
                await _store_player_mutation_response(
                    session=session,
                    player_id=player_id,
                    operation="notification.acknowledge",
                    idempotency_key="notification-race-001",
                    request_payload=payload,
                    response_payload=response,
                )
                await session.commit()
                return "stored", response
            except ApiError as error:
                await session.rollback()
                if error.status != 409 or error.code != "IDEMPOTENCY_KEY_CONFLICT":
                    raise
                return "conflict", None

    first_payload = {"event_id": str(uuid.uuid4())}
    second_payload = {"event_id": str(uuid.uuid4())}
    outcomes = await asyncio.gather(submit(first_payload), submit(second_payload))

    assert sorted(outcome for outcome, _ in outcomes) == ["conflict", "stored"]
    stored_response = next(response for outcome, response in outcomes if outcome == "stored")
    assert stored_response in (
        {"accepted": True, "event_id": first_payload["event_id"]},
        {"accepted": True, "event_id": second_payload["event_id"]},
    )

    async with session_factory() as session:
        records = (
            await session.execute(
                select(PlayerMutationIdempotencyORM).where(
                    PlayerMutationIdempotencyORM.player_id == player_id,
                    PlayerMutationIdempotencyORM.operation == "notification.acknowledge",
                    PlayerMutationIdempotencyORM.idempotency_key == "notification-race-001",
                )
            )
        ).scalars().all()

    assert len(records) == 1
    assert records[0].response_payload == stored_response
