"""Verify event, run, chronicle, and culture metadata on disposable PostgreSQL."""

import os
import uuid
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import inspect
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

import wuxia.infrastructure.database.orm  # noqa: F401
from wuxia.infrastructure.database.base import Base
from wuxia.infrastructure.database.orm.culture_packs import CulturePackORM, SectCultureORM
from wuxia.infrastructure.database.orm.players import PlayerORM
from wuxia.infrastructure.database.orm.sects import SectORM


def disposable_url():
    raw_url = os.getenv("WUXIA_DISPOSABLE_SCHEMA_TEST_URL")
    if not raw_url:
        pytest.skip("Set WUXIA_DISPOSABLE_SCHEMA_TEST_URL to a private disposable cluster")

    url = make_url(raw_url)
    socket_dir = Path(url.query.get("host", ""))
    assert url.drivername == "postgresql+asyncpg" and url.host is None
    assert socket_dir.parent == Path("/tmp") and socket_dir.name.startswith("wuxia-drift-")
    assert not socket_dir.is_symlink() and socket_dir.is_dir()
    assert socket_dir.stat().st_uid == os.getuid() and socket_dir.stat().st_mode & 0o077 == 0
    return url


@pytest.mark.asyncio
async def test_replay_schema_metadata_matches_migrated_postgres() -> None:
    url = disposable_url()

    tables = {
        "world_events",
        "daily_simulation_runs",
        "daily_chronicles",
        "culture_packs",
        "culture_localizations",
        "culture_pack_config",
        "sect_cultures",
    }
    indexes = {
        "world_events": {
            "ix_world_events_event_id": ["event_id"],
            "ix_world_events_simulation_date": ["sect_id", "simulation_date", "stream_version"],
        },
        "daily_simulation_runs": {"ix_daily_simulation_runs_run_key": ["run_key"]},
        "daily_chronicles": {"ix_daily_chronicles_run_id": ["run_id"]},
        "sect_cultures": {"ix_sect_cultures_culture_pack_id": ["culture_pack_id"]},
    }
    uniques = {
        "world_events": {
            "world_events_event_id_key": ["event_id"],
            "uq_world_events_stream_version": ["stream_id", "stream_version"],
        },
        "daily_simulation_runs": {
            "uq_daily_simulation_runs_run_key": ["run_key"],
            "uq_daily_simulation_runs_sect_date": ["sect_id", "simulation_date"],
        },
        "daily_chronicles": {"uq_daily_chronicles_run_id": ["run_id"]},
        "culture_packs": {"culture_packs_slug_key": ["slug"]},
        "culture_localizations": {
            "uq_culture_localization_key": ["culture_pack_id", "locale_code", "message_key"]
        },
        "culture_pack_config": {},
        "sect_cultures": {"sect_cultures_sect_id_key": ["sect_id"]},
    }

    engine = create_async_engine(url)
    try:
        async with engine.connect() as connection:
            def compare(sync_connection):
                inspector = inspect(sync_connection)
                for table in tables:
                    reflected = {
                        item["name"]: item for item in inspector.get_indexes(table)
                        if not item.get("duplicates_constraint")
                    }
                    for name, columns in indexes.get(table, {}).items():
                        assert reflected[name]["column_names"] == columns
                        assert not reflected[name]["unique"]
                    assert {
                        item["name"]: item["column_names"]
                        for item in inspector.get_unique_constraints(table)
                    } == uniques[table]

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


@pytest.mark.asyncio
async def test_culture_binding_replay_preserves_sect_ownership() -> None:
    engine = create_async_engine(disposable_url())
    try:
        async with engine.connect() as connection:
            transaction = await connection.begin()
            async with AsyncSession(connection, expire_on_commit=False) as session:
                now = datetime.now(UTC)
                players = [
                    PlayerORM(
                        id=uuid.uuid4(), username=f"schema-{uuid.uuid4()}",
                        email=f"{uuid.uuid4()}@example.test", created_at=now, last_active_at=now,
                    )
                    for _ in range(2)
                ]
                session.add_all(players)
                await session.flush()
                sects = [
                    SectORM(
                        id=uuid.uuid4(), player_id=player.id, name=f"schema-{uuid.uuid4()}",
                        tier="mortal", qi_last_updated=now, created_at=now,
                    )
                    for player in players
                ]
                pack = CulturePackORM(
                    id=uuid.uuid4(), slug=f"schema-{uuid.uuid4()}", display_name="Test",
                    default_locale="en-US", theme="test", lore_summary="test", version="1",
                )
                session.add_all([*sects, pack])
                await session.flush()
                bindings = [
                    SectCultureORM(id=uuid.uuid4(), sect_id=sect.id, culture_pack_id=pack.id)
                    for sect in sects
                ]
                session.add_all(bindings)
                await session.flush()
                assert pack.created_at.tzinfo is not None
                assert all(binding.created_at.tzinfo is not None for binding in bindings)
                bindings[0].locale_code = "en-GB"
                await session.flush()
                with pytest.raises(IntegrityError):
                    async with session.begin_nested():
                        session.add(SectCultureORM(sect_id=sects[0].id, culture_pack_id=pack.id))
                        await session.flush()
                await session.refresh(bindings[1])
                assert bindings[1].sect_id == sects[1].id
                assert bindings[1].locale_code == "en-US"
            await transaction.rollback()
    finally:
        await engine.dispose()
