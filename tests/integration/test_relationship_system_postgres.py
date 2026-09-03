"""Postgres integration checks for relationship system migration and real writes/reads.

Set POSTGRES_INTEGRATION_URL to run these tests.
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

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


@pytest_asyncio.fixture(scope="function")
async def session_factory(integration_engine):
    return async_sessionmaker(bind=integration_engine, class_=AsyncSession, expire_on_commit=False)


@pytest.mark.asyncio
async def test_relationship_migration_objects_exist(session_factory) -> None:
    async with session_factory() as session:
        table_name = await session.scalar(text("SELECT to_regclass('public.relationship_changes')"))
        assert table_name == "relationship_changes"
        story_chain_table = await session.scalar(
            text("SELECT to_regclass('public.story_event_chains')")
        )
        assert story_chain_table == "story_event_chains"

        memory_columns = (
            await session.execute(
                text(
                    """
                    SELECT column_name
                    FROM information_schema.columns
                    WHERE table_schema = 'public'
                      AND table_name = 'memories'
                                            AND column_name IN (
                                                'summary',
                                                'source_event_id',
                                                'importance',
                                                'emotional_weight',
                                                'timestamp'
                                            )
                    ORDER BY column_name
                    """
                )
            )
        ).scalars().all()
        assert set(memory_columns) == {
            "summary",
            "source_event_id",
            "importance",
            "emotional_weight",
            "timestamp",
        }

        constraints = (
            await session.execute(
                text(
                    """
                    SELECT conname
                    FROM pg_constraint
                    WHERE conname IN (
                        'ck_relationships_score_bounds',
                        'ck_relationships_no_self',
                        'ck_relationship_changes_no_self'
                    )
                    ORDER BY conname
                    """
                )
            )
        ).scalars().all()
        assert "ck_relationships_no_self" in constraints
        assert "ck_relationships_score_bounds" in constraints
        assert "ck_relationship_changes_no_self" in constraints


@pytest.mark.asyncio
async def test_relationship_tables_support_real_writes_and_reads(session_factory) -> None:
    player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    source_agent_id = uuid.uuid4()
    target_agent_id = uuid.uuid4()
    event_id = uuid.uuid4()
    relationship_id = uuid.uuid4()
    change_id = uuid.uuid4()
    memory_id = uuid.uuid4()
    chain_step_id = uuid.uuid4()
    chain_id = uuid.uuid4()
    now = datetime.now(tz=UTC)

    async with session_factory() as session:
        await session.execute(
            text(
                """
                INSERT INTO players (id, username, email, created_at, last_active_at)
                VALUES (:id, :username, :email, :created_at, :last_active_at)
                ON CONFLICT (id) DO NOTHING
                """
            ),
            {
                "id": player_id,
                "username": f"integration_{player_id.hex[:10]}",
                "email": f"integration_{player_id.hex[:10]}@test.local",
                "created_at": now,
                "last_active_at": now,
            },
        )

        await session.execute(
            text(
                """
                INSERT INTO sects (
                    id, player_id, name, tier,
                    qi_current, qi_lifetime_total, qi_last_updated, created_at
                )
                VALUES (
                    :id, :player_id, :name, :tier,
                    :qi_current, :qi_lifetime_total, :qi_last_updated, :created_at
                )
                ON CONFLICT (id) DO NOTHING
                """
            ),
            {
                "id": sect_id,
                "player_id": player_id,
                "name": f"Integration Sect {sect_id.hex[:8]}",
                "tier": "mortal",
                "qi_current": 0.0,
                "qi_lifetime_total": 0.0,
                "qi_last_updated": now,
                "created_at": now,
            },
        )

        await session.execute(
            text(
                """
                INSERT INTO agents (
                    id, sect_id, name, cultivation_stage,
                    qi_affinity, loyalty, traits, goals, created_at
                )
                VALUES
                    (
                        :source_id,
                        :sect_id,
                        :source_name,
                        :stage,
                        1.0,
                        0.5,
                        '[]'::jsonb,
                        '[]'::jsonb,
                        :created_at
                    ),
                    (
                        :target_id,
                        :sect_id,
                        :target_name,
                        :stage,
                        1.0,
                        0.5,
                        '[]'::jsonb,
                        '[]'::jsonb,
                        :created_at
                    )
                ON CONFLICT (id) DO NOTHING
                """
            ),
            {
                "source_id": source_agent_id,
                "target_id": target_agent_id,
                "sect_id": sect_id,
                "source_name": f"Source {source_agent_id.hex[:6]}",
                "target_name": f"Target {target_agent_id.hex[:6]}",
                "stage": "qi_condensation",
                "created_at": now,
            },
        )

        await session.execute(
            text(
                """
                INSERT INTO events (id, sect_id, event_type, severity, context, occurred_at)
                VALUES (:id, :sect_id, :event_type, :severity, :context, :occurred_at)
                ON CONFLICT (id) DO NOTHING
                """
            ),
            {
                "id": event_id,
                "sect_id": sect_id,
                "event_type": "training",
                "severity": 0.5,
                "context": json.dumps({}),
                "occurred_at": now,
            },
        )

        await session.execute(
            text(
                """
                INSERT INTO relationships (
                    id, sect_id, source_agent_id, target_agent_id,
                    relationship_type, score, previous_type, last_event_id, updated_at
                )
                VALUES (
                    :id, :sect_id, :source_agent_id, :target_agent_id,
                    :relationship_type, :score, :previous_type, :last_event_id, :updated_at
                )
                ON CONFLICT (source_agent_id, target_agent_id) DO NOTHING
                """
            ),
            {
                "id": relationship_id,
                "sect_id": sect_id,
                "source_agent_id": source_agent_id,
                "target_agent_id": target_agent_id,
                "relationship_type": "friend",
                "score": 42,
                "previous_type": "neutral",
                "last_event_id": event_id,
                "updated_at": now,
            },
        )

        await session.execute(
            text(
                """
                INSERT INTO relationship_changes (
                    id, sect_id, source_agent_id, target_agent_id,
                    relationship_event_id, interaction_kind,
                    score_before, score_after, delta,
                    old_type, new_type, story_hook, occurred_at
                )
                VALUES (
                    :id, :sect_id, :source_agent_id, :target_agent_id,
                    :relationship_event_id, :interaction_kind,
                    :score_before, :score_after, :delta,
                    :old_type, :new_type, :story_hook, :occurred_at
                )
                """
            ),
            {
                "id": change_id,
                "sect_id": sect_id,
                "source_agent_id": source_agent_id,
                "target_agent_id": target_agent_id,
                "relationship_event_id": event_id,
                "interaction_kind": "shared_training",
                "score_before": 34,
                "score_after": 42,
                "delta": 8,
                "old_type": "friend",
                "new_type": "friend",
                "story_hook": "training forged trust under pressure",
                "occurred_at": now,
            },
        )

        await session.execute(
            text(
                """
                INSERT INTO memories (
                    id, agent_id, event_id, source_event_id,
                    memory_type, summary, importance,
                    emotional_weight, replay_count,
                    timestamp, created_at, expires_at, last_recalled_at
                )
                VALUES (
                    :id, :agent_id, :event_id, :source_event_id,
                    :memory_type, :summary, :importance,
                    :emotional_weight, :replay_count,
                    :timestamp, :created_at, :expires_at, :last_recalled_at
                )
                """
            ),
            {
                "id": memory_id,
                "agent_id": source_agent_id,
                "event_id": event_id,
                "source_event_id": event_id,
                "memory_type": "triumph",
                "summary": "Promotion memory from public praise",
                "importance": 0.84,
                "emotional_weight": 0.9,
                "replay_count": 0,
                "timestamp": now,
                "created_at": now,
                "expires_at": None,
                "last_recalled_at": None,
            },
        )

        await session.execute(
            text(
                """
                INSERT INTO story_event_chains (
                    id, chain_id, root_event_id, sect_id,
                    initiator_agent_id, target_agent_id,
                    step_kind, event_type, scheduled_for,
                    status, produced_event_id, payload,
                    retry_count, max_retries, created_at,
                    processed_at, last_error
                )
                VALUES (
                    :id, :chain_id, :root_event_id, :sect_id,
                    :initiator_agent_id, :target_agent_id,
                    :step_kind, :event_type, :scheduled_for,
                    :status, :produced_event_id, :payload,
                    :retry_count, :max_retries, :created_at,
                    :processed_at, :last_error
                )
                """
            ),
            {
                "id": chain_step_id,
                "chain_id": chain_id,
                "root_event_id": event_id,
                "sect_id": sect_id,
                "initiator_agent_id": target_agent_id,
                "target_agent_id": source_agent_id,
                "step_kind": "resentment",
                "event_type": "discovery",
                "scheduled_for": now,
                "status": "pending",
                "produced_event_id": None,
                "payload": json.dumps({"days_after": 1, "interaction_kind": "humiliation"}),
                "retry_count": 0,
                "max_retries": 5,
                "created_at": now,
                "processed_at": None,
                "last_error": None,
            },
        )

        score = await session.scalar(
            text(
                """
                SELECT score
                FROM relationships
                WHERE source_agent_id = :source_agent_id
                  AND target_agent_id = :target_agent_id
                """
            ),
            {"source_agent_id": source_agent_id, "target_agent_id": target_agent_id},
        )
        assert score == 42

        hook = await session.scalar(
            text(
                """
                SELECT story_hook
                FROM relationship_changes
                WHERE id = :id
                """
            ),
            {"id": change_id},
        )
        assert hook == "training forged trust under pressure"

        memory_summary = await session.scalar(
            text(
                """
                SELECT summary
                FROM memories
                WHERE id = :id
                """
            ),
            {"id": memory_id},
        )
        assert memory_summary == "Promotion memory from public praise"

        chain_kind = await session.scalar(
            text(
                """
                SELECT step_kind
                FROM story_event_chains
                WHERE id = :id
                """
            ),
            {"id": chain_step_id},
        )
        assert chain_kind == "resentment"

        await session.rollback()


@pytest.mark.asyncio
async def test_story_chain_persistence_survives_replay(session_factory) -> None:
    root_event_id = uuid.uuid4()
    chain_id = uuid.uuid4()
    chain_step_id = uuid.uuid4()
    player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    initiator_agent_id = uuid.uuid4()
    target_agent_id = uuid.uuid4()
    now = datetime.now(tz=UTC)

    async with session_factory() as session:
        await session.execute(
            text(
                """
                INSERT INTO players (id, username, email, created_at, last_active_at)
                VALUES (:id, :username, :email, :created_at, :last_active_at)
                ON CONFLICT (id) DO NOTHING
                """
            ),
            {
                "id": player_id,
                "username": f"story_chain_{player_id.hex[:8]}",
                "email": f"story_chain_{player_id.hex[:8]}@test.local",
                "created_at": now,
                "last_active_at": now,
            },
        )

        await session.execute(
            text(
                """
                INSERT INTO sects (
                    id, player_id, name, tier,
                    qi_current, qi_lifetime_total, qi_last_updated, created_at
                )
                VALUES (
                    :id, :player_id, :name, :tier,
                    :qi_current, :qi_lifetime_total, :qi_last_updated, :created_at
                )
                ON CONFLICT (id) DO NOTHING
                """
            ),
            {
                "id": sect_id,
                "player_id": player_id,
                "name": f"Story Chain Sect {sect_id.hex[:8]}",
                "tier": "mortal",
                "qi_current": 0.0,
                "qi_lifetime_total": 0.0,
                "qi_last_updated": now,
                "created_at": now,
            },
        )

        await session.execute(
            text(
                """
                INSERT INTO agents (
                    id, sect_id, name, cultivation_stage,
                    qi_affinity, loyalty, traits, goals, created_at
                )
                VALUES
                    (
                        :initiator_agent_id,
                        :sect_id,
                        :initiator_name,
                        :stage,
                        1.0,
                        0.5,
                        '[]'::jsonb,
                        '[]'::jsonb,
                        :created_at
                    ),
                    (
                        :target_agent_id,
                        :sect_id,
                        :target_name,
                        :stage,
                        1.0,
                        0.5,
                        '[]'::jsonb,
                        '[]'::jsonb,
                        :created_at
                    )
                ON CONFLICT (id) DO NOTHING
                """
            ),
            {
                "initiator_agent_id": initiator_agent_id,
                "target_agent_id": target_agent_id,
                "sect_id": sect_id,
                "initiator_name": f"Initiator {initiator_agent_id.hex[:6]}",
                "target_name": f"Target {target_agent_id.hex[:6]}",
                "stage": "qi_condensation",
                "created_at": now,
            },
        )

        await session.execute(
            text(
                """
                INSERT INTO events (id, sect_id, event_type, severity, context, occurred_at)
                VALUES (:id, :sect_id, :event_type, :severity, :context, :occurred_at)
                ON CONFLICT (id) DO NOTHING
                """
            ),
            {
                "id": root_event_id,
                "sect_id": sect_id,
                "event_type": "training",
                "severity": 0.8,
                "context": json.dumps({"root": "humiliation"}),
                "occurred_at": now,
            },
        )

        await session.execute(
            text(
                """
                INSERT INTO story_event_chains (
                    id, chain_id, root_event_id, sect_id,
                    initiator_agent_id, target_agent_id,
                    step_kind, event_type, scheduled_for,
                    status, produced_event_id, payload,
                    retry_count, max_retries, created_at,
                    processed_at, last_error
                )
                VALUES (
                    :id, :chain_id, :root_event_id, :sect_id,
                    :initiator_agent_id, :target_agent_id,
                    :step_kind, :event_type, :scheduled_for,
                    :status, :produced_event_id, :payload,
                    :retry_count, :max_retries, :created_at,
                    :processed_at, :last_error
                )
                """
            ),
            {
                "id": chain_step_id,
                "chain_id": chain_id,
                "root_event_id": root_event_id,
                "sect_id": sect_id,
                "initiator_agent_id": initiator_agent_id,
                "target_agent_id": target_agent_id,
                "step_kind": "challenge",
                "event_type": "conflict",
                "scheduled_for": now + timedelta(days=5),
                "status": "pending",
                "produced_event_id": None,
                "payload": json.dumps({"days_after": 5, "interaction_kind": "humiliation"}),
                "retry_count": 0,
                "max_retries": 5,
                "created_at": now,
                "processed_at": None,
                "last_error": None,
            },
        )
        await session.commit()

        persisted = await session.scalar(
            text(
                """
                SELECT status
                FROM story_event_chains
                WHERE root_event_id = :root_event_id
                  AND step_kind = :step_kind
                """
            ),
            {"root_event_id": root_event_id, "step_kind": "challenge"},
        )
        assert persisted == "pending"

        produced_event_id = uuid.uuid4()
        await session.execute(
            text(
                """
                INSERT INTO events (id, sect_id, event_type, severity, context, occurred_at)
                VALUES (:id, :sect_id, :event_type, :severity, :context, :occurred_at)
                ON CONFLICT (id) DO NOTHING
                """
            ),
            {
                "id": produced_event_id,
                "sect_id": sect_id,
                "event_type": "conflict",
                "severity": 0.6,
                "context": json.dumps({"source": "story_chain"}),
                "occurred_at": now + timedelta(days=5),
            },
        )
        await session.execute(
            text(
                """
                UPDATE story_event_chains
                SET status = :status,
                    produced_event_id = :produced_event_id,
                    processed_at = :processed_at
                WHERE root_event_id = :root_event_id
                  AND step_kind = :step_kind
                """
            ),
            {
                "status": "published",
                "produced_event_id": produced_event_id,
                "processed_at": now,
                "root_event_id": root_event_id,
                "step_kind": "challenge",
            },
        )
        await session.commit()

        replayed = await session.scalar(
            text(
                """
                SELECT produced_event_id
                FROM story_event_chains
                WHERE root_event_id = :root_event_id
                  AND step_kind = :step_kind
                """
            ),
            {"root_event_id": root_event_id, "step_kind": "challenge"},
        )
        assert replayed == produced_event_id
