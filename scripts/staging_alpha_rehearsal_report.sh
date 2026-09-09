#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

VENV_PY="${VENV_PY:-$ROOT_DIR/.venv/bin/python}"
RESOURCE_GROUP="${RESOURCE_GROUP:-wuxia-staging-rg}"
CONTAINER_APP_NAME="${CONTAINER_APP_NAME:-wuxia-api-staging}"
WORKER_CONTAINER_APP_NAME="${WORKER_CONTAINER_APP_NAME:-wuxia-worker-staging}"
KEY_VAULT_NAME="${KEY_VAULT_NAME:-wuxia-staging-kv}"
ADMIN_API_KEY_SECRET_NAME="${ADMIN_API_KEY_SECRET_NAME:-ADMIN-API-KEY}"
TARGET_USER_RANGE="${TARGET_USER_RANGE:-50-100}"
METRIC_DATE="${METRIC_DATE:-$(date -u +%F)}"
DURATION_MINUTES="${DURATION_MINUTES:-15}"
POLL_SECONDS="${POLL_SECONDS:-30}"
REPORT_DIR="${REPORT_DIR:-$ROOT_DIR/artifacts/rehearsal-reports}"
REPORT_ENVIRONMENT="${REPORT_ENVIRONMENT:-staging}"
OUTBOX_LAG_SECONDS="${OUTBOX_LAG_SECONDS:-120}"
OUTBOX_FAILED_MESSAGES="${OUTBOX_FAILED_MESSAGES:-10}"
OUTBOX_DEAD_LETTER_MESSAGES="${OUTBOX_DEAD_LETTER_MESSAGES:-0}"
MAX_CHRONICLE_FAILURE_RATE="${MAX_CHRONICLE_FAILURE_RATE:-0.10}"
MAX_CHRONICLE_LATENCY_SECONDS="${MAX_CHRONICLE_LATENCY_SECONDS:-900}"
MAX_CHRONICLE_P95_LATENCY_SECONDS="${MAX_CHRONICLE_P95_LATENCY_SECONDS:-1200}"
MAX_SIMULATION_FAILURES="${MAX_SIMULATION_FAILURES:-0}"
MIN_CHRONICLE_OPEN_RATE="${MIN_CHRONICLE_OPEN_RATE:-0}"
MIN_NOTIFICATION_INTERACTION_RATE="${MIN_NOTIFICATION_INTERACTION_RATE:-0}"
MIN_DAILY_RETURN_RATE="${MIN_DAILY_RETURN_RATE:-0}"
ACCESS_TOKEN="${ACCESS_TOKEN:-}"
REFRESH_TOKEN="${REFRESH_TOKEN:-}"
OPERATOR_EMAIL="${OPERATOR_EMAIL:-}"
OPERATOR_PASSWORD="${OPERATOR_PASSWORD:-}"

log() {
  printf '[alpha-rehearsal] %s\n' "$*"
}

fail() {
  printf '[alpha-rehearsal] ERROR: %s\n' "$*" >&2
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

ensure_python() {
  if [[ -x "$VENV_PY" ]]; then
    return 0
  fi
  if command -v python3 >/dev/null 2>&1; then
    VENV_PY="$(command -v python3)"
    return 0
  fi
  if command -v python >/dev/null 2>&1; then
    VENV_PY="$(command -v python)"
    return 0
  fi
  fail "Python executable not found (.venv/bin/python, python3, python)"
}

container_env_value() {
  local app_name="$1"
  local env_name="$2"
  az containerapp show \
    --name "$app_name" \
    --resource-group "$RESOURCE_GROUP" \
    --query "properties.template.containers[0].env[?name=='${env_name}'].value | [0]" \
    -o tsv
}

verify_runtime_contract() {
  local api_mode worker_mode shadow_mode
  api_mode="$(container_env_value "$CONTAINER_APP_NAME" "SIMULATION_SCHEDULER_MODE")"
  worker_mode="$(container_env_value "$WORKER_CONTAINER_APP_NAME" "SIMULATION_SCHEDULER_MODE")"
  shadow_mode="$(container_env_value "$WORKER_CONTAINER_APP_NAME" "WORKER_SHADOW_MODE")"

  if [[ "$api_mode" != "job" ]]; then
    fail "Expected API SIMULATION_SCHEDULER_MODE=job, got '${api_mode:-<empty>}'"
  fi
  if [[ "$worker_mode" != "job" ]]; then
    fail "Expected worker SIMULATION_SCHEDULER_MODE=job, got '${worker_mode:-<empty>}'"
  fi
  if [[ "$shadow_mode" != "false" ]]; then
    fail "Expected WORKER_SHADOW_MODE=false for active rehearsal, got '${shadow_mode:-<empty>}'"
  fi

  log "Verified API/worker scheduler mode=job and worker shadow mode=false"
}

http_status() {
  local url="$1"
  shift
  curl -sS -o /tmp/alpha-rehearsal-body.$$ -w "%{http_code}" "$@" "$url"
}

read_response_body() {
  cat /tmp/alpha-rehearsal-body.$$
}

resolve_fqdn() {
  az containerapp show \
    --name "$CONTAINER_APP_NAME" \
    --resource-group "$RESOURCE_GROUP" \
    --query properties.configuration.ingress.fqdn -o tsv
}

resolve_admin_api_key() {
  az keyvault secret show \
    --vault-name "$KEY_VAULT_NAME" \
    --name "$ADMIN_API_KEY_SECRET_NAME" \
    --query value -o tsv
}

extract_token_field() {
  local response_json="$1"
  local field_name="$2"
  RESPONSE_JSON="$response_json" TOKEN_FIELD_NAME="$field_name" "$VENV_PY" - <<'PY'
import json
import os

payload = json.loads(os.environ["RESPONSE_JSON"])
value = payload.get(os.environ["TOKEN_FIELD_NAME"], "")
print(value if isinstance(value, str) else "")
PY
}

refresh_access_token() {
  if [[ -z "$REFRESH_TOKEN" ]]; then
    fail "Access token expired and REFRESH_TOKEN is not set"
  fi

  local refresh_url refresh_status body
  refresh_url="https://$FQDN/api/v1/auth/refresh"
  refresh_status="$(http_status "$refresh_url" \
    -H "content-type: application/json" \
    --data "{\"refresh_token\":\"$REFRESH_TOKEN\"}")"
  body="$(read_response_body)"

  if [[ "$refresh_status" != "200" ]]; then
    fail "Token refresh failed with status $refresh_status: $body"
  fi

  ACCESS_TOKEN="$(extract_token_field "$body" "access_token")"
  REFRESH_TOKEN="$(extract_token_field "$body" "refresh_token")"
  if [[ -z "$ACCESS_TOKEN" || -z "$REFRESH_TOKEN" ]]; then
    fail "Token refresh succeeded but access_token or refresh_token was empty"
  fi

  log "Refreshed access token after authentication expiry"
}

login_operator() {
  if [[ -n "$ACCESS_TOKEN" ]]; then
    return 0
  fi
  if [[ -z "$OPERATOR_EMAIL" || -z "$OPERATOR_PASSWORD" ]]; then
    fail "Provide ACCESS_TOKEN or both OPERATOR_EMAIL and OPERATOR_PASSWORD"
  fi

  local login_url login_status body
  login_url="https://$FQDN/api/v1/auth/login"
  login_status="$(http_status "$login_url" \
    -H "content-type: application/json" \
    --data "{\"email\":\"$OPERATOR_EMAIL\",\"password\":\"$OPERATOR_PASSWORD\"}")"
  body="$(read_response_body)"

  if [[ "$login_status" != "200" ]]; then
    fail "Operator login failed with status $login_status: $body"
  fi

  ACCESS_TOKEN="$(extract_token_field "$body" "access_token")"
  REFRESH_TOKEN="$(extract_token_field "$body" "refresh_token")"

  if [[ -z "$ACCESS_TOKEN" || -z "$REFRESH_TOKEN" ]]; then
    fail "Operator login succeeded but access token or refresh token was empty"
  fi

  log "Operator login succeeded"
}

require_ready() {
  local ready_url ready_status
  ready_url="https://$FQDN/readyz"
  ready_status="$(http_status "$ready_url")"
  if [[ "$ready_status" != "200" ]]; then
    fail "readyz failed before rehearsal start with status $ready_status: $(read_response_body)"
  fi
  log "Verified /readyz before rehearsal start"
}

sample_dashboard() {
  local dashboard_url dashboard_status dashboard_body ready_status ready_body sampled_at
  dashboard_url="https://$FQDN/api/v1/admin/events/metrics/operational-dashboard?metric_date=$METRIC_DATE&outbox_lag_seconds=$OUTBOX_LAG_SECONDS&outbox_failed_messages=$OUTBOX_FAILED_MESSAGES&outbox_dead_letter_messages=$OUTBOX_DEAD_LETTER_MESSAGES&max_chronicle_failure_rate=$MAX_CHRONICLE_FAILURE_RATE&max_chronicle_latency_seconds=$MAX_CHRONICLE_LATENCY_SECONDS&min_chronicle_open_rate=$MIN_CHRONICLE_OPEN_RATE&min_notification_interaction_rate=$MIN_NOTIFICATION_INTERACTION_RATE&min_daily_return_rate=$MIN_DAILY_RETURN_RATE"
  dashboard_status="$(http_status "$dashboard_url" \
    -H "Authorization: Bearer $ACCESS_TOKEN" \
    -H "X-Admin-Key: $ADMIN_API_KEY")"
  dashboard_body="$(read_response_body)"
  if [[ "$dashboard_status" == "401" ]]; then
    refresh_access_token
    dashboard_status="$(http_status "$dashboard_url" \
      -H "Authorization: Bearer $ACCESS_TOKEN" \
      -H "X-Admin-Key: $ADMIN_API_KEY")"
    dashboard_body="$(read_response_body)"
  fi
  if [[ "$dashboard_status" != "200" ]]; then
    fail "Operational dashboard request failed with status $dashboard_status: $dashboard_body"
  fi

  ready_status="$(http_status "https://$FQDN/readyz")"
  ready_body="$(read_response_body)"
  sampled_at="$(date -u +%FT%TZ)"

  SAMPLE_TIMESTAMP="$sampled_at" \
  SAMPLE_READY_STATUS="$ready_status" \
  SAMPLE_READY_BODY="$ready_body" \
  SAMPLE_DASHBOARD="$dashboard_body" \
  "$VENV_PY" - <<'PY' >> "$SAMPLES_FILE"
import json
import os
sample = {
    "sampled_at": os.environ["SAMPLE_TIMESTAMP"],
    "ready_status": int(os.environ["SAMPLE_READY_STATUS"]),
    "ready_body": json.loads(os.environ["SAMPLE_READY_BODY"]),
    "dashboard": json.loads(os.environ["SAMPLE_DASHBOARD"]),
}
print(json.dumps(sample, separators=(",", ":")))
PY
}

main() {
  require_cmd az
  require_cmd curl
  require_cmd mkdir
  ensure_python
  check_az_login

  FQDN="$(resolve_fqdn)"
  [[ -n "$FQDN" ]] || fail "Could not resolve API FQDN"
  ADMIN_API_KEY="$(resolve_admin_api_key)"
  [[ -n "$ADMIN_API_KEY" ]] || fail "Could not resolve admin API key from Key Vault"

  verify_runtime_contract
  login_operator
  require_ready

  mkdir -p "$REPORT_DIR"
  SAMPLES_FILE="$(mktemp "$REPORT_DIR/alpha-rehearsal-samples.XXXXXX.ndjson")"
  REPORT_FILE="$REPORT_DIR/alpha-rehearsal-report-${METRIC_DATE}-$(date -u +%H%M%S).md"

  local deadline
  deadline=$((SECONDS + DURATION_MINUTES * 60))
  while (( SECONDS < deadline )); do
    log "Collecting operational sample"
    sample_dashboard
    sleep "$POLL_SECONDS"
  done

  "$VENV_PY" ./scripts/render_alpha_rehearsal_report.py \
    --samples "$SAMPLES_FILE" \
    --report "$REPORT_FILE" \
    --environment "$REPORT_ENVIRONMENT" \
    --resource-group "$RESOURCE_GROUP" \
    --api-app "$CONTAINER_APP_NAME" \
    --worker-app "$WORKER_CONTAINER_APP_NAME" \
    --target-user-range "$TARGET_USER_RANGE" \
    --metric-date "$METRIC_DATE" \
    --duration-minutes "$DURATION_MINUTES" \
    --p95-threshold-seconds "$MAX_CHRONICLE_P95_LATENCY_SECONDS" \
    --max-simulation-failures "$MAX_SIMULATION_FAILURES"

  log "Report written: $REPORT_FILE"
  log "Raw samples written: $SAMPLES_FILE"
}

main "$@"
