#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

log() {
  printf '[local-alpha-gate] %s\n' "$*"
}

fail() {
  printf '[local-alpha-gate] ERROR: %s\n' "$*" >&2
  exit 1
}

[[ -x "$ROOT_DIR/.venv/bin/python" ]] || fail "Missing repo virtualenv at .venv/bin/python"
[[ -x "$ROOT_DIR/frontend/node_modules/.bin/next" ]] || fail "Frontend dependencies are not installed"
[[ -x "$ROOT_DIR/frontend/node_modules/.bin/playwright" ]] || fail "Playwright dependencies are not installed"

log "Checking deployment hardening contract"
bash "$ROOT_DIR/scripts/check_deploy_hardening.sh"

log "Running backend suite"
"$ROOT_DIR/.venv/bin/pytest" --tb=no -q

log "Building frontend with the production server contract"
(
  cd "$ROOT_DIR/frontend"
  FASTAPI_INTERNAL_URL="${FASTAPI_INTERNAL_URL:-http://127.0.0.1:8000}" \
    NEXT_PUBLIC_DEMO_MODE=false npm run build
)

log "Running Chromium browser suite"
(
  cd "$ROOT_DIR/frontend"
  npx playwright test --project=chromium --workers=1
)

log "PASS: local code, build, deployment-contract, and browser gates are green"
log "External gates still required: staging rehearsal, Azure runtime smoke, and real retention cohort evidence"
