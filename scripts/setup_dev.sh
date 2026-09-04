#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

PYTHON_BIN="${PYTHON_BIN:-python3.12}"
RUN_MIGRATIONS=true
RUN_SMOKE_TESTS=true
RUN_INTEGRATION=false
START_API=false
START_DOCKER_DB=false
FORCE_ENV_REWRITE=false
WITH_AZURE=false
AZURE_SUBSCRIPTION_ID="${AZURE_SUBSCRIPTION_ID:-}"
AZURE_RESOURCE_GROUP="${AZURE_RESOURCE_GROUP:-}"

print_help() {
  cat <<'EOF'
Usage: scripts/setup_dev.sh [options]

Bootstraps a full local development environment for Wuxia.

Options:
  --python <bin>           Python executable to use (default: python3.12)
  --skip-migrations        Skip Alembic migration step
  --skip-smoke-tests       Skip quick unit smoke tests
  --run-integration        Run Postgres integration tests if DB is reachable
  --with-docker-db         Start db service from infra/docker/docker-compose.yml
  --with-azure             Validate Azure CLI login and Container Apps extension
  --azure-subscription <id>
                           Set active Azure subscription for this shell
  --azure-resource-group <name>
                           Validate target Azure resource group exists
  --start-api              Start uvicorn after setup completes
  --force-env-rewrite      Recreate .env from .env.example (overwrites existing .env)
  -h, --help               Show this help
EOF
}

ensure_env_key() {
  local key="$1"
  local value="$2"
  if grep -q "^${key}=" .env; then
    return
  fi
  echo "${key}=${value}" >> .env
}

run_azure_checks() {
  echo "==> [Azure] Validating Azure CLI integration"

  cmd=("$ROOT_DIR/scripts/check_azure_prereqs.sh")
  if [[ -n "$AZURE_SUBSCRIPTION_ID" ]]; then
    cmd+=(--subscription "$AZURE_SUBSCRIPTION_ID")
  fi
  if [[ -n "$AZURE_RESOURCE_GROUP" ]]; then
    cmd+=(--resource-group "$AZURE_RESOURCE_GROUP")
  fi

  "${cmd[@]}"

  active_subscription_id="$(az account show --query id -o tsv)"

  ensure_env_key "AZURE_SUBSCRIPTION_ID" "$active_subscription_id"
  if [[ -n "$AZURE_RESOURCE_GROUP" ]]; then
    ensure_env_key "AZURE_RESOURCE_GROUP" "$AZURE_RESOURCE_GROUP"
  fi
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --python)
      PYTHON_BIN="$2"
      shift 2
      ;;
    --skip-migrations)
      RUN_MIGRATIONS=false
      shift
      ;;
    --skip-smoke-tests)
      RUN_SMOKE_TESTS=false
      shift
      ;;
    --run-integration)
      RUN_INTEGRATION=true
      shift
      ;;
    --with-docker-db)
      START_DOCKER_DB=true
      shift
      ;;
    --with-azure)
      WITH_AZURE=true
      shift
      ;;
    --azure-subscription)
      AZURE_SUBSCRIPTION_ID="$2"
      shift 2
      ;;
    --azure-resource-group)
      AZURE_RESOURCE_GROUP="$2"
      shift 2
      ;;
    --start-api)
      START_API=true
      shift
      ;;
    --force-env-rewrite)
      FORCE_ENV_REWRITE=true
      shift
      ;;
    -h|--help)
      print_help
      exit 0
      ;;
    *)
      echo "Unknown option: $1"
      print_help
      exit 1
      ;;
  esac
done

cd "$ROOT_DIR"

echo "==> [1/7] Checking Python executable: ${PYTHON_BIN}"
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  echo "ERROR: Python executable not found: ${PYTHON_BIN}"
  echo "Install Python 3.12 or pass --python <path-to-python>."
  exit 1
fi

echo "==> [2/7] Creating virtual environment (.venv if missing)"
if [[ ! -d .venv ]]; then
  "$PYTHON_BIN" -m venv .venv
fi

VENV_PY="$ROOT_DIR/.venv/bin/python"
if [[ ! -x "$VENV_PY" ]]; then
  echo "ERROR: Virtual environment Python not found at .venv/bin/python"
  exit 1
fi

echo "==> [3/7] Installing dependencies"
"$VENV_PY" -m pip install --upgrade pip
"$VENV_PY" -m pip install -e '.[dev]'

echo "==> [4/7] Preparing .env"
if [[ "$FORCE_ENV_REWRITE" == true && -f .env ]]; then
  rm -f .env
fi
if [[ ! -f .env ]]; then
  cp .env.example .env
fi

# Ensure onboarding-required keys are present.
if ! grep -q '^ADMIN_API_KEY=' .env; then
  echo 'ADMIN_API_KEY=dev-admin-key' >> .env
fi
if ! grep -q '^JWT_ACCESS_TTL_MINUTES=' .env; then
  echo 'JWT_ACCESS_TTL_MINUTES=15' >> .env
fi
if ! grep -q '^JWT_REFRESH_TTL_DAYS=' .env; then
  echo 'JWT_REFRESH_TTL_DAYS=14' >> .env
fi

if [[ "$WITH_AZURE" == true ]]; then
  run_azure_checks
fi

set -a
# shellcheck disable=SC1091
source .env
set +a

if [[ -z "${DATABASE_URL:-}" ]]; then
  echo "ERROR: DATABASE_URL is not set in .env"
  exit 1
fi

if [[ "$START_DOCKER_DB" == true ]]; then
  echo "==> [5/7] Starting Docker Postgres service (optional)"
  if command -v docker >/dev/null 2>&1; then
    (cd infra/docker && docker compose up -d db)
  else
    echo "WARNING: docker command not found. Skipping --with-docker-db step."
  fi
fi

echo "==> [5/7] Validating Postgres connectivity"
if ! "$VENV_PY" - <<'PY'
import asyncio
import os
import sys

import asyncpg


def normalize_asyncpg_dsn(db_url: str) -> str:
    for prefix in (
        "postgresql+asyncpg://",
        "postgres+asyncpg://",
        "postgresql+psycopg://",
        "postgresql+psycopg2://",
        "postgres+psycopg://",
        "postgres+psycopg2://",
    ):
        if db_url.startswith(prefix):
            return db_url.replace(prefix, "postgresql://", 1)
    return db_url


async def main() -> int:
    db_url = os.environ.get("DATABASE_URL", "")
    if not db_url:
        print("DATABASE_URL is empty", file=sys.stderr)
        return 2

    asyncpg_dsn = normalize_asyncpg_dsn(db_url)
    try:
        conn = await asyncpg.connect(asyncpg_dsn, timeout=4)
    except Exception as exc:  # pragma: no cover
        print(f"DB_CONNECT_FAIL: {exc}", file=sys.stderr)
        return 1
    try:
        row = await conn.fetchrow("select current_database() as db, current_user as usr")
        print(f"DB_CONNECT_OK db={row['db']} user={row['usr']}")
    finally:
        await conn.close()
    return 0


raise SystemExit(asyncio.run(main()))
PY
then
  echo "ERROR: Could not connect to DATABASE_URL."
  echo "This script intentionally uses an asyncpg-compatible DSN for validation, while keeping DATABASE_URL in SQLAlchemy form (postgresql+asyncpg://...)."
  echo "See docs/deployment/postgres-integration-testing.md for URL and troubleshooting steps."
  exit 1
fi

if [[ "$RUN_MIGRATIONS" == true ]]; then
  echo "==> [6/7] Running migrations"
  "$VENV_PY" -m alembic upgrade head
  "$VENV_PY" -m alembic current
else
  echo "==> [6/7] Skipping migrations (--skip-migrations)"
fi

echo "==> [7/7] Verification"
if [[ "$RUN_SMOKE_TESTS" == true ]]; then
  SECRET_KEY="${SECRET_KEY:-test}" \
  AZURE_OPENAI_ENDPOINT="${AZURE_OPENAI_ENDPOINT:-https://example.openai.azure.com}" \
  AZURE_OPENAI_API_KEY="${AZURE_OPENAI_API_KEY:-test}" \
  AZURE_OPENAI_DEPLOYMENT="${AZURE_OPENAI_DEPLOYMENT:-test}" \
  "$VENV_PY" -m pytest \
  tests/unit/domain/test_story_chain_rules.py \
  tests/unit/domain/test_memory.py -q
else
  echo "Skipping smoke tests (--skip-smoke-tests)."
fi

if [[ "$RUN_INTEGRATION" == true ]]; then
  export POSTGRES_INTEGRATION_URL="${POSTGRES_INTEGRATION_URL:-${DATABASE_URL}}"
  SECRET_KEY="${SECRET_KEY:-test}" \
  AZURE_OPENAI_ENDPOINT="${AZURE_OPENAI_ENDPOINT:-https://example.openai.azure.com}" \
  AZURE_OPENAI_API_KEY="${AZURE_OPENAI_API_KEY:-test}" \
  AZURE_OPENAI_DEPLOYMENT="${AZURE_OPENAI_DEPLOYMENT:-test}" \
  POSTGRES_INTEGRATION_URL="$POSTGRES_INTEGRATION_URL" \
  "$VENV_PY" -m pytest tests/integration/test_relationship_system_postgres.py -q
fi

if [[ "$START_API" == true ]]; then
  echo "Starting API server on http://0.0.0.0:8000"
  exec "$VENV_PY" -m uvicorn wuxia.main:app --host 0.0.0.0 --port 8000 --reload
fi

echo "Setup complete."
echo "Activate venv: source .venv/bin/activate"
echo "Run API: .venv/bin/python -m uvicorn wuxia.main:app --host 0.0.0.0 --port 8000 --reload"