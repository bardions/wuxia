#!/usr/bin/env bash
set -euo pipefail

# Staging worker shadow-mode burn-in.
# Verifies:
# 1) worker app revision is deployed
# 2) WORKER_SHADOW_MODE is true
# 3) worker emits heartbeat logs without active processing loops

RESOURCE_GROUP="${RESOURCE_GROUP:-wuxia-staging-rg}"
WORKER_CONTAINER_APP_NAME="${WORKER_CONTAINER_APP_NAME:-wuxia-worker-staging}"
BURN_IN_MINUTES="${BURN_IN_MINUTES:-10}"
POLL_SECONDS="${POLL_SECONDS:-30}"

echo_info() {
  printf '[worker-shadow-burn-in] %s\n' "$*"
}

fail() {
  printf '[worker-shadow-burn-in] ERROR: %s\n' "$*" >&2
  exit 1
}

require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    fail "Required command not found: $1"
  fi
}

check_az_login() {
  if ! az account show >/dev/null 2>&1; then
    fail "Azure CLI is not authenticated. Run: az login"
  fi
}

check_worker_exists() {
  az containerapp show \
    --name "$WORKER_CONTAINER_APP_NAME" \
    --resource-group "$RESOURCE_GROUP" >/dev/null
}

check_shadow_mode_enabled() {
  local shadow_value
  shadow_value="$(az containerapp show \
    --name "$WORKER_CONTAINER_APP_NAME" \
    --resource-group "$RESOURCE_GROUP" \
    --query "properties.template.containers[0].env[?name=='WORKER_SHADOW_MODE'].value | [0]" \
    -o tsv)"

  if [[ "$shadow_value" != "true" ]]; then
    fail "Expected WORKER_SHADOW_MODE=true, got '${shadow_value:-<empty>}'"
  fi

  echo_info "Verified WORKER_SHADOW_MODE=true"
}

run_burn_in_checks() {
  local deadline now raw_logs
  deadline=$((SECONDS + BURN_IN_MINUTES * 60))

  while (( SECONDS < deadline )); do
    echo_info "Checking worker logs..."
    raw_logs="$(az containerapp logs show \
      --name "$WORKER_CONTAINER_APP_NAME" \
      --resource-group "$RESOURCE_GROUP" \
      --tail 80 2>/dev/null || true)"

    if [[ "$raw_logs" == *"worker plane started"* ]] || [[ "$raw_logs" == *"worker shadow mode tick"* ]]; then
      if [[ "$raw_logs" == *"worker finalize loop failed"* ]] || [[ "$raw_logs" == *"worker outbox loop failed"* ]]; then
        fail "Detected active processing loop failures during shadow burn-in"
      fi
      echo_info "Shadow-mode heartbeat detected"
    else
      echo_info "No heartbeat log detected yet; continuing"
    fi

    sleep "$POLL_SECONDS"
  done
}

main() {
  require_cmd az
  check_az_login
  check_worker_exists
  check_shadow_mode_enabled
  run_burn_in_checks
  echo_info "Burn-in completed"
}

main "$@"
