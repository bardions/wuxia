#!/usr/bin/env bash
set -euo pipefail

# Release-gate authentication abuse verification.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

VENV_PY="${VENV_PY:-$ROOT_DIR/.venv/bin/python}"
POSTGRES_URL="${POSTGRES_INTEGRATION_URL:-${DATABASE_URL:-}}"

if [[ ! -x "$VENV_PY" ]]; then
  if command -v python3 >/dev/null 2>&1; then
    VENV_PY="$(command -v python3)"
  elif command -v python >/dev/null 2>&1; then
    VENV_PY="$(command -v python)"
  else
    echo "[auth-abuse-gate] ERROR: Python executable not found (.venv/bin/python, python3, python)" >&2
    exit 1
  fi
fi

if [[ -z "$POSTGRES_URL" ]]; then
  echo "[auth-abuse-gate] ERROR: POSTGRES_INTEGRATION_URL (or DATABASE_URL) is required" >&2
  echo "[auth-abuse-gate] Example: export POSTGRES_INTEGRATION_URL=postgresql+asyncpg://wuxia:wuxia@localhost:5433/wuxia" >&2
  exit 1
fi

echo "[auth-abuse-gate] Running production-style auth abuse verification"

export DATABASE_URL="${DATABASE_URL:-$POSTGRES_URL}"
export POSTGRES_INTEGRATION_URL="$POSTGRES_URL"

echo "[auth-abuse-gate] Applying migrations to head"
"$VENV_PY" -m alembic upgrade head

SECRET_KEY="${SECRET_KEY:-test}" \
DATABASE_URL="$DATABASE_URL" \
POSTGRES_INTEGRATION_URL="$POSTGRES_INTEGRATION_URL" \
AZURE_OPENAI_ENDPOINT="${AZURE_OPENAI_ENDPOINT:-https://example.openai.azure.com}" \
AZURE_OPENAI_API_KEY="${AZURE_OPENAI_API_KEY:-test}" \
AZURE_OPENAI_DEPLOYMENT="${AZURE_OPENAI_DEPLOYMENT:-test}" \
"$VENV_PY" -m pytest \
  tests/integration/test_auth_abuse_postgres.py \
  -q

echo "[auth-abuse-gate] PASS"
