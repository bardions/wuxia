from __future__ import annotations

import os
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

_REQUIRED_ALEMBIC_REVISION = "2026_12_21_0056"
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
                (await connection.execute(text("SELECT version_num FROM alembic_version")))
                .scalars()
                .all()
            )
            if revisions != [_REQUIRED_ALEMBIC_REVISION]:
                pytest.fail("The approved target is not at the required single Alembic head.")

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
                )
                .scalars()
                .all()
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


@pytest_asyncio.fixture
async def sprint20_migrated_postgres_session() -> AsyncIterator[AsyncSession]:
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
            transaction = await connection.begin()
            session = AsyncSession(
                bind=connection,
                expire_on_commit=False,
                join_transaction_mode="create_savepoint",
            )
            try:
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
                    (await connection.execute(text("SELECT version_num FROM alembic_version")))
                    .scalars()
                    .all()
                )
                if revisions != ["2026_12_21_0056"]:
                    pytest.fail("The approved target is not at the required single Sprint 20 head.")
                column = await connection.scalar(
                    text(
                        """
                        SELECT column_name
                        FROM information_schema.columns
                        WHERE table_schema = :schema
                            AND table_name = 'expedition_submissions'
                            AND column_name = 'recovery_agent_id'
                        """
                    ),
                    {"schema": expected_schema},
                )
                if column != "recovery_agent_id":
                    pytest.fail(
                        "The approved target is missing the migrated recovery investigator column."
                    )
                foreign_key = await connection.scalar(
                    text(
                        """
                        SELECT constraint_name
                        FROM information_schema.table_constraints
                        WHERE table_schema = :schema
                            AND table_name = 'expedition_submissions'
                            AND constraint_name = 'fk_expedition_submissions_recovery_agent'
                            AND constraint_type = 'FOREIGN KEY'
                        """
                    ),
                    {"schema": expected_schema},
                )
                if foreign_key != "fk_expedition_submissions_recovery_agent":
                    pytest.fail(
                        "The approved target is missing the recovery investigator foreign key."
                    )
                yield session
            finally:
                await session.close()
                if transaction.is_active:
                    await transaction.rollback()
    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def sprint23_migrated_postgres_session() -> AsyncIterator[AsyncSession]:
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
            transaction = await connection.begin()
            session = AsyncSession(
                bind=connection,
                expire_on_commit=False,
                join_transaction_mode="create_savepoint",
            )
            try:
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
                    (await connection.execute(text("SELECT version_num FROM alembic_version")))
                    .scalars()
                    .all()
                )
                if revisions != ["2026_12_29_0063"]:
                    pytest.fail("The approved target is not at the required single Sprint 26 head.")
                required_tables = {
                    "exploration_routes",
                    "agent_route_familiarity",
                    "route_detection_records",
                    "survival_exposures",
                    "survival_responses",
                    "survival_success_receipts",
                    "physical_challenge_runs",
                }
                present_tables = set(
                    (
                        await connection.execute(
                            text(
                                """
                                SELECT table_name
                                FROM information_schema.tables
                                    WHERE table_schema = :schema
                                        AND table_name IN (
                                            'exploration_routes',
                                            'agent_route_familiarity',
                                            'route_detection_records',
                                            'survival_exposures',
                                            'survival_responses',
                                            'survival_success_receipts',
                                            'physical_challenge_runs'
                                        )
                                """
                            ),
                                {"schema": expected_schema},
                        )
                    )
                    .scalars()
                    .all()
                )
                if present_tables != required_tables:
                    pytest.fail(
                        "The approved target is missing required route, detection, Survival "
                        "or physical challenge migration tables."
                    )
                route_column = await connection.scalar(
                    text(
                        """
                        SELECT column_name
                        FROM information_schema.columns
                        WHERE table_schema = :schema
                            AND table_name = 'expedition_submissions'
                            AND column_name = 'route_id'
                        """
                    ),
                    {"schema": expected_schema},
                )
                if route_column != "route_id":
                    pytest.fail(
                        "The approved target is missing the migrated route submission column."
                    )
                detection_columns = set(
                    (
                        await connection.execute(
                            text(
                                """
                                SELECT column_name
                                FROM information_schema.columns
                                WHERE table_schema = :schema
                                    AND table_name = 'expedition_submissions'
                                    AND column_name IN (
                                        'detector_agent_id', 'detection_snapshot'
                                    )
                                """
                            ),
                            {"schema": expected_schema},
                        )
                    )
                    .scalars()
                    .all()
                )
                if detection_columns != {"detector_agent_id", "detection_snapshot"}:
                    pytest.fail(
                        "The approved target is missing the migrated detection submission column."
                    )
                fact_column = await connection.scalar(
                    text(
                        """
                        SELECT column_name FROM information_schema.columns
                        WHERE table_schema = :schema AND table_name = 'exploration_routes'
                            AND column_name = 'detection_fact'
                        """
                    ),
                    {"schema": expected_schema},
                )
                if fact_column is None:
                    pytest.fail("The approved target is missing source-backed route detection.")
                yield session
            finally:
                await session.close()
                if transaction.is_active:
                    await transaction.rollback()
    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def sprint22_migrated_postgres_session(
    sprint23_migrated_postgres_session: AsyncSession,
) -> AsyncIterator[AsyncSession]:
    """Compatibility fixture name for the existing route-traversal integration cases."""
    yield sprint23_migrated_postgres_session


@pytest_asyncio.fixture
async def sprint20_pre_migration_postgres_target() -> AsyncIterator[None]:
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
                (await connection.execute(text("SELECT version_num FROM alembic_version")))
                .scalars()
                .all()
            )
            if revisions != ["2026_12_21_0055"]:
                pytest.fail("The approved migration target must be at the single 0055 revision.")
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
                                    'expedition_submissions'
                                )
                            """
                        ),
                        {"schema": expected_schema},
                    )
                )
                .scalars()
                .all()
            )
            if present_tables != {
                "agent_attribute_states",
                "agent_attribute_growth_records",
                "expedition_submissions",
            }:
                pytest.fail("The approved 0055 target is missing required migration tables.")
            recovery_column = await connection.scalar(
                text(
                    """
                    SELECT column_name
                    FROM information_schema.columns
                    WHERE table_schema = :schema
                        AND table_name = 'expedition_submissions'
                        AND column_name = 'recovery_agent_id'
                    """
                ),
                {"schema": expected_schema},
            )
            if recovery_column is not None:
                pytest.fail("The approved 0055 target already has the 0056 recovery column.")
    finally:
        await engine.dispose()
    yield
