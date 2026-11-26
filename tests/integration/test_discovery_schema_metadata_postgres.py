"""Verify discovery metadata against migrations on disposable PostgreSQL."""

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
async def test_discovery_metadata_matches_migrated_postgres() -> None:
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
        "lost_discoveries": {
            "ix_lost_discoveries_sect_id": ["sect_id"],
            "ix_lost_discoveries_source_event_id": ["source_event_id"],
        },
        "discovery_transitions": {"ix_discovery_transitions_discovery_id": ["discovery_id"]},
        "discovery_fragments": {"ix_discovery_fragments_discovery_id": ["discovery_id"]},
        "discovery_recovery_evidence": {
            "ix_discovery_recovery_evidence_discovery_id": ["discovery_id"]
        },
        "legendary_discoveries": {"ix_legendary_discoveries_sect_id": ["sect_id"]},
        "legendary_discovery_evidence": {
            "ix_legendary_evidence_discovery_id": ["legendary_discovery_id"],
            "ix_legendary_evidence_source_event_id": ["source_event_id"],
        },
        "legendary_discovery_evaluations": {
            "ix_legendary_evaluations_discovery_id": ["legendary_discovery_id"]
        },
    }
    uniques = {
        "lost_discoveries": {"uq_lost_discovery_sect_key": ["sect_id", "discovery_key"]},
        "discovery_transitions": {
            "uq_discovery_transition_replay": ["discovery_id", "source_event_id", "to_state"]
        },
        "discovery_fragments": {
            "uq_discovery_fragment_replay": ["discovery_id", "source_event_id", "fragment_key"]
        },
        "discovery_recovery_evidence": {
            "uq_discovery_recovery_evidence_replay": [
                "discovery_id", "source_event_id", "fragment_id", "evidence_kind"
            ]
        },
        "legendary_discoveries": {
            "uq_legendary_discovery_sect_concept": ["sect_id", "concept"]
        },
        "legendary_discovery_evidence": {
            "uq_legendary_discovery_evidence": [
                "legendary_discovery_id", "source_event_id", "generation_id",
                "evidence_kind", "polarity",
            ]
        },
        "legendary_discovery_evaluations": {},
    }
    checks = {
        "lost_discoveries": {"ck_lost_discovery_state", "ck_lost_discovery_version"},
        "discovery_transitions": {
            "ck_discovery_transition_from_state", "ck_discovery_transition_to_state",
            "ck_discovery_transition_version",
        },
        "discovery_fragments": {"ck_discovery_fragment_key", "ck_discovery_fragment_digest"},
        "discovery_recovery_evidence": {"ck_discovery_recovery_evidence_kind"},
        "legendary_discoveries": {
            "ck_legendary_discovery_concept", "ck_legendary_discovery_status",
        },
        "legendary_discovery_evidence": {
            "ck_legendary_evidence_kind", "ck_legendary_evidence_polarity",
            "ck_legendary_evidence_polarity_kind", "ck_legendary_evidence_weight",
        },
        "legendary_discovery_evaluations": set(),
    }

    engine = create_async_engine(url)
    try:
        async with engine.connect() as connection:
            def compare(sync_connection):
                inspector = inspect(sync_connection)
                for table in indexes:
                    reflected_indexes = [
                        index for index in inspector.get_indexes(table)
                        if not index.get("duplicates_constraint")
                    ]
                    assert all(not index["unique"] for index in reflected_indexes)
                    assert {
                        index["name"]: index["column_names"] for index in reflected_indexes
                    } == indexes[table]
                    assert {
                        item["name"]: item["column_names"]
                        for item in inspector.get_unique_constraints(table)
                    } == uniques[table]
                    assert {
                        item["name"] for item in inspector.get_check_constraints(table)
                    } == checks[table]

                fragment_checks = inspector.get_check_constraints("discovery_fragments")
                digest = next(c["sqltext"] for c in fragment_checks
                              if c["name"] == "ck_discovery_fragment_digest")
                assert "~" in digest and "^[0-9a-f]{64}$" in digest
                metadata_check = next(
                    c for c in Base.metadata.tables["discovery_fragments"].constraints
                    if c.name == "ck_discovery_fragment_digest"
                )
                assert str(metadata_check.sqltext) == "content_digest ~ '^[0-9a-f]{64}$'"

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
