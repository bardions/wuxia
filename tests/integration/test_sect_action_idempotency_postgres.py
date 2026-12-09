"""Real Postgres integration checks for sect-action idempotency persistence."""

from __future__ import annotations

import asyncio
import os
import uuid
from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

import wuxia.infrastructure.database.orm  # noqa: F401
import wuxia.main as main_module
from wuxia.api import dependencies
from wuxia.api.public import _get_player_mutation_replay, _store_player_mutation_response
from wuxia.application.auth_service import Principal
from wuxia.core.api_errors import ApiError
from wuxia.core.config import settings
from wuxia.domain.agents.models import CultivationStage
from wuxia.domain.events.models import EventType
from wuxia.domain.sect.models import SectTier
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.player_mutation_idempotency import (
    PlayerMutationIdempotencyORM,
)
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.relationship_changes import RelationshipChangeORM
from wuxia.infrastructure.database.orm.sect_action_idempotency import SectActionIdempotencyORM
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.repositories import SQLAlchemySectActionIdempotencyRepository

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


async def _overlapped_sect_action_posts(
    client, session_factory, monkeypatch, payloads, headers
):
    """Require the second real connection to block on the first player's lock."""
    original_lock = SQLAlchemySectActionIdempotencyRepository.lock_player_scope
    first_lock_acquired = asyncio.Event()
    second_lock_started = asyncio.Event()
    release_first = asyncio.Event()
    second_backend_pid: int | None = None
    lock_calls = 0

    async def hold_first_player_lock(repository, *, player_id):
        nonlocal lock_calls, second_backend_pid
        lock_calls += 1
        if lock_calls == 1:
            await original_lock(repository, player_id=player_id)
            first_lock_acquired.set()
            await release_first.wait()
            return
        if lock_calls == 2:
            second_backend_pid = await repository._session.scalar(
                text("SELECT pg_backend_pid()")
            )
            second_lock_started.set()
        await original_lock(repository, player_id=player_id)

    first_request = None
    second_request = None
    with monkeypatch.context() as lock_patch:
        lock_patch.setattr(
            SQLAlchemySectActionIdempotencyRepository,
            "lock_player_scope",
            hold_first_player_lock,
        )
        first_request = asyncio.create_task(
            client.post("/api/v1/sect-actions", json=payloads[0], headers=headers)
        )
        try:
            await asyncio.wait_for(first_lock_acquired.wait(), timeout=5)
            second_request = asyncio.create_task(
                client.post("/api/v1/sect-actions", json=payloads[1], headers=headers)
            )
            await asyncio.wait_for(second_lock_started.wait(), timeout=5)
            assert second_backend_pid is not None
            async with session_factory() as monitor:
                blockers = []
                for _ in range(50):
                    blockers = await monitor.scalar(
                        text("SELECT pg_blocking_pids(:pid)"),
                        {"pid": second_backend_pid},
                    )
                    if blockers:
                        break
                    await asyncio.sleep(0.02)
            assert blockers, "the second request was not blocked by the first player lock"
            release_first.set()
            return await asyncio.wait_for(
                asyncio.gather(first_request, second_request), timeout=10
            )
        finally:
            release_first.set()
            pending_requests = [
                request
                for request in (first_request, second_request)
                if request is not None and not request.done()
            ]
            for request in pending_requests:
                request.cancel()
            if pending_requests:
                await asyncio.gather(*pending_requests, return_exceptions=True)


@pytest.mark.asyncio
async def test_sect_action_idempotency_persists_and_replays_with_real_db_session(
    session_factory,
    clean_sect_action_tables,
    monkeypatch,
) -> None:
    monkeypatch.setattr(settings, "research_focus_enabled", True)
    owner_player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    second_sect_id = uuid.uuid4()
    now = datetime.now(UTC)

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
        session.add(
            SectORM(
                id=second_sect_id,
                player_id=owner_player_id,
                name=f"Jade Cloud {uuid.uuid4().hex[:6]}",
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
            active = await client.get(
                "/api/v1/sect-actions/active", params={"sect_id": str(sect_id)}
            )

        assert first.status_code == 201, first.text
        assert second.status_code == 201, second.text
        assert second.json() == first_payload
        assert active.status_code == 200, active.text
        assert len(active.json()) == 1
        assert active.json()[0]["event_id"] == first_payload["event_id"]

        async with session_factory() as session:
            rows = (
                (
                    await session.execute(
                        select(SectActionIdempotencyORM).where(
                            SectActionIdempotencyORM.player_id == owner_player_id,
                            SectActionIdempotencyORM.idempotency_key == "decision-persist-001",
                        )
                    )
                )
                .scalars()
                .all()
            )

        assert len(rows) == 1
        assert rows[0].sect_id == sect_id
        assert rows[0].request_hash
        assert rows[0].response_payload["action"] == "train_disciple"
        assert rows[0].status == first_payload["status"] == "committed"
        assert rows[0].timing_era == first_payload["timing_era"]
        assert rows[0].expected_return_at == datetime.fromisoformat(
            first_payload["expected_return_at"]
        )
        assert rows[0].resolution_event_id == uuid.UUID(first_payload["event_id"])
        assert rows[0].completed_at is None

        async with session_factory() as session:
            persisted_sect = await session.get(SectORM, sect_id)

        assert persisted_sect is not None
        assert persisted_sect.momentum_current == first_payload["momentum_after"]

        async with session_factory() as session:
            repository = SQLAlchemySectActionIdempotencyRepository(session)
            due_at = rows[0].expected_return_at
            before_due = due_at - timedelta(microseconds=1)
            assert await repository.complete_due(now=before_due, limit=1) == 0
            assert await repository.complete_due(now=due_at, limit=1) == 1
            assert await repository.complete_due(now=due_at, limit=1) == 0
            event = await session.get(EventORM, uuid.UUID(first_payload["event_id"]))
            assert event is not None
            await session.commit()

        focused_payload = {
            "sect_id": str(sect_id),
            "action": "research",
            "research_focus": "archive_records",
        }
        focused_headers = {"Idempotency-Key": "research-focus-persist-001"}
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            focused_first, focused_replay = await _overlapped_sect_action_posts(
                client, session_factory, monkeypatch,
                (focused_payload, focused_payload), focused_headers,
            )

        assert focused_first.status_code == 201, focused_first.text
        assert focused_replay.status_code == 201, focused_replay.text
        assert focused_replay.json() == focused_first.json()
        assert focused_first.json()["research_focus"] == "archive_records"
        assert focused_first.json()["momentum_after"] == (
            first_payload["momentum_after"] - focused_first.json()["cost"]
        )

        async with session_factory() as session:
            focused_rows = (
                (
                    await session.execute(
                        select(SectActionIdempotencyORM).where(
                            SectActionIdempotencyORM.player_id == owner_player_id,
                            SectActionIdempotencyORM.idempotency_key
                            == "research-focus-persist-001",
                        )
                    )
                )
                .scalars()
                .all()
            )
            assert len(focused_rows) == 1
            focused_row = focused_rows[0]
            assert focused_row.response_payload["research_focus"] == "archive_records"
            assert await SQLAlchemySectActionIdempotencyRepository(session).complete_due(
                now=focused_row.expected_return_at,
                limit=1,
            ) == 1
            focused_event = await session.get(EventORM, focused_row.resolution_event_id)
            assert focused_event is not None
            assert focused_event.context["research_focus"] == "archive_records"
            await session.commit()

        async with session_factory() as session:
            persisted_sect = await session.get(SectORM, sect_id)
            assert persisted_sect is not None
            assert persisted_sect.momentum_current == focused_first.json()["momentum_after"]

        same_sect_headers = {"Idempotency-Key": "same-sect-focus-conflict-001"}
        same_sect_payloads = (
            {
                "sect_id": str(sect_id),
                "action": "research",
                "research_focus": "archive_records",
            },
            {
                "sect_id": str(sect_id),
                "action": "research",
                "research_focus": "natural_observation",
            },
        )
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            same_sect_responses = await _overlapped_sect_action_posts(
                client, session_factory, monkeypatch, same_sect_payloads, same_sect_headers,
            )

        assert sorted(response.status_code for response in same_sect_responses) == [201, 409]
        async with session_factory() as session:
            same_sect_rows = (
                (
                    await session.execute(
                        select(SectActionIdempotencyORM).where(
                            SectActionIdempotencyORM.player_id == owner_player_id,
                            SectActionIdempotencyORM.idempotency_key
                            == "same-sect-focus-conflict-001",
                        )
                    )
                )
                .scalars()
                .all()
            )
            assert len(same_sect_rows) == 1
            same_sect = await session.get(SectORM, sect_id)
            assert same_sect is not None
            same_sect_after = same_sect.momentum_current
            assert same_sect_after == (
                focused_first.json()["momentum_after"]
                - same_sect_rows[0].response_payload["cost"]
            )

        cross_sect_headers = {"Idempotency-Key": "cross-sect-replay-001"}
        cross_sect_payloads = (
            {
                "sect_id": str(sect_id),
                "action": "research",
                "research_focus": "archive_records",
            },
            {
                "sect_id": str(second_sect_id),
                "action": "research",
                "research_focus": "archive_records",
            },
        )
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            cross_sect_responses = await _overlapped_sect_action_posts(
                client, session_factory, monkeypatch, cross_sect_payloads, cross_sect_headers,
            )

        assert sorted(response.status_code for response in cross_sect_responses) == [201, 409]
        async with session_factory() as session:
            cross_sect_rows = (
                (
                    await session.execute(
                        select(SectActionIdempotencyORM).where(
                            SectActionIdempotencyORM.player_id == owner_player_id,
                            SectActionIdempotencyORM.idempotency_key
                            == "cross-sect-replay-001",
                        )
                    )
                )
                .scalars()
                .all()
            )
            assert len(cross_sect_rows) == 1
            first_sect = await session.get(SectORM, sect_id)
            second_sect = await session.get(SectORM, second_sect_id)
            assert first_sect is not None
            assert second_sect is not None
            cross_sect_cost = cross_sect_rows[0].response_payload["cost"]
            if cross_sect_rows[0].sect_id == sect_id:
                assert first_sect.momentum_current == same_sect_after - cross_sect_cost
                assert second_sect.momentum_current == 80
            else:
                assert cross_sect_rows[0].sect_id == second_sect_id
                assert first_sect.momentum_current == same_sect_after
                assert second_sect.momentum_current == 80 - cross_sect_cost
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_chapter_five_response_persists_and_replays_once_with_real_db_session(
    session_factory,
    clean_sect_action_tables,
) -> None:
    owner_player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    elder_id = uuid.uuid4()
    disciple_id = uuid.uuid4()
    now = datetime.now(UTC)
    now_naive = now.replace(tzinfo=None)

    async with session_factory() as session:
        session.add(
            PlayerORM(
                id=owner_player_id,
                username=f"chapter-five-{uuid.uuid4().hex[:8]}",
                email=f"chapter-five-{uuid.uuid4().hex[:8]}@example.com",
                created_at=now,
                last_active_at=now,
            )
        )
        session.add(
            SectORM(
                id=sect_id,
                player_id=owner_player_id,
                name=f"Founding Circle {uuid.uuid4().hex[:6]}",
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
        await session.flush()
        session.add(
            DailySimulationRunORM(
                id=uuid.uuid4(),
                sect_id=sect_id,
                simulation_date=now.date(),
                run_key=f"{sect_id}:{now.date()}:{uuid.uuid4()}",
                status="completed",
                deterministic_seed=1,
                committed_at=now,
                created_at=now,
                updated_at=now,
            )
        )
        session.add_all(
            [
                AgentORM(
                    id=elder_id,
                    sect_id=sect_id,
                    name="Elder Ren",
                    cultivation_stage=CultivationStage.QI_CONDENSATION,
                    qi_affinity=1.0,
                    loyalty=0.8,
                    traits=[{"role": "founding_elder"}],
                    goals=[],
                    created_at=now_naive - timedelta(seconds=1),
                ),
                AgentORM(
                    id=disciple_id,
                    sect_id=sect_id,
                    name="Mei",
                    cultivation_stage=CultivationStage.QI_CONDENSATION,
                    qi_affinity=1.0,
                    loyalty=0.7,
                    traits=[{"role": "disciple"}],
                    goals=[],
                    created_at=now_naive,
                ),
            ]
        )
        session.add_all(
            [
                EventORM(
                    sect_id=sect_id,
                    event_type=EventType.RITUAL,
                    severity=0.2,
                    context={
                        "system": "founding_era",
                        "chapter": chapter,
                        "resolution_mode": "immediate",
                    },
                    occurred_at=now_naive - timedelta(minutes=chapter),
                )
                for chapter in range(1, 5)
            ]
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
            "target_agent_id": str(disciple_id),
            "response_kind": "invite_them_to_speak",
        }
        headers = {"Idempotency-Key": "chapter-five-public-response-001"}

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            first = await client.post("/api/v1/sect-actions", json=payload, headers=headers)
            first_payload = first.json()
            second = await client.post("/api/v1/sect-actions", json=payload, headers=headers)

        assert first.status_code == 201, first.text
        assert second.status_code == 201, second.text
        assert second.json() == first_payload
        assert first_payload["response_kind"] == "invite_them_to_speak"
        assert first_payload["consequence"] == (
            "Mei answered before the circle, and the founding members listened "
            "before deciding how to open the gate."
        )
        assert "relationship_event_id" in first_payload

        async with session_factory() as session:
            idempotency_rows = (
                (
                    await session.execute(
                        select(SectActionIdempotencyORM).where(
                            SectActionIdempotencyORM.player_id == owner_player_id,
                            SectActionIdempotencyORM.idempotency_key
                            == "chapter-five-public-response-001",
                        )
                    )
                )
                .scalars()
                .all()
            )
            events = (
                (await session.execute(select(EventORM).where(EventORM.sect_id == sect_id)))
                .scalars()
                .all()
            )
            relationship_changes = (
                (
                    await session.execute(
                        select(RelationshipChangeORM).where(
                            RelationshipChangeORM.relationship_event_id
                            == uuid.UUID(first_payload["relationship_event_id"])
                        )
                    )
                )
                .scalars()
                .all()
            )
            persisted_sect = await session.get(SectORM, sect_id)

        chapter_five_responses = [
            event
            for event in events
            if event.context.get("system") == "founding_era"
            and event.context.get("chapter") == 5
            and event.context.get("resolution_mode") == "immediate"
        ]
        chapter_six_scenes = [
            event
            for event in events
            if event.context.get("system") == "founding_era"
            and event.context.get("chapter") == 6
            and event.context.get("resolution_mode") == "founding_scene"
        ]
        relationship_events = [
            event for event in events if event.context.get("system") == "relationship"
        ]

        assert len(idempotency_rows) == 1
        assert idempotency_rows[0].response_payload["consequence"] == first_payload["consequence"]
        assert idempotency_rows[0].status == first_payload["status"] == "resolved"
        assert idempotency_rows[0].completed_at == datetime.fromisoformat(
            first_payload["completed_at"]
        )
        assert idempotency_rows[0].resolution_event_id == uuid.UUID(first_payload["event_id"])
        assert len(chapter_five_responses) == 1
        assert chapter_five_responses[0].context["response_kind"] == "invite_them_to_speak"
        assert len(chapter_six_scenes) == 1
        assert len(relationship_events) == 1
        assert len(relationship_changes) == 2
        assert persisted_sect is not None
        assert persisted_sect.momentum_current == first_payload["momentum_after"]
        async with session_factory() as session:
            repository = SQLAlchemySectActionIdempotencyRepository(session)
            assert await repository.complete_due(now=now + timedelta(days=1), limit=10) == 0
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
                (
                    await session.execute(
                        select(PlayerMutationIdempotencyORM).where(
                            PlayerMutationIdempotencyORM.player_id == player_id,
                            PlayerMutationIdempotencyORM.operation == "arrival_letter.complete",
                            PlayerMutationIdempotencyORM.idempotency_key
                            == "arrival-concurrent-001",
                        )
                    )
                )
                .scalars()
                .all()
            )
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
            (
                await session.execute(
                    select(PlayerMutationIdempotencyORM).where(
                        PlayerMutationIdempotencyORM.player_id == player_id,
                        PlayerMutationIdempotencyORM.operation == "notification.acknowledge",
                        PlayerMutationIdempotencyORM.idempotency_key == "notification-race-001",
                    )
                )
            )
            .scalars()
            .all()
        )

    assert len(records) == 1
    assert records[0].response_payload == stored_response
