#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

RESOURCE_GROUP="${RESOURCE_GROUP:-wuxia-staging-rg}"
CONTAINER_APP_NAME="${CONTAINER_APP_NAME:-wuxia-api-staging}"
WORKER_CONTAINER_APP_NAME="${WORKER_CONTAINER_APP_NAME:-wuxia-worker-staging}"
KEY_VAULT_NAME="${KEY_VAULT_NAME:-wuxia-staging-kv}"
MIGRATION_JOB_NAME="${MIGRATION_JOB_NAME:-wuxia-migrate-staging}"
AUTO_REGISTER_PROVIDERS="${AUTO_REGISTER_PROVIDERS:-true}"

log() {
  printf '[staging-rehearsal-access] %s\n' "$*"
}

fail() {
  printf '[staging-rehearsal-access] ERROR: %s\n' "$*" >&2
  exit 1
}

require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    fail "Required command not found: $1"
  fi
}

check_login() {
  az account show >/dev/null 2>&1 || fail "Azure CLI is not authenticated. Run: az login"
}

ensure_provider() {
  local provider="$1"
  local state
  state="$(az provider show -n "$provider" --query registrationState -o tsv 2>/dev/null || true)"
  if [[ "$state" == "Registered" ]]; then
    log "Provider registered: $provider"
    return 0
  fi
  if [[ "$AUTO_REGISTER_PROVIDERS" != "true" ]]; then
    fail "Provider not registered: $provider"
  fi
  log "Registering provider: $provider"
  az provider register -n "$provider" --wait >/dev/null
  state="$(az provider show -n "$provider" --query registrationState -o tsv)"
  [[ "$state" == "Registered" ]] || fail "Provider registration failed: $provider"
}

resource_group_exists() {
  az group show --name "$RESOURCE_GROUP" --query name -o tsv >/dev/null 2>&1
}

container_app_exists() {
  local app_name="$1"
  az containerapp show --name "$app_name" --resource-group "$RESOURCE_GROUP" --query name -o tsv >/dev/null 2>&1
}

migration_job_exists() {
  az containerapp job show --name "$MIGRATION_JOB_NAME" --resource-group "$RESOURCE_GROUP" --query name -o tsv >/dev/null 2>&1
}

key_vault_exists() {
  az keyvault show --name "$KEY_VAULT_NAME" --query name -o tsv >/dev/null 2>&1
}

main() {
  require_cmd az
  check_login

  ensure_provider Microsoft.App
  ensure_provider Microsoft.KeyVault
  ensure_provider Microsoft.ContainerRegistry
  ensure_provider Microsoft.DBforPostgreSQL

  resource_group_exists || fail "Resource group not found in current subscription: $RESOURCE_GROUP"
  log "Found resource group: $RESOURCE_GROUP"

  container_app_exists "$CONTAINER_APP_NAME" || fail "API Container App not found: $CONTAINER_APP_NAME"
  log "Found API app: $CONTAINER_APP_NAME"

  container_app_exists "$WORKER_CONTAINER_APP_NAME" || fail "Worker Container App not found: $WORKER_CONTAINER_APP_NAME"
  log "Found worker app: $WORKER_CONTAINER_APP_NAME"

  migration_job_exists || fail "Migration job not found: $MIGRATION_JOB_NAME"
  log "Found migration job: $MIGRATION_JOB_NAME"

  key_vault_exists || fail "Key Vault not found or not accessible: $KEY_VAULT_NAME"
  log "Found Key Vault: $KEY_VAULT_NAME"

  log "PASS"
}

main "$@"
