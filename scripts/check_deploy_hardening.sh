#!/usr/bin/env bash
set -euo pipefail

# Deployment hardening policy gate for Azure promotion workflows.

STAGING_WF=".github/workflows/deploy-staging.yml"
PRODUCTION_WF=".github/workflows/deploy-production.yml"

fail() {
  printf '[deploy-hardening] ERROR: %s\n' "$*" >&2
  exit 1
}

require_line() {
  local file="$1"
  local pattern="$2"
  if ! grep -q -- "$pattern" "$file"; then
    fail "Missing pattern '$pattern' in $file"
  fi
}

main() {
  [[ -f "$STAGING_WF" ]] || fail "Missing $STAGING_WF"
  [[ -f "$PRODUCTION_WF" ]] || fail "Missing $PRODUCTION_WF"

  # Both workflows must keep migration and secret wiring boundaries.
  require_line "$STAGING_WF" "containerapp job secret set"
  require_line "$PRODUCTION_WF" "containerapp job secret set"
  require_line "$STAGING_WF" "containerapp secret set"
  require_line "$PRODUCTION_WF" "containerapp secret set"
  require_line "$STAGING_WF" "DATABASE_URL=secretref:database-url"
  require_line "$PRODUCTION_WF" "DATABASE_URL=secretref:database-url"
  require_line "$STAGING_WF" "SECRET_KEY=secretref:secret-key"
  require_line "$PRODUCTION_WF" "SECRET_KEY=secretref:secret-key"
  require_line "$STAGING_WF" "READINESS_OUTBOX_PENDING_BACKLOG_AGE_SECONDS"
  require_line "$PRODUCTION_WF" "READINESS_OUTBOX_PENDING_BACKLOG_AGE_SECONDS"
  require_line "$STAGING_WF" "READINESS_OUTBOX_LAG_SECONDS"
  require_line "$PRODUCTION_WF" "READINESS_OUTBOX_LAG_SECONDS"
  require_line "$STAGING_WF" "READINESS_OUTBOX_FAILED_MESSAGES"
  require_line "$PRODUCTION_WF" "READINESS_OUTBOX_FAILED_MESSAGES"
  require_line "$STAGING_WF" "READINESS_OUTBOX_DEAD_LETTER_MESSAGES"
  require_line "$PRODUCTION_WF" "READINESS_OUTBOX_DEAD_LETTER_MESSAGES"

  # Worker app deployment is required in both environments.
  require_line "$STAGING_WF" "Deploy worker Container App revision"
  require_line "$PRODUCTION_WF" "Deploy worker Container App revision"
  require_line "$STAGING_WF" "--command \"wuxia-worker\""
  require_line "$PRODUCTION_WF" "--command \"wuxia-worker\""

  # Mode safety must be explicit and environment-specific.
  require_line "$STAGING_WF" "WORKER_SHADOW_MODE=\${{ inputs.active_rehearsal && 'false' || 'true' }}"
  require_line "$PRODUCTION_WF" "WORKER_SHADOW_MODE=false"
  require_line "$STAGING_WF" "SIMULATION_SCHEDULER_MODE=job"
  require_line "$PRODUCTION_WF" "SIMULATION_SCHEDULER_MODE=job"

  # API smoke checks must include readiness checks in both envs.
  require_line "$STAGING_WF" "/healthz"
  require_line "$STAGING_WF" "/readyz"
  require_line "$PRODUCTION_WF" "/healthz"
  require_line "$PRODUCTION_WF" "/readyz"
  require_line "$STAGING_WF" "/api/v1/admin/events/metrics/operational-dashboard"
  require_line "$PRODUCTION_WF" "/api/v1/admin/events/metrics/operational-dashboard"
  require_line "$STAGING_WF" "X-Admin-Key"
  require_line "$PRODUCTION_WF" "X-Admin-Key"

  printf '[deploy-hardening] PASS\n'
}

main "$@"
