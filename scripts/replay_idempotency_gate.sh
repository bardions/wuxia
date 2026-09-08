#!/usr/bin/env bash
set -euo pipefail

# Release-gate replay/idempotency verification.
# This script intentionally fails fast when a required Postgres integration URL is absent.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

VENV_PY="${VENV_PY:-$ROOT_DIR/.venv/bin/python}"
POSTGRES_URL="${POSTGRES_INTEGRATION_URL:-${DATABASE_URL:-postgresql+asyncpg://wuxia:wuxia@localhost:5433/wuxia}}"
REPLAY_GATE_RESET_SCHEMA="${REPLAY_GATE_RESET_SCHEMA:-true}"

if [[ ! -x "$VENV_PY" ]]; then
  if command -v python3 >/dev/null 2>&1; then
    VENV_PY="$(command -v python3)"
  elif command -v python >/dev/null 2>&1; then
    VENV_PY="$(command -v python)"
  else
    echo "[replay-gate] ERROR: Python executable not found (.venv/bin/python, python3, python)" >&2
    exit 1
  fi
fi

ensure_local_postgres() {
  check_postgres_ready() {
    "$VENV_PY" - <<'PY'
import os
import asyncio
import asyncpg

url = os.environ.get("POSTGRES_INTEGRATION_URL") or os.environ.get("DATABASE_URL")
if not url:
    raise SystemExit(0)

async def main() -> None:
    normalized = url.replace("postgresql+asyncpg://", "postgresql://")
    normalized = normalized.replace("postgres+asyncpg://", "postgresql://")
    try:
        conn = await asyncpg.connect(normalized, timeout=3.0)
    except Exception:
        raise SystemExit(1)
    else:
        await conn.close()

asyncio.run(main())
PY
  }

  if check_postgres_ready; then
    return 0
  fi

  if command -v docker >/dev/null 2>&1; then
    echo "[replay-gate] Postgres is not reachable; bootstrapping local database via docker compose"
    (cd "$ROOT_DIR/infra/docker" && docker compose up -d db)

    for attempt in $(seq 1 30); do
      if check_postgres_ready; then
        return 0
      fi
      sleep 2
    done
  fi

  echo "[replay-gate] ERROR: Postgres is unavailable at $POSTGRES_URL" >&2
  echo "[replay-gate] Start it with: docker compose up -d db (from infra/docker) or point POSTGRES_INTEGRATION_URL to a reachable instance." >&2
  exit 1
}

echo "[replay-gate] Running replay/idempotency verification suites"

export DATABASE_URL="${DATABASE_URL:-$POSTGRES_URL}"
export POSTGRES_INTEGRATION_URL="$POSTGRES_URL"

ensure_local_postgres

if [[ "$REPLAY_GATE_RESET_SCHEMA" == "true" ]]; then
  echo "[replay-gate] Resetting local public schema"
  REPLAY_GATE_POSTGRES_URL="$POSTGRES_URL" "$VENV_PY" - <<'PY'
import asyncio
import os
from urllib.parse import urlparse

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine


url = os.environ["REPLAY_GATE_POSTGRES_URL"]
parsed = urlparse(url)
host = parsed.hostname or ""

if host not in {"localhost", "127.0.0.1"}:
  raise SystemExit(
    "[replay-gate] ERROR: automatic schema reset is only allowed for localhost integration databases. "
    "Set REPLAY_GATE_RESET_SCHEMA=false to skip reset explicitly."
  )


async def main() -> None:
  engine = create_async_engine(url)
  try:
    async with engine.begin() as conn:
      await conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
      await conn.execute(text("CREATE SCHEMA public"))
      await conn.execute(text("GRANT ALL ON SCHEMA public TO public"))
  finally:
    await engine.dispose()


asyncio.run(main())
PY
fi

echo "[replay-gate] Applying migrations to head"
"$VENV_PY" -m alembic upgrade head

SECRET_KEY="${SECRET_KEY:-test}" \
DATABASE_URL="$DATABASE_URL" \
POSTGRES_INTEGRATION_URL="$POSTGRES_INTEGRATION_URL" \
AZURE_OPENAI_ENDPOINT="${AZURE_OPENAI_ENDPOINT:-https://example.openai.azure.com}" \
AZURE_OPENAI_API_KEY="${AZURE_OPENAI_API_KEY:-test}" \
AZURE_OPENAI_DEPLOYMENT="${AZURE_OPENAI_DEPLOYMENT:-test}" \
"$VENV_PY" -m pytest \
  tests/integration/test_postgres_event_store.py \
  tests/integration/test_relationship_system_postgres.py \
  tests/integration/test_story_chain_sect_evolution_replay_postgres.py \
  tests/unit/application/test_simulation_memory_capture_consumer.py \
  tests/unit/application/test_story_chain_engine.py \
  tests/integration/test_sect_action_idempotency_postgres.py \
  -q

echo "[replay-gate] PASS"
