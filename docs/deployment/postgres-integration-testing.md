# Postgres Integration URL and Test Runbook

This runbook defines the exact steps to build a valid Postgres URL, apply migrations, and run integration tests.

## Goal

You should be able to run a single local verification command that:

- applies Alembic migrations to `head`
- runs the Postgres-backed integration checks
- avoids `ConnectionRefusedError` when the database is reachable

The preferred path is the repo wrapper in `scripts/postgres_integration_gate.sh`.

## Prerequisites

- Python virtual environment exists at `.venv`
- App dependencies are installed
- A reachable Postgres server is running
- Required app env vars are set (`SECRET_KEY`, `DATABASE_URL`, `AZURE_OPENAI_*`)

## One-command local validation

From the repo root, use:

```bash
export POSTGRES_INTEGRATION_URL="postgresql+asyncpg://wuxia:wuxia@localhost:5433/wuxia"
bash ./scripts/postgres_integration_gate.sh
```

The wrapper will:

1. check whether Postgres is reachable
2. start the local Docker database if it is not running
3. reset the local validation database to a clean state before migration so stale `alembic_version` rows cannot block a new run
4. apply Alembic migrations to `head`
5. run the real Postgres-backed integration checks

This is the equivalent of:

```bash
cd infra/docker && docker compose down -v --remove-orphans
docker compose up -d db
export POSTGRES_INTEGRATION_URL="postgresql+asyncpg://wuxia:wuxia@localhost:5433/wuxia"

docker compose exec -T db sh -lc "psql -U wuxia -d postgres -c \"SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = 'wuxia' AND pid <> pg_backend_pid();\""
docker compose exec -T db sh -lc "dropdb -U wuxia --if-exists wuxia"
docker compose exec -T db sh -lc "createdb -U wuxia wuxia"

# The local Docker Postgres instance is exposed on 5433 to avoid collisions with any host-level Postgres already listening on 5432.

> Keep the terminate/drop/create steps as separate commands. `DROP DATABASE` must run outside a transaction block, so combining it with a `psql -c` transaction is not valid PostgreSQL. The volume reset is the true clean-state guarantee when the compose volume retained stale schema state from an earlier run.

.venv/bin/python -m alembic upgrade head
.venv/bin/python -m pytest \
  tests/integration/test_relationship_system_postgres.py \
  tests/integration/test_sect_action_idempotency_postgres.py \
  -q
```

## Step 1: Choose a Reachable Postgres Host

Use one of these:

- `localhost` if Postgres is running in the same Linux/WSL environment
- container hostname (for example `db`) when running from another container on the same Docker network
- remote host/IP for a managed Postgres instance

If your tests fail with:

- `Connect call failed ('127.0.0.1', 5432)`

the server is not reachable from your current shell.

## Step 2: Build a Valid Async SQLAlchemy URL

Format used by this project:

```text
postgresql+asyncpg://<user>:<password>@<host>:<port>/<database>
```

Examples:

- local Compose default from `infra/docker/docker-compose.yml`:

```text
postgresql+asyncpg://wuxia:wuxia@localhost:5433/wuxia
```

- local custom user/database:

```text
postgresql+asyncpg://postgres:postgres@localhost:5432/wuxia_steps
```

- Azure Flexible Server style:

```text
postgresql+asyncpg://wuxiaadmin:<password>@wuxia-staging-pg.postgres.database.azure.com:5432/wuxia_steps
```

Notes:

- If password has special characters like `@`, `:`, `/`, URL-encode them.
- Keep the `+asyncpg` driver suffix.

## Step 3: Export Runtime Variables

Set both DB vars to the same reachable instance for local verification:

```bash
export SECRET_KEY=test
export AZURE_OPENAI_ENDPOINT=https://example.openai.azure.com
export AZURE_OPENAI_API_KEY=test
export AZURE_OPENAI_DEPLOYMENT=test

export DATABASE_URL=postgresql+asyncpg://wuxia:wuxia@localhost:5433/wuxia
export POSTGRES_INTEGRATION_URL="$DATABASE_URL"
```

## Step 4: Verify DB Reachability Before Tests

```bash
.venv/bin/python - <<'PY'
import asyncio
import os
import asyncpg

async def main() -> None:
    conn = await asyncpg.connect(os.environ["DATABASE_URL"])
    try:
        row = await conn.fetchrow("select current_database() as db, current_user as usr")
        print(f"connected db={row['db']} user={row['usr']}")
    finally:
        await conn.close()

asyncio.run(main())
PY
```

Expected output includes `connected db=... user=...`.

## Step 5: Apply Migrations

Use module invocation so PATH does not need an `alembic` binary:

```bash
.venv/bin/python -m alembic upgrade head
.venv/bin/python -m alembic current
.venv/bin/python -m alembic heads
```

Expected:

- `current` matches `heads`
- includes the current top migration in this chain (currently `2026_09_07_0014_metrics_table_backfill`)

## Step 6: Run Integration Tests

```bash
SECRET_KEY=test \
DATABASE_URL="$DATABASE_URL" \
POSTGRES_INTEGRATION_URL="$POSTGRES_INTEGRATION_URL" \
AZURE_OPENAI_ENDPOINT=https://example.openai.azure.com \
AZURE_OPENAI_API_KEY=test \
AZURE_OPENAI_DEPLOYMENT=test \
.venv/bin/python -m pytest tests/integration/test_relationship_system_postgres.py -q
```

Expected:

- tests execute (not skipped)
- migration object checks pass
- real writes/reads pass
- replay-safe sect identity discovery materialization does not create duplicate `identity` or `identity_drift` events

Auth abuse production-style suite:

```bash
SECRET_KEY=test \
DATABASE_URL="$DATABASE_URL" \
POSTGRES_INTEGRATION_URL="$POSTGRES_INTEGRATION_URL" \
AZURE_OPENAI_ENDPOINT=https://example.openai.azure.com \
AZURE_OPENAI_API_KEY=test \
AZURE_OPENAI_DEPLOYMENT=test \
.venv/bin/python -m pytest tests/integration/test_auth_abuse_postgres.py -q
```

Or use the release-gate wrapper:

```bash
bash ./scripts/auth_abuse_integration_gate.sh
```

Replay/idempotency release gate:

```bash
bash ./scripts/replay_idempotency_gate.sh
```

Notes:

- by default this wrapper resets the local `public` schema before applying migrations so stale `alembic_version` rows cannot leave the database stamped at head but structurally incomplete
- automatic reset is limited to `localhost` and `127.0.0.1` integration URLs as a safety guard
- set `REPLAY_GATE_RESET_SCHEMA=false` only if you intentionally want to preserve an existing local integration schema

## Troubleshooting

- `command not found: alembic`
  - Use `.venv/bin/python -m alembic ...`.
- `ConnectionRefusedError` to `127.0.0.1:5432`
  - Postgres is not running or not reachable from this shell.
- Docker unavailable in WSL shell
  - Enable Docker Desktop WSL integration, or use a native/remote Postgres and update URLs.
- Integration tests are skipped
  - `POSTGRES_INTEGRATION_URL` is unset or empty.

## Recommended Local Source of Truth

For this repository defaults, keep `.env` aligned with `.env.example` and `infra/docker/docker-compose.yml`:

- `DATABASE_URL=postgresql+asyncpg://wuxia:wuxia@localhost:5433/wuxia`

Then export:

- `POSTGRES_INTEGRATION_URL=$DATABASE_URL`
