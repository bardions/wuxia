from __future__ import annotations

import os
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

_REQUIRED_ALEMBIC_REVISION = "2026_12_03_0054"
_REQUIRED_TABLES = {
    "agent_attribute_states",
    "agent_attribute_growth_records",
    "sect_action_idempotency",
    "events",
}


def _postgres_target(
    url: URL,
) -> tuple[str | None, int, str | None, str | tuple[str, ...] | None]:
    if url.get_backend_name() != "postgresql":
        pytest.fail("Both configured database URLs must use PostgreSQL.")
    return (
        url.host,
        url.port or 5432,
        url.database,
        url.query.get("options"),
    )


@pytest_asyncio.fixture(scope="function")
async def sprint18_migrated_postgres_engine() -> AsyncIterator[AsyncEngine]:
    integration_url = os.getenv("POSTGRES_INTEGRATION_URL")
    migration_url = os.getenv("DATABASE_URL")
    expected_database = os.getenv("POSTGRES_INTEGRATION_EXPECTED_DATABASE")
    expected_schema = os.getenv("POSTGRES_INTEGRATION_EXPECTED_SCHEMA")

    if os.getenv("POSTGRES_INTEGRATION_DESTRUCTIVE_APPROVAL") != "approved":
        pytest.skip(
            "Set POSTGRES_INTEGRATION_DESTRUCTIVE_APPROVAL=approved only after "
            "the exact disposable target and cleanup permission are confirmed."
        )
    if not integration_url or not migration_url:
        pytest.skip("Both PostgreSQL integration and Alembic URLs must be explicitly set.")
    if not expected_database or not expected_schema:
        pytest.skip("The expected disposable database and schema must be explicitly set.")

    try:
        integration_target = _postgres_target(make_url(integration_url))
        migration_target = _postgres_target(make_url(migration_url))
    except ArgumentError:
        pytest.fail("A configured PostgreSQL URL is invalid; URL values are not displayed.")
    if integration_target != migration_target:
        pytest.fail(
            "POSTGRES_INTEGRATION_URL and DATABASE_URL do not identify the same "
            "host, port, database, and schema options."
        )

    engine = create_async_engine(integration_url, echo=False)
    try:
        async with engine.connect() as connection:
            database, schema, version_table = (
                await connection.execute(
                    text(
                        """
                        SELECT current_database(), current_schema(),
                            to_regclass('alembic_version')
                        """
                    )
                )
            ).one()
            if database != expected_database or schema != expected_schema:
                pytest.fail(
                    "The connected PostgreSQL database or schema does not match "
                    "the explicitly approved target."
                )
            if version_table is None:
                pytest.fail("The approved target has no Alembic version table.")

            revisions = (
                await connection.execute(text("SELECT version_num FROM alembic_version"))
            ).scalars().all()
            if revisions != [_REQUIRED_ALEMBIC_REVISION]:
                pytest.fail(
                    "The approved target is not at the required single Alembic head."
                )

            present_tables = set(
                (
                    await connection.execute(
                        text(
                            """
                            SELECT table_name
                            FROM information_schema.tables
                            WHERE table_schema = :schema
                                AND table_name IN (
                                    'agent_attribute_states',
                                    'agent_attribute_growth_records',
                                    'sect_action_idempotency',
                                    'events'
                                )
                            """
                        ),
                        {"schema": expected_schema},
                    )
                ).scalars().all()
            )
            missing_tables = _REQUIRED_TABLES - present_tables
            if missing_tables:
                pytest.fail(
                    "The approved target is missing required migration tables: "
                    + ", ".join(sorted(missing_tables))
                )
        yield engine
    finally:
        await engine.dispose()
