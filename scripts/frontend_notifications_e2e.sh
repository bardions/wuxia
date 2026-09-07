#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FRONTEND_DIR="$ROOT_DIR/frontend"

cd "$FRONTEND_DIR"

if [[ -f .nvmrc ]]; then
  export NVM_DIR="${NVM_DIR:-$HOME/.nvm}"
  if [[ -s "$NVM_DIR/nvm.sh" ]]; then
    . "$NVM_DIR/nvm.sh"
    nvm use >/dev/null
  fi
fi

if ! command -v node >/dev/null 2>&1; then
  echo "[frontend-notifications-e2e] ERROR: node is not available. Install Node or configure nvm." >&2
  exit 1
fi

if ! command -v npm >/dev/null 2>&1; then
  echo "[frontend-notifications-e2e] ERROR: npm is not available." >&2
  exit 1
fi

npm run test:e2e:notifications
