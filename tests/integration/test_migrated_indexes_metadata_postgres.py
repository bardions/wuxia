"""Verify migrated indexes and constraints without hiding remaining type drift."""

import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import DateTime, bindparam, cast, inspect, select, type_coerce
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

import wuxia.infrastructure.database.orm  # noqa: F401
from wuxia.infrastructure.database.base import Base
from wuxia.infrastructure.database.orm.types import UTCNaiveDateTime


@pytest.mark.asyncio
async def test_migrated_indexes_and_constraints_match_metadata() -> None:
    raw_url = os.getenv("WUXIA_DISPOSABLE_SCHEMA_TEST_URL")
    if not raw_url:
        pytest.skip("Set WUXIA_DISPOSABLE_SCHEMA_TEST_URL to a private disposable cluster")
    url = make_url(raw_url)
    socket_dir = Path(url.query.get("host", ""))
    assert url.drivername == "postgresql+asyncpg" and url.host is None
    assert socket_dir.parent == Path("/tmp") and socket_dir.name.startswith("wuxia-drift-")
    assert not socket_dir.is_symlink() and socket_dir.is_dir()
    assert socket_dir.stat().st_uid == os.getuid() and socket_dir.stat().st_mode & 0o077 == 0

    tables = {
        "agents", "events", "expedition_submissions", "historical_sites", "memories",
        "npc_sect_decisions", "regional_landmark_influence", "regional_landmarks",
        "relationship_changes", "relationships", "rival_sect_daily_events",
        "seasonal_realm_snapshots", "sect_action_idempotency", "site_evolutions",
        "stories", "story_event_chains", "treaties",
    }
    indexes = {
        ("events", "ix_events_canonical_chronology"): [
            "sect_id", "simulation_date", "stream_version", "id",
        ],
        ("events", "ix_events_source_chronology"): ["sect_id", "simulation_date", "id"],
        ("events", "ix_events_simulation_date"): ["sect_id", "simulation_date"],
        ("site_evolutions", "ix_site_evolutions_simulation_date"): [
            "simulation_date", "site_id", "event_id",
        ],
        ("relationship_changes", "ix_relationship_changes_simulation_date"): [
            "sect_id", "simulation_date", "relationship_event_id",
        ],
        ("rival_sect_daily_events", "ix_rival_daily_events_chronology"): [
            "player_sect_id", "simulation_date", "id",
        ],
        ("story_event_chains", "ix_story_event_chains_schedule"): ["status", "scheduled_for"],
        ("expedition_submissions", "ix_expedition_submissions_resolution_event"): [
            "resolution_event_id"
        ],
    }
    engine = create_async_engine(url)
    try:
        async with engine.connect() as connection:
            def compare(sync_connection):
                inspector = inspect(sync_connection)
                for (table, name), columns in indexes.items():
                    item = next(
                        item for item in inspector.get_indexes(table) if item["name"] == name
                    )
                    assert not item["unique"] and item["column_names"] == columns
                for table, name in (
                    ("treaties", "uq_treaties_initiator_idempotency"),
                    ("npc_sect_decisions", "uq_npc_decision_sect_day"),
                    ("regional_landmark_influence", "uq_landmark_sect_snapshot"),
                ):
                    item = next(
                        item for item in inspector.get_indexes(table) if item["name"] == name
                    )
                    assert item["unique"] and not item.get("duplicates_constraint")
                for table, names in {
                    "historical_sites": {
                        "ck_historical_sites_visibility", "ck_historical_sites_private_has_owner",
                    },
                    "story_event_chains": {"ck_story_event_chains_no_self"},
                    "site_evolutions": {
                        "ck_site_evolution_from_state", "ck_site_evolution_to_state",
                        "ck_site_evolution_family",
                    },
                }.items():
                    assert names <= {
                        item["name"] for item in inspector.get_check_constraints(table)
                    }
                for table, column in (
                    ("agents", "traits"),
                    ("agents", "goals"),
                    ("agents", "identity"),
                    ("events", "context"),
                    ("sects", "evolution_mastery_states"),
                    ("sects", "evolution_identity_summary"),
                ):
                    database_column = next(
                        item for item in inspector.get_columns(table) if item["name"] == column
                    )
                    assert isinstance(database_column["type"], JSONB)
                    assert isinstance(Base.metadata.tables[table].c[column].type, JSONB)
                for table, column in (
                    ("events", "occurred_at"),
                    ("memories", "timestamp"),
                    ("memories", "created_at"),
                    ("memories", "expires_at"),
                    ("memories", "last_recalled_at"),
                    ("relationship_changes", "occurred_at"),
                    ("relationships", "updated_at"),
                    ("stories", "generated_at"),
                    ("story_event_chains", "scheduled_for"),
                    ("story_event_chains", "created_at"),
                    ("story_event_chains", "processed_at"),
                ):
                    database_column = next(
                        item for item in inspector.get_columns(table) if item["name"] == column
                    )
                    assert database_column["type"].timezone
                    assert isinstance(
                        Base.metadata.tables[table].c[column].type, UTCNaiveDateTime
                    )
                timestamp = datetime(
                    2026, 11, 19, 15, 0, tzinfo=timezone(timedelta(hours=3))
                )
                round_trip = sync_connection.scalar(
                    select(
                        type_coerce(
                            cast(
                                bindparam("timestamp", type_=UTCNaiveDateTime()),
                                DateTime(timezone=True),
                            ),
                            UTCNaiveDateTime(),
                        )
                    ),
                    {"timestamp": timestamp},
                )
                assert round_trip == datetime(2026, 11, 19, 12, 0)
                assert round_trip.tzinfo is None

                operations = compare_metadata(
                    MigrationContext.configure(sync_connection, opts={"compare_type": True}),
                    Base.metadata,
                )
                flat = [
                    item for operation in operations
                    for item in (operation if isinstance(operation, list) else [operation])
                ]
                drift = [
                    operation for operation in flat
                    if operation[0] in {
                        "add_index", "remove_index", "add_constraint", "remove_constraint",
                    }
                    and getattr(getattr(operation[1], "table", None), "name", None) in tables
                ]
                assert not drift, drift

            await connection.run_sync(compare)
    finally:
        await engine.dispose()
