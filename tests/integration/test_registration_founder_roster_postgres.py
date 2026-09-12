"""Postgres-backed registration coverage for the founding roster."""

from __future__ import annotations

import os

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import wuxia.infrastructure.database.session as session_module
import wuxia.main as main_module
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.sects import SectORM


POSTGRES_INTEGRATION_URL = os.getenv("POSTGRES_INTEGRATION_URL")

pytestmark = pytest.mark.skipif(
    not POSTGRES_INTEGRATION_URL,
    reason="POSTGRES_INTEGRATION_URL is not configured for integration tests.",
)


@pytest_asyncio.fixture
async def registration_session_factory():
    assert POSTGRES_INTEGRATION_URL is not None
    engine = create_async_engine(POSTGRES_INTEGRATION_URL, echo=False)
    factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    try:
        async with factory() as session:
            await session.execute(
                text(
                    """
                    TRUNCATE TABLE
                        agents,
                        sects,
                        player_accounts,
                        users,
                        players
                    RESTART IDENTITY CASCADE
                    """
                )
            )
            await session.commit()
        yield factory
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_registration_persists_exact_founding_roster(registration_session_factory, monkeypatch) -> None:
    monkeypatch.setattr(session_module, "AsyncSessionLocal", registration_session_factory)
    monkeypatch.setattr(main_module, "AsyncSessionLocal", registration_session_factory)

    async with AsyncClient(
        transport=ASGITransport(app=main_module.app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "founder-roster@example.com",
                "username": "founder-roster",
                "password": "TestPassword!123",
                "sect_name": "Unknown Founders",
            },
            headers={"x-forwarded-for": "198.51.100.55", "user-agent": "pytest-roster"},
        )

    assert response.status_code == 201

    async with registration_session_factory() as session:
        sect = await session.scalar(select(SectORM).where(SectORM.name == "Unknown Founders"))
        assert sect is not None
        agents = (
            await session.scalars(
                select(AgentORM)
                .where(AgentORM.sect_id == sect.id)
                .order_by(AgentORM.name.asc())
            )
        ).all()

    assert len(agents) == 5
    assert {agent.name for agent in agents} == {
        "Sect Master",
        "Founding Elder",
        "Martial Seed Disciple",
        "Elemental Seed Disciple",
        "Discipline Seed Disciple",
    }
    assert sum(agent.name == "Sect Master" for agent in agents) == 1
    assert sum(agent.name == "Founding Elder" for agent in agents) == 1
    assert sum(agent.name.endswith("Seed Disciple") for agent in agents) == 3
    assert all(agent.sect_id == sect.id for agent in agents)
