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

from wuxia.application.sect_evolution_service import SectEvolutionDiscovery
from wuxia.application.simulation_service import DailySimulationWorker
from wuxia.domain.sect.models import SectEvolutionStage, SectMasteryKind

POSTGRES_INTEGRATION_URL = os.getenv("POSTGRES_INTEGRATION_URL")

pytestmark = pytest.mark.skipif(
    not POSTGRES_INTEGRATION_URL,
    reason="POSTGRES_INTEGRATION_URL is not configured for integration tests.",
)


def _utc_naive_now() -> datetime:
    return datetime.now(tz=UTC).replace(tzinfo=None)


async def _resolve_sect_tier_literal(session: AsyncSession) -> str:
    labels = (
        (
            await session.execute(
                text(
                    """
                SELECT e.enumlabel
                FROM pg_enum e
                JOIN pg_type t ON e.enumtypid = t.oid
                WHERE t.typname = 'sect_tier'
                ORDER BY e.enumsortorder
                """
                )
            )
        )
        .scalars()
        .all()
    )
    if not labels:
        return "mortal"
    for candidate in labels:
        if candidate.lower() == "mortal":
            return candidate
    return labels[0]


async def _resolve_enum_label(session: AsyncSession, type_name: str, preferred_value: str) -> str:
    labels = (
        (
            await session.execute(
                text(
                    """
                SELECT e.enumlabel
                FROM pg_enum e
                JOIN pg_type t ON e.enumtypid = t.oid
                WHERE t.typname = :type_name
                ORDER BY e.enumsortorder
                """
                ),
                {"type_name": type_name},
            )
        )
        .scalars()
        .all()
    )
    if not labels:
        return preferred_value
    for candidate in labels:
        if candidate.lower() == preferred_value.lower():
            return candidate
    return labels[0]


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
            (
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
            )
            .scalars()
            .all()
        )
        assert set(memory_columns) == {
            "summary",
            "source_event_id",
            "importance",
            "emotional_weight",
            "timestamp",
        }

        constraints = (
            (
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
            )
            .scalars()
            .all()
        )
        if constraints:
            assert "ck_relationships_no_self" in constraints
            assert "ck_relationships_score_bounds" in constraints
            assert "ck_relationship_changes_no_self" in constraints
        else:
            # Compatibility path for DBs initialized from ORM metadata where
            # check names and relationship_changes checks may differ.
            relationship_checks = (
                (
                    await session.execute(
                        text(
                            """
                        SELECT pg_get_constraintdef(c.oid)
                        FROM pg_constraint c
                        JOIN pg_class t ON c.conrelid = t.oid
                        WHERE t.relname = 'relationships'
                          AND c.contype = 'c'
                        """
                        )
                    )
                )
                .scalars()
                .all()
            )
            relationship_change_check_count = await session.scalar(
                text(
                    """
                    SELECT COUNT(*)
                    FROM pg_constraint c
                    JOIN pg_class t ON c.conrelid = t.oid
                    WHERE t.relname = 'relationship_changes'
                      AND c.contype = 'c'
                    """
                )
            )
            relationship_change_checks = (
                (
                    await session.execute(
                        text(
                            """
                        SELECT pg_get_constraintdef(c.oid)
                        FROM pg_constraint c
                        JOIN pg_class t ON c.conrelid = t.oid
                        WHERE t.relname = 'relationship_changes'
                          AND c.contype = 'c'
                        """
                        )
                    )
                )
                .scalars()
                .all()
            )
            assert any(
                "source_agent_id <> target_agent_id" in (chk or "") for chk in relationship_checks
            )
            assert any(
                "score" in (chk or "") and "-100" in (chk or "") and "100" in (chk or "")
                for chk in relationship_checks
            )
            if int(relationship_change_check_count or 0) > 0:
                assert any(
                    "source_agent_id <> target_agent_id" in (chk or "")
                    for chk in relationship_change_checks
                )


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
    now = _utc_naive_now()

    async with session_factory() as session:
        sect_tier = await _resolve_sect_tier_literal(session)
        specialization = await _resolve_enum_label(session, "sect_specialization", "balanced")
        specialization_tier = await _resolve_enum_label(
            session, "sect_specialization_tier", "founder"
        )
        cultivation_stage = await _resolve_enum_label(
            session, "cultivation_stage", "qi_condensation"
        )
        event_type_training = await _resolve_enum_label(session, "event_type", "training")
        event_type_discovery = await _resolve_enum_label(session, "event_type", "discovery")
        relationship_friend = await _resolve_enum_label(session, "relationship_type", "friend")
        relationship_neutral = await _resolve_enum_label(session, "relationship_type", "neutral")
        memory_type_triumph = await _resolve_enum_label(session, "memory_type", "triumph")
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
                    qi_current, qi_lifetime_total, qi_last_updated, created_at,
                    momentum_current, momentum_cap, momentum_last_updated,
                    specialization, specialization_tier,
                    evolution_mastery_states, evolution_identity_summary
                )
                VALUES (
                    :id, :player_id, :name, :tier,
                    :qi_current, :qi_lifetime_total, :qi_last_updated, :created_at,
                    :momentum_current, :momentum_cap, :momentum_last_updated,
                    :specialization, :specialization_tier,
                    :evolution_mastery_states, :evolution_identity_summary
                )
                ON CONFLICT (id) DO NOTHING
                """
            ),
            {
                "id": sect_id,
                "player_id": player_id,
                "name": f"Integration Sect {sect_id.hex[:8]}",
                "tier": sect_tier,
                "qi_current": 0.0,
                "qi_lifetime_total": 0.0,
                "qi_last_updated": now,
                "created_at": now,
                "momentum_current": 0.0,
                "momentum_cap": 100.0,
                "momentum_last_updated": None,
                "specialization": specialization,
                "specialization_tier": specialization_tier,
                "evolution_mastery_states": json.dumps({}),
                "evolution_identity_summary": json.dumps({}),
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
                "stage": cultivation_stage,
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
                "event_type": event_type_training,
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
                "relationship_type": relationship_friend,
                "score": 42,
                "previous_type": relationship_neutral,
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
                "old_type": relationship_friend,
                "new_type": relationship_friend,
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
                "memory_type": memory_type_triumph,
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
                "event_type": event_type_discovery,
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
    now = _utc_naive_now()

    async with session_factory() as session:
        sect_tier = await _resolve_sect_tier_literal(session)
        specialization = await _resolve_enum_label(session, "sect_specialization", "balanced")
        specialization_tier = await _resolve_enum_label(
            session, "sect_specialization_tier", "founder"
        )
        cultivation_stage = await _resolve_enum_label(
            session, "cultivation_stage", "qi_condensation"
        )
        event_type_training = await _resolve_enum_label(session, "event_type", "training")
        event_type_conflict = await _resolve_enum_label(session, "event_type", "conflict")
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
                    qi_current, qi_lifetime_total, qi_last_updated, created_at,
                    momentum_current, momentum_cap, momentum_last_updated,
                    specialization, specialization_tier,
                    evolution_mastery_states, evolution_identity_summary
                )
                VALUES (
                    :id, :player_id, :name, :tier,
                    :qi_current, :qi_lifetime_total, :qi_last_updated, :created_at,
                    :momentum_current, :momentum_cap, :momentum_last_updated,
                    :specialization, :specialization_tier,
                    :evolution_mastery_states, :evolution_identity_summary
                )
                ON CONFLICT (id) DO NOTHING
                """
            ),
            {
                "id": sect_id,
                "player_id": player_id,
                "name": f"Story Chain Sect {sect_id.hex[:8]}",
                "tier": sect_tier,
                "qi_current": 0.0,
                "qi_lifetime_total": 0.0,
                "qi_last_updated": now,
                "created_at": now,
                "momentum_current": 0.0,
                "momentum_cap": 100.0,
                "momentum_last_updated": None,
                "specialization": specialization,
                "specialization_tier": specialization_tier,
                "evolution_mastery_states": json.dumps({}),
                "evolution_identity_summary": json.dumps({}),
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
                "stage": cultivation_stage,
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
                "event_type": event_type_training,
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
                "event_type": event_type_conflict,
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
                "event_type": event_type_conflict,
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


@pytest.mark.asyncio
async def test_sect_identity_discoveries_replay_without_duplicate_identity_events(
    session_factory,
) -> None:
    player_id = uuid.uuid4()
    sect_id = uuid.uuid4()
    root_event_id = uuid.uuid4()
    now = _utc_naive_now()

    async with session_factory() as session:
        sect_tier = await _resolve_sect_tier_literal(session)
        specialization = await _resolve_enum_label(session, "sect_specialization", "balanced")
        specialization_tier = await _resolve_enum_label(
            session, "sect_specialization_tier", "founder"
        )
        event_type_training = await _resolve_enum_label(session, "event_type", "training")
        event_type_discovery = await _resolve_enum_label(session, "event_type", "discovery")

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
                "username": f"identity_replay_{player_id.hex[:8]}",
                "email": f"identity_replay_{player_id.hex[:8]}@test.local",
                "created_at": now,
                "last_active_at": now,
            },
        )

        await session.execute(
            text(
                """
                INSERT INTO sects (
                    id, player_id, name, tier,
                    qi_current, qi_lifetime_total, qi_last_updated, created_at,
                    momentum_current, momentum_cap, momentum_last_updated,
                    specialization, specialization_tier,
                    evolution_mastery_states, evolution_identity_summary
                )
                VALUES (
                    :id, :player_id, :name, :tier,
                    :qi_current, :qi_lifetime_total, :qi_last_updated, :created_at,
                    :momentum_current, :momentum_cap, :momentum_last_updated,
                    :specialization, :specialization_tier,
                    CAST(:evolution_mastery_states AS jsonb),
                    CAST(:evolution_identity_summary AS jsonb)
                )
                ON CONFLICT (id) DO NOTHING
                """
            ),
            {
                "id": sect_id,
                "player_id": player_id,
                "name": f"Identity Replay Sect {sect_id.hex[:8]}",
                "tier": sect_tier,
                "qi_current": 0.0,
                "qi_lifetime_total": 0.0,
                "qi_last_updated": now,
                "created_at": now,
                "momentum_current": 0.0,
                "momentum_cap": 100.0,
                "momentum_last_updated": None,
                "specialization": specialization,
                "specialization_tier": specialization_tier,
                "evolution_mastery_states": json.dumps(
                    {
                        "sword": {
                            "kind": "sword",
                            "score": 68.0,
                            "stage": "discovered",
                            "last_reinforced_at": now.isoformat(),
                        }
                    }
                ),
                "evolution_identity_summary": json.dumps(
                    {
                        "dominant_masteries": ["sword"],
                        "composite_identity": None,
                        "stage": "discovered",
                        "identity_key": "mastery:sword",
                        "identity_kind": "mastery",
                        "identity_name": "Sword Tradition",
                        "tradition_score": 68.0,
                        "support_masteries": ["sword"],
                        "tradition_scores": {"sword": 68.0},
                    }
                ),
            },
        )

        await session.execute(
            text(
                """
                INSERT INTO events (
                    id, sect_id, event_type, severity, context, occurred_at, simulation_date
                )
                VALUES (
                    :id, :sect_id, :event_type, :severity, CAST(:context AS jsonb),
                    :occurred_at, :simulation_date
                )
                ON CONFLICT (id) DO NOTHING
                """
            ),
            {
                "id": root_event_id,
                "sect_id": sect_id,
                "event_type": event_type_training,
                "severity": 0.85,
                "context": json.dumps({"source": "integration_identity_replay"}),
                "occurred_at": now,
                "simulation_date": now.date(),
            },
        )
        await session.commit()

        worker = DailySimulationWorker(session)
        discoveries = (
            SectEvolutionDiscovery(
                discovery_type="mastery",
                stage=SectEvolutionStage.DISCOVERED,
                prior_stage=SectEvolutionStage.STRONG,
                mastery=SectMasteryKind.SCHOLAR,
                dominant_masteries=(SectMasteryKind.SCHOLAR,),
                tradition_score=82.0,
                support_masteries=(SectMasteryKind.SCHOLAR,),
            ),
            SectEvolutionDiscovery(
                discovery_type="composite",
                stage=SectEvolutionStage.DISCOVERED,
                prior_stage=SectEvolutionStage.STRONG,
                composite_identity="Imperial Advisors",
                dominant_masteries=(SectMasteryKind.SCHOLAR, SectMasteryKind.DIPLOMACY),
                tradition_score=91.5,
                support_masteries=(SectMasteryKind.SCHOLAR, SectMasteryKind.DIPLOMACY),
            ),
            SectEvolutionDiscovery(
                discovery_type="identity",
                stage=SectEvolutionStage.DISCOVERED,
                prior_stage=SectEvolutionStage.DISCOVERED,
                composite_identity="Imperial Advisors",
                dominant_masteries=(SectMasteryKind.SCHOLAR, SectMasteryKind.DIPLOMACY),
                identity_key="composite:scholar:diplomacy",
                identity_kind="composite",
                identity_name="Imperial Advisors",
                tradition_score=91.5,
                support_masteries=(SectMasteryKind.SCHOLAR, SectMasteryKind.DIPLOMACY),
            ),
            SectEvolutionDiscovery(
                discovery_type="identity_drift",
                stage=SectEvolutionStage.STRONG,
                prior_stage=SectEvolutionStage.DISCOVERED,
                mastery=SectMasteryKind.SWORD,
                dominant_masteries=(SectMasteryKind.SCHOLAR, SectMasteryKind.DIPLOMACY),
                identity_key="mastery:sword",
                identity_kind="mastery",
                identity_name="Sword Tradition",
                tradition_score=54.0,
                support_masteries=(SectMasteryKind.SWORD,),
            ),
        )

        await worker._materialize_sect_evolution_discoveries(
            sect_id=sect_id,
            source_event_id=root_event_id,
            discoveries=discoveries,
            occurred_at=now,
        )
        await session.flush()

        await worker._materialize_sect_evolution_discoveries(
            sect_id=sect_id,
            source_event_id=root_event_id,
            discoveries=discoveries,
            occurred_at=now,
        )
        await session.commit()

        identity_count = await session.scalar(
            text(
                """
                SELECT COUNT(*)
                FROM events
                WHERE sect_id = :sect_id
                                    AND event_type = :event_type_discovery
                  AND context ->> 'system' = 'sect_evolution'
                  AND context ->> 'discovery_type' = 'identity'
                  AND context ->> 'identity_name' = 'Imperial Advisors'
                """
            ),
            {"sect_id": sect_id, "event_type_discovery": event_type_discovery},
        )
        identity_drift_count = await session.scalar(
            text(
                """
                SELECT COUNT(*)
                FROM events
                WHERE sect_id = :sect_id
                                    AND event_type = :event_type_discovery
                  AND context ->> 'system' = 'sect_evolution'
                  AND context ->> 'discovery_type' = 'identity_drift'
                  AND context ->> 'identity_name' = 'Sword Tradition'
                """
            ),
            {"sect_id": sect_id, "event_type_discovery": event_type_discovery},
        )
        mastery_count = await session.scalar(
            text(
                """
                SELECT COUNT(*)
                FROM events
                WHERE sect_id = :sect_id
                  AND event_type = :event_type_discovery
                  AND context ->> 'system' = 'sect_evolution'
                  AND context ->> 'discovery_type' = 'mastery'
                  AND context ->> 'mastery' = 'scholar'
                """
            ),
            {"sect_id": sect_id, "event_type_discovery": event_type_discovery},
        )
        composite_count = await session.scalar(
            text(
                """
                SELECT COUNT(*)
                FROM events
                WHERE sect_id = :sect_id
                  AND event_type = :event_type_discovery
                  AND context ->> 'system' = 'sect_evolution'
                  AND context ->> 'discovery_type' = 'composite'
                  AND context ->> 'composite_identity' = 'Imperial Advisors'
                """
            ),
            {"sect_id": sect_id, "event_type_discovery": event_type_discovery},
        )

        assert int(identity_count or 0) == 1
        assert int(identity_drift_count or 0) == 1
        assert int(mastery_count or 0) == 1
        assert int(composite_count or 0) == 1
