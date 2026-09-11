#!/usr/bin/env bash
# ==============================================================================
# Chronicles of the Unknown — One-Command Local Game Runner
# Runs PostgreSQL (Docker), FastAPI Backend (port 8000), Next.js Frontend (port 3000)
# ==============================================================================
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "=== [1/4] Ensuring Local PostgreSQL is Running ==="
(cd infra/docker && docker compose up -d db >/dev/null)

echo "=== [2/4] Applying Alembic Migrations & Seeding Local Cultivation Sect ==="
export APP_ENV=development
export DEBUG=false
export SECRET_KEY=test-secret-key-local
export ADMIN_API_KEY=test-admin-key
export DATABASE_URL="postgresql+asyncpg://wuxia:wuxia@localhost:5433/wuxia"
export AZURE_OPENAI_ENDPOINT="https://example.openai.azure.com"
export AZURE_OPENAI_API_KEY="test"
export AZURE_OPENAI_DEPLOYMENT="test"

.venv/bin/python scripts/seed_local_rich_sect.py

echo "=== [3/4] Finding Host IP for Smartphone Access ==="
HOST_IP=$(hostname -I 2>/dev/null | awk '{print $1}' || echo "127.0.0.1")
echo "Local Machine IP: $HOST_IP"
echo ""
echo "📱 To play on your smartphone:"
echo "   1. Connect your phone to the same Wi-Fi network."
echo "   2. Open your mobile browser and go to: http://$HOST_IP:3000"
echo "   3. Sign in with:"
echo "      Email:    local-test-20260911@example.com"
echo "      Password: TestPassword!123"
echo ""
echo "💻 Or play on your desktop browser at: http://localhost:3000"
echo "=============================================================================="

export FASTAPI_INTERNAL_URL="http://127.0.0.1:8000"
export NEXT_PUBLIC_API_URL="http://127.0.0.1:8000"
export NEXT_PUBLIC_DEMO_MODE=false

echo "Starting Backend on http://0.0.0.0:8000 and Frontend on http://0.0.0.0:3000..."
.venv/bin/python -m uvicorn wuxia.main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

(cd frontend && npm run dev -- --hostname 0.0.0.0 --port 3000) &
FRONTEND_PID=$!

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null || true" EXIT INT TERM
wait
