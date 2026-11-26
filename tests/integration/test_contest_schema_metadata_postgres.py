"""Verify contest metadata against migrations on disposable PostgreSQL."""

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
async def test_contest_metadata_matches_migrated_postgres() -> None:
    raw_url = os.getenv("WUXIA_DISPOSABLE_SCHEMA_TEST_URL")
    if not raw_url:
        pytest.skip("Set WUXIA_DISPOSABLE_SCHEMA_TEST_URL to a private disposable cluster")

    url = make_url(raw_url)
    socket_dir = Path(url.query.get("host", ""))
    assert url.drivername == "postgresql+asyncpg" and url.host is None
    assert socket_dir.parent == Path("/tmp") and socket_dir.name.startswith("wuxia-drift-")
    assert not socket_dir.is_symlink() and socket_dir.is_dir()
    assert socket_dir.stat().st_uid == os.getuid() and socket_dir.stat().st_mode & 0o077 == 0

    indexes = {
        "discovery_contests": {"ix_discovery_contests_sect_id": ["sect_id"]},
        "interpretation_candidates": {
            "ix_interpretation_candidates_contest_id": ["contest_id"]
        },
        "interpretation_evidence": {
            "ix_interpretation_evidence_candidate_id": ["candidate_id"],
            "ix_interpretation_evidence_source_event_id": ["source_event_id"],
        },
        "discovery_contest_resolutions": {
            "ix_discovery_contest_resolutions_contest_id": ["contest_id"],
            "ix_discovery_contest_resolutions_source_event_id": ["source_event_id"],
        },
    }
    uniques = {
        "discovery_contests": {"uq_discovery_contest_discovery": ["discovery_id"]},
        "interpretation_candidates": {
            "uq_interpretation_candidate_key": ["contest_id", "candidate_key"],
            "interpretation_candidates_created_event_id_key": ["created_event_id"],
        },
        "interpretation_evidence": {
            "uq_interpretation_evidence_citation": [
                "candidate_id", "source_event_id", "evidence_kind", "polarity"
            ],
        },
        "discovery_contest_resolutions": {},
    }
    checks = {
        "discovery_contests": {
            "ck_discovery_contest_status", "ck_discovery_contest_outcome",
            "ck_discovery_contest_version",
        },
        "interpretation_candidates": {"ck_interpretation_candidate_key"},
        "interpretation_evidence": {
            "ck_interpretation_evidence_kind", "ck_interpretation_evidence_polarity",
            "ck_interpretation_evidence_weight",
        },
        "discovery_contest_resolutions": {"ck_discovery_contest_resolution_outcome"},
    }

    engine = create_async_engine(url)
    try:
        async with engine.connect() as connection:
            def compare(sync_connection):
                inspector = inspect(sync_connection)
                for table in indexes:
                    reflected = [
                        item for item in inspector.get_indexes(table)
                        if not item.get("duplicates_constraint")
                    ]
                    assert all(not item["unique"] for item in reflected)
                    assert {
                        item["name"]: item["column_names"] for item in reflected
                    } == indexes[table]
                    assert {
                        item["name"]: item["column_names"]
                        for item in inspector.get_unique_constraints(table)
                    } == uniques[table]
                    assert {
                        item["name"] for item in inspector.get_check_constraints(table)
                    } == checks[table]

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
                    if table in indexes:
                        drift.append(operation)
                assert not drift, drift

            await connection.run_sync(compare)
    finally:
        await engine.dispose()
