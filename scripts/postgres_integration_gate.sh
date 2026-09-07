#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

VENV_PY="${VENV_PY:-$ROOT_DIR/.venv/bin/python}"
POSTGRES_URL="${POSTGRES_INTEGRATION_URL:-${DATABASE_URL:-postgresql+asyncpg://wuxia:wuxia@localhost:5433/wuxia}}"

if [[ ! -x "$VENV_PY" ]]; then
  if command -v python3 >/dev/null 2>&1; then
    VENV_PY="$(command -v python3)"
  elif command -v python >/dev/null 2>&1; then
    VENV_PY="$(command -v python)"
  else
    echo "[postgres-integration-gate] ERROR: Python executable not found (.venv/bin/python, python3, python)" >&2
    exit 1
  fi
fi

ensure_local_postgres() {
  if [[ -z "${POSTGRES_INTEGRATION_URL:-}" && -z "${DATABASE_URL:-}" ]]; then
    return 0
  fi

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
    echo "[postgres-integration-gate] Postgres is not reachable; bootstrapping local database via docker compose"
    (cd "$ROOT_DIR/infra/docker" && docker compose up -d db)

    for attempt in $(seq 1 30); do
      if check_postgres_ready; then
        return 0
      fi
      sleep 2
    done
  fi

  echo "[postgres-integration-gate] ERROR: Postgres is unavailable at $POSTGRES_URL" >&2
  echo "[postgres-integration-gate] Start it with: docker compose up -d db (from infra/docker) or point POSTGRES_INTEGRATION_URL to a reachable instance." >&2
  exit 1
}

reset_local_postgres_for_gate() {
  case "$POSTGRES_URL" in
    *localhost*|*127.0.0.1*) ;;
    *) return 0 ;;
  esac

  if ! command -v docker >/dev/null 2>&1; then
    return 0
  fi

  echo "[postgres-integration-gate] Resetting local validation database to a clean migration state"
  (cd "$ROOT_DIR/infra/docker" && docker compose down -v --remove-orphans >/dev/null 2>&1 || true)
  (cd "$ROOT_DIR/infra/docker" && docker compose up -d db >/dev/null)

  for attempt in $(seq 1 30); do
    if docker compose -f "$ROOT_DIR/infra/docker/docker-compose.yml" exec -T db sh -lc "pg_isready -U wuxia -d postgres" >/dev/null 2>&1; then
      break
    fi
    sleep 1
  done

  docker compose -f "$ROOT_DIR/infra/docker/docker-compose.yml" exec -T db sh -lc "psql -U wuxia -d postgres -v ON_ERROR_STOP=1 -c \"SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = 'wuxia' AND pid <> pg_backend_pid();\""
  docker compose -f "$ROOT_DIR/infra/docker/docker-compose.yml" exec -T db sh -lc "dropdb -U wuxia --if-exists wuxia"
  docker compose -f "$ROOT_DIR/infra/docker/docker-compose.yml" exec -T db sh -lc "createdb -U wuxia wuxia"
}

export DATABASE_URL="$POSTGRES_URL"
export POSTGRES_INTEGRATION_URL="$POSTGRES_URL"
export SECRET_KEY="${SECRET_KEY:-test}"
export AZURE_OPENAI_ENDPOINT="${AZURE_OPENAI_ENDPOINT:-https://example.openai.azure.com}"
export AZURE_OPENAI_API_KEY="${AZURE_OPENAI_API_KEY:-test}"
export AZURE_OPENAI_DEPLOYMENT="${AZURE_OPENAI_DEPLOYMENT:-test}"

ensure_local_postgres
reset_local_postgres_for_gate

DEFAULT_TESTS=(
  "tests/integration/test_relationship_system_postgres.py"
  "tests/integration/test_sect_action_idempotency_postgres.py"
)

if [[ $# -gt 0 ]]; then
  TEST_TARGETS=("$@")
else
  TEST_TARGETS=("${DEFAULT_TESTS[@]}")
fi

echo "[postgres-integration-gate] Using DATABASE_URL=$DATABASE_URL"
echo "[postgres-integration-gate] Applying Alembic migrations to head"
"$VENV_PY" -m alembic upgrade head

echo "[postgres-integration-gate] Running integration checks"
"$VENV_PY" -m pytest "${TEST_TARGETS[@]}" -q

echo "[postgres-integration-gate] PASS"
