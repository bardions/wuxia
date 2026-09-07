#!/usr/bin/env bash
set -euo pipefail

# Staging dry-run verification for Chronicles of the Unknown on Azure Container Apps.
# Verifies:
# 1) Azure CLI is installed and authenticated
# 2) staging migration job can be started and reaches Succeeded
# 3) staging app env vars are wired to expected secret refs
# 4) deploy workflows still contain required secretref hardening patterns

RESOURCE_GROUP="${RESOURCE_GROUP:-wuxia-staging-rg}"
MIGRATION_JOB_NAME="${MIGRATION_JOB_NAME:-wuxia-migrate-staging}"
CONTAINER_APP_NAME="${CONTAINER_APP_NAME:-wuxia-api-staging}"
TIMEOUT_SECONDS="${TIMEOUT_SECONDS:-900}"
POLL_SECONDS="${POLL_SECONDS:-10}"

WORKFLOW_STAGING=".github/workflows/deploy-staging.yml"
WORKFLOW_PRODUCTION=".github/workflows/deploy-production.yml"

log() {
  printf '[staging-dry-run] %s\n' "$*"
}

fail() {
  printf '[staging-dry-run] ERROR: %s\n' "$*" >&2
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

check_resource_exists() {
  local kind="$1"
  local name="$2"

  if [[ "$kind" == "job" ]]; then
    az containerapp job show --name "$name" --resource-group "$RESOURCE_GROUP" >/dev/null
    return
  fi

  if [[ "$kind" == "app" ]]; then
    az containerapp show --name "$name" --resource-group "$RESOURCE_GROUP" >/dev/null
    return
  fi

  fail "Unknown resource kind: $kind"
}

start_and_wait_migration_job() {
  local exec_name
  local deadline
  local status

  log "Starting migration job: $MIGRATION_JOB_NAME"
  exec_name="$(az containerapp job start \
    --name "$MIGRATION_JOB_NAME" \
    --resource-group "$RESOURCE_GROUP" \
    --query name -o tsv)"

  if [[ -z "$exec_name" ]]; then
    fail "Could not read migration execution name"
  fi

  log "Execution started: $exec_name"
  deadline=$((SECONDS + TIMEOUT_SECONDS))

  while (( SECONDS < deadline )); do
    status="$(az containerapp job execution show \
      --name "$exec_name" \
      --job-name "$MIGRATION_JOB_NAME" \
      --resource-group "$RESOURCE_GROUP" \
      --query properties.status -o tsv)"

    log "Migration status: $status"

    case "$status" in
      Succeeded)
        log "Migration execution succeeded"
        return
        ;;
      Failed|Canceled)
        fail "Migration execution ended with status: $status"
        ;;
    esac

    sleep "$POLL_SECONDS"
  done

  fail "Timed out waiting for migration execution after ${TIMEOUT_SECONDS}s"
}

check_env_secretref() {
  local env_name="$1"
  local expected_secret_name="$2"
  local expected_value="secretref:${expected_secret_name}"
  local value
  local secret_ref

  value="$(az containerapp show \
    --name "$CONTAINER_APP_NAME" \
    --resource-group "$RESOURCE_GROUP" \
    --query "properties.template.containers[0].env[?name=='${env_name}'].value | [0]" -o tsv || true)"

  secret_ref="$(az containerapp show \
    --name "$CONTAINER_APP_NAME" \
    --resource-group "$RESOURCE_GROUP" \
    --query "properties.template.containers[0].env[?name=='${env_name}'].secretRef | [0]" -o tsv || true)"

  if [[ "$value" == "$expected_value" ]] || [[ "$secret_ref" == "$expected_secret_name" ]]; then
    log "Verified env ${env_name} uses ${expected_secret_name}"
    return
  fi

  fail "Env ${env_name} is not wired to ${expected_secret_name}. Found value='${value:-<empty>}' secretRef='${secret_ref:-<empty>}'"
}

verify_workflow_hardening_patterns() {
  local wf="$1"

  [[ -f "$wf" ]] || fail "Workflow file not found: $wf"

  log "Validating workflow hardening patterns in $wf"

  grep -q "containerapp job secret set" "$wf" || fail "Missing job secret set command in $wf"
  grep -q "containerapp secret set" "$wf" || fail "Missing app secret set command in $wf"

  grep -q "DATABASE_URL=secretref:database-url" "$wf" || fail "Missing DATABASE_URL secretref in $wf"
  grep -q "SECRET_KEY=secretref:secret-key" "$wf" || fail "Missing SECRET_KEY secretref in $wf"
  grep -q "AZURE_OPENAI_API_KEY=secretref:aoai-api-key" "$wf" || fail "Missing AZURE_OPENAI_API_KEY secretref in $wf"

  if grep -Eq 'echo "(secret_key|database_url|aoai_api_key|admin_api_key)=' "$wf"; then
    fail "Potential secret echo pattern found in $wf"
  fi
}

main() {
  require_cmd az
  require_cmd grep

  check_az_login

  log "Checking staging resources in ${RESOURCE_GROUP}"
  check_resource_exists job "$MIGRATION_JOB_NAME"
  check_resource_exists app "$CONTAINER_APP_NAME"

  start_and_wait_migration_job

  log "Verifying app secretref wiring"
  check_env_secretref DATABASE_URL database-url
  check_env_secretref SECRET_KEY secret-key
  check_env_secretref AZURE_OPENAI_API_KEY aoai-api-key
  check_env_secretref ADMIN_API_KEY admin-api-key

  verify_workflow_hardening_patterns "$WORKFLOW_STAGING"
  verify_workflow_hardening_patterns "$WORKFLOW_PRODUCTION"

  log "Dry-run verification completed successfully"
}

main "$@"
