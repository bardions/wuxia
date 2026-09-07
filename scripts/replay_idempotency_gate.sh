#!/usr/bin/env bash
set -euo pipefail

# Release-gate replay/idempotency verification.
# This script intentionally fails fast when a required Postgres integration URL is absent.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

VENV_PY="${VENV_PY:-$ROOT_DIR/.venv/bin/python}"
POSTGRES_URL="${POSTGRES_INTEGRATION_URL:-${DATABASE_URL:-}}"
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

if [[ -z "$POSTGRES_URL" ]]; then
  echo "[replay-gate] ERROR: POSTGRES_INTEGRATION_URL (or DATABASE_URL) is required" >&2
  echo "[replay-gate] Example: export POSTGRES_INTEGRATION_URL=postgresql+asyncpg://wuxia:wuxia@localhost:5433/wuxia" >&2
  exit 1
fi

echo "[replay-gate] Running replay/idempotency verification suites"

export DATABASE_URL="${DATABASE_URL:-$POSTGRES_URL}"
export POSTGRES_INTEGRATION_URL="$POSTGRES_URL"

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
  -q

echo "[replay-gate] PASS"
