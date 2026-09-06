# Postgres Integration URL and Test Runbook

This runbook defines the exact steps to build a valid Postgres URL, apply migrations, and run integration tests.

## Goal

You should be able to run:

- Alembic migrations to `head`
- `tests/integration/test_relationship_system_postgres.py`

without `ConnectionRefusedError`.

## Prerequisites

- Python virtual environment exists at `.venv`
- App dependencies are installed
- A reachable Postgres server is running
- Required app env vars are set (`SECRET_KEY`, `DATABASE_URL`, `AZURE_OPENAI_*`)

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
postgresql+asyncpg://wuxia:wuxia@localhost:5432/wuxia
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

export DATABASE_URL=postgresql+asyncpg://wuxia:wuxia@localhost:5432/wuxia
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
- includes `2026_09_02_0006_story_chain_engine`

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

- `DATABASE_URL=postgresql+asyncpg://wuxia:wuxia@localhost/wuxia`

Then export:

- `POSTGRES_INTEGRATION_URL=$DATABASE_URL`
