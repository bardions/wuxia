"""Read-only comparison against an explicitly supplied disposable PostgreSQL cluster."""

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
async def test_outbox_metadata_matches_migrated_postgres() -> None:
    raw_url = os.getenv("WUXIA_DISPOSABLE_SCHEMA_TEST_URL")
    if not raw_url:
        pytest.skip("Set WUXIA_DISPOSABLE_SCHEMA_TEST_URL to a private disposable cluster")

    url = make_url(raw_url)
    socket_dir = Path(url.query.get("host", ""))
    assert url.drivername == "postgresql+asyncpg" and url.host is None
    assert socket_dir.parent == Path("/tmp") and socket_dir.name.startswith("wuxia-drift-")
    assert not socket_dir.is_symlink() and socket_dir.is_dir()
    assert socket_dir.stat().st_uid == os.getuid()
    assert socket_dir.stat().st_mode & 0o077 == 0

    engine = create_async_engine(url)
    try:
        async with engine.connect() as connection:
            def compare(sync_connection):
                inspector = inspect(sync_connection)
                indexes = {index["name"]: index for index in inspector.get_indexes("event_outbox")}
                expected = {
                    "ix_event_outbox_event_id": (["event_id"], False),
                    "ix_event_outbox_idempotency_key": (["idempotency_key"], False),
                    "uq_event_outbox_idempotency_key": (["idempotency_key"], True),
                    "ix_event_outbox_retry_scan": (["status", "next_retry_at"], False),
                    "ix_event_outbox_processing_lease_scan": (
                        ["status", "lease_expires_at"],
                        False,
                    ),
                }
                for name, (columns, unique) in expected.items():
                    assert indexes[name]["column_names"] == columns
                    assert indexes[name]["unique"] == unique
                assert any(
                    item["name"] == "event_outbox_event_id_key"
                    and item["column_names"] == ["event_id"]
                    for item in inspector.get_unique_constraints("event_outbox")
                )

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
                outbox_drift = []
                for operation in flattened:
                    kind = operation[0]
                    if kind.startswith("modify_") or kind in {"add_column", "remove_column"}:
                        table = operation[2]
                    else:
                        table_obj = getattr(operation[1], "table", None)
                        table = getattr(table_obj, "name", None)
                    if table == "event_outbox":
                        outbox_drift.append(operation)
                assert not outbox_drift, outbox_drift

            await connection.run_sync(compare)
    finally:
        await engine.dispose()
