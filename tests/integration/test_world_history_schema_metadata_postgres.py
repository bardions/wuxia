"""Verify world-history metadata against a migrated disposable PostgreSQL cluster."""

import os
from pathlib import Path

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import inspect
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

import wuxia.infrastructure.database.orm  # noqa: F401
from wuxia.infrastructure.database.base import Base


@pytest.mark.asyncio
async def test_world_history_metadata_matches_migrated_postgres() -> None:
    raw_url = os.getenv("WUXIA_DISPOSABLE_SCHEMA_TEST_URL")
    if not raw_url:
        pytest.skip("Set WUXIA_DISPOSABLE_SCHEMA_TEST_URL to a private disposable cluster")

    url = make_url(raw_url)
    socket_dir = Path(url.query.get("host", ""))
    assert url.drivername == "postgresql+asyncpg" and url.host is None
    assert socket_dir.parent == Path("/tmp") and socket_dir.name.startswith("wuxia-drift-")
    assert not socket_dir.is_symlink() and socket_dir.is_dir()
    assert socket_dir.stat().st_uid == os.getuid() and socket_dir.stat().st_mode & 0o077 == 0

    tables = {"world_history_evidence", "world_history_legacy", "future_generation_impacts"}
    expected_indexes = {
        "world_history_evidence": {
            "ix_world_history_evidence_sect_generation": ["sect_id", "generation_id"],
            "ix_world_history_evidence_source_event": ["source_event_id"],
            "ix_world_history_evidence_simulation_date": [
                "sect_id", "simulation_date", "source_event_id"
            ],
        },
        "world_history_legacy": {"ix_world_history_legacy_sect": ["sect_id"]},
        "future_generation_impacts": {"ix_future_generation_impact_sect": ["sect_id"]},
    }
    expected_unique = {
        "world_history_evidence": {
            "world_history_evidence_created_event_id_key": ["created_event_id"],
            "uq_world_history_evidence_source_id": ["source_event_id", "evidence_id"],
        },
        "world_history_legacy": {
            "world_history_legacy_projection_event_id_key": ["projection_event_id"],
            "uq_world_history_legacy_generation": ["sect_id", "generation_id"],
        },
        "future_generation_impacts": {
            "future_generation_impacts_impact_event_id_key": ["impact_event_id"],
            "uq_future_generation_impact": ["sect_id", "generation_id"],
        },
    }
    expected_checks = {
        "ck_world_history_evidence_kind",
        "ck_world_history_evidence_polarity",
        "ck_world_history_polarity_kind",
        "ck_world_history_evidence_weight",
    }

    engine = create_async_engine(url)
    try:
        async with engine.connect() as connection:
            def compare(sync_connection):
                inspector = inspect(sync_connection)
                for table in tables:
                    indexes = {
                        index["name"]: index["column_names"]
                        for index in inspector.get_indexes(table)
                        if not index.get("duplicates_constraint")
                    }
                    assert indexes == expected_indexes[table]
                    uniques = {
                        item["name"]: item["column_names"]
                        for item in inspector.get_unique_constraints(table)
                    }
                    assert uniques == expected_unique[table]
                assert {
                    item["name"]
                    for item in inspector.get_check_constraints("world_history_evidence")
                } == expected_checks

                operations = compare_metadata(
                    MigrationContext.configure(
                        sync_connection, opts={"compare_server_default": True}
                    ),
                    Base.metadata,
                )
                flattened = [
                    item for operation in operations
                    for item in (operation if isinstance(operation, list) else [operation])
                ]
                drift = []
                for operation in flattened:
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
