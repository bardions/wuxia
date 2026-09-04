#!/usr/bin/env bash
set -euo pipefail

# Azure CLI readiness preflight for local onboarding and CI.
# Verifies CLI availability, authentication context, containerapp extension,
# and optional subscription/resource-group targeting.

AZURE_SUBSCRIPTION_ID="${AZURE_SUBSCRIPTION_ID:-}"
AZURE_RESOURCE_GROUP="${AZURE_RESOURCE_GROUP:-}"
REQUIRE_CONTAINERAPP_EXTENSION=true

usage() {
  cat <<'EOF'
Usage: scripts/check_azure_prereqs.sh [options]

Checks Azure prerequisites needed for Wuxia deployment workflows.

Options:
  --subscription <id>      Azure subscription ID/name to activate
  --resource-group <name>  Validate resource group exists
  --skip-containerapp-ext  Skip containerapp extension install/upgrade check
  -h, --help               Show this help
EOF
}

log() {
  printf '[azure-prereqs] %s\n' "$*"
}

fail() {
  printf '[azure-prereqs] ERROR: %s\n' "$*" >&2
  exit 1
}

require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    fail "Required command not found: $1"
  fi
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --subscription)
      AZURE_SUBSCRIPTION_ID="$2"
      shift 2
      ;;
    --resource-group)
      AZURE_RESOURCE_GROUP="$2"
      shift 2
      ;;
    --skip-containerapp-ext)
      REQUIRE_CONTAINERAPP_EXTENSION=false
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      fail "Unknown option: $1"
      ;;
  esac
done

require_cmd az

if ! az version >/dev/null 2>&1; then
  fail "Azure CLI is installed but not runnable in this shell"
fi

if ! az account show >/dev/null 2>&1; then
  fail "Azure CLI is not authenticated. Run: az login"
fi

if [[ -n "$AZURE_SUBSCRIPTION_ID" ]]; then
  log "Setting active subscription"
  az account set --subscription "$AZURE_SUBSCRIPTION_ID"
fi

if [[ "$REQUIRE_CONTAINERAPP_EXTENSION" == true ]]; then
  if ! az extension show --name containerapp >/dev/null 2>&1; then
    log "Installing Azure Container Apps extension"
    az extension add --name containerapp --upgrade >/dev/null
  else
    log "Upgrading Azure Container Apps extension"
    az extension add --name containerapp --upgrade >/dev/null
  fi
fi

active_subscription_id="$(az account show --query id -o tsv)"
active_subscription_name="$(az account show --query name -o tsv)"
active_tenant_id="$(az account show --query tenantId -o tsv)"

log "AZURE_ACCOUNT_OK subscription=${active_subscription_name} (${active_subscription_id}) tenant=${active_tenant_id}"

if [[ -n "$AZURE_RESOURCE_GROUP" ]]; then
  if ! az group show --name "$AZURE_RESOURCE_GROUP" --query name -o tsv >/dev/null 2>&1; then
    fail "Azure resource group not found: $AZURE_RESOURCE_GROUP"
  fi
  log "AZURE_RG_OK resource_group=${AZURE_RESOURCE_GROUP}"
fi

log "PASS"