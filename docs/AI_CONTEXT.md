# Wuxia Steps AI Context

This document is the fastest context handoff for AI tools operating on this repository.

## Project Summary

Wuxia Steps is a deterministic cultivation sect simulator.

Core loop:
- activity ingestion generates Momentum
- Momentum is the primary daily percentage-based sect resource
- agents run deterministic decisions
- events are persisted to canonical event history
- AI generates narrative surfaces from committed facts

Hard rule:
- AI is for storytelling only and must never decide gameplay outcomes.

Legacy note:
- Qi is retained only as a deprecated compatibility layer for older state and historical interfaces.
- the active runtime, API contract, and documentation should treat Momentum as the canonical resource
- culture packs remain presentation-only and do not alter rules or resource semantics

## Current Runtime Architecture

- API framework: FastAPI (async)
- Data: PostgreSQL + SQLAlchemy async
- Migrations: Alembic (forward-only policy)
- Event sourcing: append-only `world_events`
- Outbox: retry/dead-letter workflow in `event_outbox`
- Storytelling: Azure OpenAI behind infrastructure boundary
- Specialization layer: sect identity biases event generation, relationship pressure, memory emphasis, story-chain cadence, and chronicle tone without adding new mechanics
- Hosting target: Azure Container Apps only

## Security Model

- Access token + refresh token family model
- Refresh rotation with reuse detection
- Principal ownership checks for sect and agent mutations
- Server-side access-token validation checks:
  - active user status
  - non-revoked token family/session
  - player-account linkage consistency
- Public read endpoints are tenant-scoped to authenticated principal ownership

## Key API Surfaces

Public and v1 routers both exist, with `/api/v1` as canonical.

Implemented high-value routes:
- auth: `/api/v1/auth/register|login|refresh|logout`
- simulation: `/api/v1/simulation/daily/enqueue`
- simulation finalization: `/api/v1/simulation/daily/runs/{run_id}/finalize`
- completion processor: `/api/v1/simulation/daily/completions/process`
- relationship interactions: `/api/v1/relationships/interactions`
- admin replay/outbox/metrics:
  - `/api/v1/admin/events/replay`
  - `/api/v1/admin/events/outbox/health`
  - `/api/v1/admin/events/outbox/dead-letter/{outbox_id}/requeue`
  - `/api/v1/admin/events/metrics/daily`

## Critical Files by Concern

API and DI:
- `src/wuxia/main.py`
- `src/wuxia/api/public.py`
- `src/wuxia/api/v1/router.py`
- `src/wuxia/api/dependencies.py`

Auth:
- `src/wuxia/api/v1/auth.py`
- `src/wuxia/application/auth_service.py`
- `src/wuxia/core/security.py`

Simulation and narrative:
- `src/wuxia/application/simulation_service.py`
- `src/wuxia/application/chronicle_pipeline.py`
- `src/wuxia/application/chronicle_service.py`
- `src/wuxia/application/relationship_service.py`
- `src/wuxia/domain/agents/memory_rules.py`
- `src/wuxia/domain/agents/memory_hooks.py`
- `src/wuxia/domain/events/story_chain_rules.py`
- `src/wuxia/infrastructure/database/orm/story_event_chains.py`

Event store and outbox:
- `src/wuxia/infrastructure/event_sourcing/postgres_event_store.py`
- `src/wuxia/infrastructure/event_sourcing/outbox.py`
- `src/wuxia/infrastructure/database/orm/world_events.py`

Migrations:
- `alembic/script.py.mako`
- `scripts/check_forward_only.py`
- `alembic/versions/2026_09_02_0001_auth_and_simulation_pipeline.py`
- `alembic/versions/2026_09_02_0002_event_store_hardening.py`
- `alembic/versions/2026_09_02_0003_daily_chronicles_and_journals.py`
- `alembic/versions/2026_09_02_0004_relationship_story_opportunities.py`
- `alembic/versions/2026_09_02_0005_memory_engine_fields.py`
- `alembic/versions/2026_09_02_0006_story_chain_engine.py`

Deployment:
- `infra/docker/Dockerfile`
- `.github/workflows/ci.yml`
- `.github/workflows/deploy-staging.yml`
- `.github/workflows/deploy-production.yml`
- `docs/deployment/azure-container-apps-runbook.md`
- `scripts/staging_dry_run.sh`

## Environment and Constraints

Required app config keys:
- `SECRET_KEY`
- `ADMIN_API_KEY`
- `DATABASE_URL`
- `JWT_ACCESS_TTL_MINUTES`
- `JWT_REFRESH_TTL_DAYS`
- `AZURE_OPENAI_ENDPOINT`
- `AZURE_OPENAI_API_KEY`
- `AZURE_OPENAI_DEPLOYMENT`
- `AZURE_OPENAI_API_VERSION` (optional default exists)

Known local constraints in this workspace history:
- Docker availability may vary by environment
- local Postgres may be absent
- Azure CLI may be absent (`az` not installed)

Local Postgres URL/test setup runbook:
- `docs/deployment/postgres-integration-testing.md`

## AI Agent and Skill Guidance

Use the repo-local assistant instructions and agent definitions to keep AI work aligned with the project’s architecture and safety boundaries.

Primary guidance files:
- `.github/copilot-instructions.md`
- `.github/agents/wuxia-ops.agent.md`
- `.github/agents/sect-specialization.agent.md`
- `.github/skills/sect-specialization/SKILL.md`
- `.github/agents/causal-audit.agent.md`
- `.github/agents/simulation-reviewer.agent.md`
- `.github/skills/simulation-reviewer/SKILL.md`

These files are intended to:
- keep changes scoped to deterministic game logic and durable persistence
- prefer verification via repository tests and migration checks before completion claims
- avoid broad, speculative changes during local debugging
- keep Azure deployment work and local Postgres verification in separate but linked runbooks
- keep sect specialization as an identity and narrative filter rather than a new game loop
- enforce Momentum-first wording while treating Qi as deprecated compatibility-only language unless historical continuity requires it
- require causal audits and review gates before finalizing chronicle output or narrative summaries

## Test Entry Points

Focused regression:
```bash
SECRET_KEY=test \
DATABASE_URL=postgresql+asyncpg://wuxia:wuxia@localhost/wuxia \
AZURE_OPENAI_ENDPOINT=https://example.openai.azure.com \
AZURE_OPENAI_API_KEY=test \
AZURE_OPENAI_DEPLOYMENT=test \
.venv/bin/python -m pytest \
tests/unit/application/test_metrics_service.py \
tests/unit/application/test_chronicle_pipeline.py \
tests/unit/domain/test_event_sourcing.py -q
```

Security regressions:
```bash
SECRET_KEY=test \
DATABASE_URL=postgresql+asyncpg://wuxia:wuxia@localhost/wuxia \
AZURE_OPENAI_ENDPOINT=https://example.openai.azure.com \
AZURE_OPENAI_API_KEY=test \
AZURE_OPENAI_DEPLOYMENT=test \
.venv/bin/python -m pytest \
tests/unit/api/test_public_tenant_isolation.py \
tests/unit/application/test_auth_service_token_rejection.py -q
```

Postgres integration verification:
```bash
POSTGRES_INTEGRATION_URL=postgresql+asyncpg://wuxia:wuxia@localhost/wuxia \
SECRET_KEY=test \
DATABASE_URL=postgresql+asyncpg://wuxia:wuxia@localhost/wuxia \
AZURE_OPENAI_ENDPOINT=https://example.openai.azure.com \
AZURE_OPENAI_API_KEY=test \
AZURE_OPENAI_DEPLOYMENT=test \
.venv/bin/python -m pytest tests/integration/test_relationship_system_postgres.py -q
```

## Operational Verification

Staging dry-run helper:
```bash
./scripts/staging_dry_run.sh
```

Local simulation scheduler mode:
- `SIMULATION_SCHEDULER_MODE=legacy` keeps the in-process scheduler behavior
- `SIMULATION_SCHEDULER_MODE=job` switches to the durable job-backed path

Use the scheduler mode for local verification and deployment parity checks, and keep the legacy path as a rollback fallback while the job-based execution is being validated.

Checks performed by the script:
- Azure login
- migration job execution status
- secretref wiring in staging app env
- deploy workflow hardening patterns

## How AI Tools Should Work Safely Here

1. Preserve deterministic gameplay boundaries.
2. Keep AI logic inside storytelling surfaces only.
3. Prefer forward-only migrations; do not mutate old revisions.
4. Avoid broad unscoped read queries; preserve tenant ownership checks.
5. Keep migration execution separate from API container startup.
