"""Postgres journey: a founding choice leaves a linked event, memories and readable records.

Set POSTGRES_INTEGRATION_URL to run this test.
"""

from __future__ import annotations

import os
import uuid
from datetime import UTC, date, datetime, timedelta

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import wuxia.infrastructure.database.session as session_module
import wuxia.main as main_module
from wuxia.application.simulation_service import DailySimulationWorker
from wuxia.core.exceptions import DomainError
from wuxia.domain.events.models import EventType
from wuxia.infrastructure.database.orm.events import EventORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.repositories import (
    SQLAlchemyEventRepository,
    SQLAlchemyPlayerRepository,
)

POSTGRES_INTEGRATION_URL = os.getenv("POSTGRES_INTEGRATION_URL")

pytestmark = pytest.mark.skipif(
    not POSTGRES_INTEGRATION_URL,
    reason="POSTGRES_INTEGRATION_URL is not configured for integration tests.",
)


@pytest_asyncio.fixture
async def session_factory(monkeypatch):
    assert POSTGRES_INTEGRATION_URL is not None
    engine = create_async_engine(POSTGRES_INTEGRATION_URL, echo=False)
    factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        await session.execute(
            text(
                "TRUNCATE TABLE agents, sects, player_accounts, users, players "
                "RESTART IDENTITY CASCADE"
            )
        )
        await session.commit()
    monkeypatch.setattr(session_module, "AsyncSessionLocal", factory)
    monkeypatch.setattr(main_module, "AsyncSessionLocal", factory)
    try:
        yield factory
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_player_founding_count_is_durable_owner_scoped_and_refreshed(session_factory) -> None:
    players: list[tuple[uuid.UUID, uuid.UUID]] = []
    async with AsyncClient(
        transport=ASGITransport(app=main_module.app), base_url="http://test"
    ) as client:
        for username in ("durable-owner", "durable-other"):
            registered = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": f"{username}@example.com",
                    "username": username,
                    "password": "TestPassword!123",
                    "sect_name": username,
                },
            )
            assert registered.status_code == 201, registered.text
            player = (
                await client.get(
                    "/api/v1/player",
                    headers={"Authorization": f"Bearer {registered.json()['access_token']}"},
                )
            ).json()
            players.append((uuid.UUID(player["id"]), uuid.UUID(player["sects"][0]["id"])))

    owner_id, owner_sect = players[0]
    other_id, other_sect = players[1]
    now = datetime.now(UTC)
    old = now - timedelta(days=60)
    async with session_factory() as session:
        repository = SQLAlchemyPlayerRepository(session)
        event_repository = SQLAlchemyEventRepository(session)
        owner = await repository.get(player_id=owner_id, username=None)
        assert owner is not None
        assert owner.sects[0].founding_responses_completed == 0
        assert await event_repository.completed_founding_response_count(
            player_id=owner_id, sect_id=owner_sect
        ) == 0
        for sect_id, count in ((owner_sect, 6), (other_sect, 7)):
            session.add_all(
                EventORM(
                    sect_id=sect_id,
                    event_type=EventType.RITUAL,
                    severity=0.2,
                    context={"system": "founding_era", "resolution_mode": "immediate"},
                    occurred_at=old,
                )
                for _ in range(count)
            )
        session.add_all(
            EventORM(
                sect_id=owner_sect,
                event_type=EventType.RITUAL,
                severity=0.2,
                context={"system": "founding_era", "resolution_mode": "founding_scene"},
                occurred_at=now,
            )
            for _ in range(51)
        )
        await session.flush()
        refreshed = await repository.get(player_id=owner_id, username=None)
        assert refreshed is owner
        assert refreshed.sects[0].founding_responses_completed == 6
        assert await event_repository.completed_founding_response_count(
            player_id=owner_id, sect_id=owner_sect
        ) == 6
        assert await event_repository.completed_founding_response_count(
            player_id=owner_id, sect_id=other_sect
        ) == 0
        other = await repository.get(player_id=other_id, username=None)
        assert other is not None
        assert other.sects[0].founding_responses_completed == 7
        assert await event_repository.completed_founding_response_count(
            player_id=other_id, sect_id=other_sect
        ) == 7
        session.add(
            EventORM(
                sect_id=owner_sect,
                event_type=EventType.RITUAL,
                severity=0.2,
                context={"system": "founding_era", "resolution_mode": "immediate"},
                occurred_at=old,
            )
        )
        await session.flush()
        refreshed = await repository.get(player_id=owner_id, username=None)
        assert refreshed is not None
        assert refreshed.sects[0].founding_responses_completed == 7
        assert await event_repository.completed_founding_response_count(
            player_id=owner_id, sect_id=owner_sect
        ) == 7


@pytest.mark.asyncio
async def test_founding_date_requires_unambiguous_root_or_committed_run(session_factory) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=main_module.app), base_url="http://test"
    ) as client:
        registered = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "date-source@example.com",
                "username": "date-source",
                "password": "TestPassword!123",
                "sect_name": "Date Source Sect",
            },
        )
        assert registered.status_code == 201, registered.text
        auth = {"Authorization": f"Bearer {registered.json()['access_token']}"}
        player = (await client.get("/api/v1/player", headers=auth)).json()
        sect_id = uuid.UUID(player["sects"][0]["id"])

    async with session_factory() as session:
        repository = SQLAlchemyEventRepository(session)
        root = await session.scalar(select(EventORM).where(EventORM.sect_id == sect_id))
        assert root is not None
        root_date = root.simulation_date
        assert root_date is not None
        assert await repository.founding_simulation_date(sect_id=sect_id) == root_date
        root.simulation_date = None
        await session.flush()
        assert await repository.founding_simulation_date(sect_id=sect_id) is None

        session.add(
            EventORM(
                sect_id=sect_id,
                event_type=EventType.RITUAL,
                severity=0.2,
                context={"system": "founding_era", "resolution_mode": "founding_scene"},
                occurred_at=datetime.now(UTC),
                simulation_date=root_date,
            )
        )
        await session.flush()
        with pytest.raises(DomainError, match="ambiguous opening-event provenance"):
            await repository.founding_simulation_date(sect_id=sect_id)

        now = datetime.now(UTC)
        run_date = date(2026, 1, 2)
        session.add(
            DailySimulationRunORM(
                sect_id=sect_id,
                simulation_date=run_date,
                run_key=f"date-source:{sect_id}",
                status="committed",
                deterministic_seed=0,
                committed_at=now,
                created_at=now,
                updated_at=now,
            )
        )
        await session.flush()
        assert await repository.founding_simulation_date(sect_id=sect_id) == run_date


@pytest.mark.asyncio
async def test_a_founding_choice_can_be_found_again_through_every_read(session_factory) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=main_module.app), base_url="http://test"
    ) as client:
        registered = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "journey@example.com",
                "username": "journey",
                "password": "TestPassword!123",
                "sect_name": "Journey Sect",
            },
            headers={"x-forwarded-for": "198.51.100.77", "user-agent": "pytest-journey"},
        )
        assert registered.status_code == 201
        auth = {"Authorization": f"Bearer {registered.json()['access_token']}"}

        player = (await client.get("/api/v1/player", headers=auth)).json()
        sect_id = player["sects"][0]["id"]
        agents = (await client.get(f"/api/v1/agents?sect_id={sect_id}", headers=auth)).json()
        roles = {a["id"]: (a["traits"] or [{}])[0].get("role") for a in agents}
        disciple = next(i for i, role in roles.items() if role == "disciple")
        elder = next(i for i, role in roles.items() if role == "founding_elder")
        initial_events = (
            await client.get(f"/api/v1/events?sect_id={sect_id}", headers=auth)
        ).json()
        root = next(
            event
            for event in initial_events
            if event["context"].get("resolution_mode") == "founding_scene"
        )
        assert root["simulation_date"] is not None

        chosen = await client.post(
            "/api/v1/sect-actions",
            json={
                "sect_id": sect_id,
                "action": "train_disciple",
                "target_agent_id": disciple,
                "response_kind": "invite_them_to_speak",
            },
            headers={**auth, "Idempotency-Key": "journey-choice-0001"},
        )
        assert chosen.status_code in (200, 201), chosen.text
        result = chosen.json()
        assert result["what_changed"] and result["relationship_event_id"]

        events = (await client.get(f"/api/v1/events?sect_id={sect_id}", headers=auth)).json()
        founding = next(e for e in events if e["id"] == result["event_id"])
        relationship = next(e for e in events if e["id"] == result["relationship_event_id"])
        assert founding["simulation_date"] == root["simulation_date"]
        assert relationship["simulation_date"] == root["simulation_date"]
        assert founding["context"]["relationship_event_id"] == result["relationship_event_id"]
        assert founding["context"]["relationship_consequence"] == result["relationship_consequence"]

        person = (await client.get(f"/api/v1/agents/{disciple}/memories", headers=auth)).json()
        assert [m["summary"] for m in person] == [result["what_changed"]]
        assert person[0]["event_id"] == result["event_id"]
        assert person[0]["memory_type"] == "promotion"
        elder_memories = (await client.get(f"/api/v1/agents/{elder}/memories", headers=auth)).json()
        assert [m["event_id"] for m in elder_memories] == [result["event_id"]]

        replay = await client.post(
            "/api/v1/sect-actions",
            json={
                "sect_id": sect_id,
                "action": "train_disciple",
                "target_agent_id": disciple,
                "response_kind": "invite_them_to_speak",
            },
            headers={**auth, "Idempotency-Key": "journey-choice-0001"},
        )
        assert replay.status_code in (200, 201)
        again = (await client.get(f"/api/v1/agents/{disciple}/memories", headers=auth)).json()
        assert len(again) == 1

        simulation_date = datetime.now(UTC).date()
        enqueued = await client.post(
            "/api/v1/simulation/daily/enqueue",
            json={"sect_id": sect_id, "simulation_date": simulation_date.isoformat()},
            headers=auth,
        )
        assert enqueued.status_code == 202, enqueued.text
        async with session_factory() as worker_session:
            worker = DailySimulationWorker(worker_session)
            run = await worker.claim_next(lease_owner="journey-test")
            assert run is not None and str(run.id) == enqueued.json()["run_id"]
            chronicle = await worker.commit_and_finalize(run=run)
            assert chronicle.simulation_date == simulation_date

        stories = (await client.get(f"/api/v1/chronicle?sect_id={sect_id}", headers=auth)).json()
        relationship_story = next(
            story for story in stories if story["event_id"] == result["relationship_event_id"]
        )
        names = {a["id"]: a["name"] for a in agents}
        narrative = relationship_story["narrative"]
        assert names[disciple] in narrative and names[elder] in narrative
        assert "Relationship beat" not in narrative and "_" not in narrative
        after = (await client.get(f"/api/v1/agents/{disciple}/memories", headers=auth)).json()
        assert {
            result["event_id"],
            result["relationship_event_id"],
        } <= {memory["event_id"] for memory in after}
        relationship_memory = next(
            memory for memory in after if memory["event_id"] == result["relationship_event_id"]
        )
        assert relationship_memory["summary"].startswith(f"With {names[elder]}:")

        annals = await client.get(f"/api/v1/daily-chronicles?sect_id={sect_id}", headers=auth)
        assert annals.status_code == 200
        (day,) = annals.json()
        assert day["id"] == str(chronicle.id)
        assert day["used_fallback"] is True
        assert names[disciple] in day["narrative"]
        assert any(journal["agent_id"] == disciple for journal in day["journals"])

        other = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "other@example.com",
                "username": "other-keeper",
                "password": "TestPassword!123",
                "sect_name": "Other Sect",
            },
            headers={"x-forwarded-for": "198.51.100.78", "user-agent": "pytest-journey"},
        )
        stranger = {"Authorization": f"Bearer {other.json()['access_token']}"}
        assert (
            await client.get(f"/api/v1/agents/{disciple}/memories", headers=stranger)
        ).status_code == 403
        assert (
            await client.get(f"/api/v1/daily-chronicles?sect_id={sect_id}", headers=stranger)
        ).status_code == 403
