#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

VENV_PY="${VENV_PY:-$ROOT_DIR/.venv/bin/python}"

if [[ ! -x "$VENV_PY" ]]; then
  if command -v python3 >/dev/null 2>&1; then
    VENV_PY="$(command -v python3)"
  elif command -v python >/dev/null 2>&1; then
    VENV_PY="$(command -v python)"
  else
    echo "[scheduler-mode-gate] ERROR: Python executable not found (.venv/bin/python, python3, python)" >&2
    exit 1
  fi
fi

echo "[scheduler-mode-gate] Verifying scheduler mode selection and deploy wiring"
"$VENV_PY" -m pytest \
  tests/unit/application/test_simulation_scheduler_job.py \
  tests/unit/api/test_simulation_scheduler_dependency.py \
  -q

bash ./scripts/check_deploy_hardening.sh

echo "[scheduler-mode-gate] PASS"
