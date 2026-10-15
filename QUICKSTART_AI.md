# QUICKSTART_AI

Single-file bootstrap for any AI tool or new contributor session.

## Use This First

Read this file before touching code. Then follow the exact sequence below.

## 1) Session Bootstrap Order

1. Read `docs/AI_CONTEXT.md`.
2. Read `docs/README.md`.
3. Read `.github/copilot-instructions.md`.
4. For AI, narrative, prompt, agent, or skill work, read `docs/ai/wuxia-ai-operating-contract.md`.
5. If task is worker/deploy related, read:
   - `docs/architecture/worker-execution-plane-closed-alpha.md`
   - `docs/deployment/azure-container-apps-runbook.md`
6. If task is sect identity or evolution related, read:
  - `docs/architecture/emergent-sect-identity.md`
  - one owning implementation file chosen by path-scoped search
  - for evidence-ledger or history-interpretation changes, use `.github/skills/sect-evolution/SKILL.md` and `src/wuxia/domain/sect/evidence.py` as the domain guidance and owning implementation
  - for historical-site, ruin, discovery, or expedition architecture, also read `docs/architecture/historical-sites-discoveries-and-expeditions.md`; expeditions must not create sites, and the current ruins resolver is not production-wired
  - for mobile/PWA site or expedition UX, also read `docs/architecture/frontend-alpha.md` and `docs/architecture/frontend-backend-integration-handoff.md`; offline behavior is read-only and private evidence must not be cached
7. If task is release-scope related, read:
   - `docs/package/18_CLOSED_ALPHA_EXECUTION_PLAN.md`
8. If task is product/roadmap/balance related, read:
  - `docs/package/22_LIVING_REALM_ROADMAP.md`
  - `docs/package/23_MOMENTUM_SESSION_RETENTION_VISION.md`

Token-efficiency default:
- do not read more than one additional task file until search evidence points to it
- use `docs/ai/token-usage-playbook.md` as the default execution style
- for sect identity work, start from `src/wuxia/application/sect_evolution_service.py` or `src/wuxia/domain/sect/models.py`, not broad repo scans
- if a task needs strict context budgeting, targeted debugging, or concise cross-tool handoffs, use the `token-sentry-wuxia` agent or skill path
- for Alpha frontend work, use `docs/architecture/frontend-alpha.md` and the `frontend/` app as the owning surface
- for Alpha auth UX work, use `docs/architecture/frontend-auth-ux.md` and `frontend/components/auth/` as the owning surface
- for Dashboard or Chronicle UX work, use `docs/architecture/frontend-dashboard-chronicle-ux.md` and `frontend/components/dashboard/` as the owning surface
- for Agent Profile UX work, use `docs/architecture/frontend-agent-profile-ux.md` and `frontend/components/agents/` as the owning surface
- for Relationships or Gossip UX work, use `docs/architecture/frontend-social-ux.md` and `frontend/components/social/` as the owning surface
- for Sect Evolution UI work, use `docs/architecture/frontend-sect-evolution-ux.md` and `frontend/components/sect-evolution/` as the owning surface
- for Daily Decisions UI work, use `docs/architecture/frontend-daily-decisions-ux.md` and `frontend/components/decisions/` as the owning surface
- for frontend-backend connection work, use `docs/architecture/frontend-backend-integration-handoff.md` before changing adapters, auth, mutations, or API paths
- for auth reliability or Notifications work, use `docs/architecture/frontend-backend-integration-handoff.md`, then `frontend/app/api/backend/`, `frontend/app/notifications/`, and `frontend/components/notifications/`
- for frontend data hooks, use `frontend/lib/query-keys.ts` and `frontend/lib/hooks.ts`; do not add inline query keys for new screens

Action timing is server-authoritative. Use the sect-action lifecycle projection for expected return
times; do not derive ETAs in React. Person-targeted founding actions must emit a canonical event
before the UI presents a consequence. Refresh canonical events and chronicles through the existing
query-key architecture rather than creating client-only story state.

Longer actions must reserve a stable future event identity and materialize that event through the
worker at the return boundary. Never resolve a delayed action by changing status alone; the event
must exist before the lifecycle becomes resolved.

For Founding Era onboarding and early-game timing, use the frontend architecture and dashboard
chronicle UX documents as the owning product contract. The first action is person-targeted and
immediate in the player experience: send `target_agent_id`, validate it server-side, and render
only the persisted event consequence. Do not expose hidden DNA, simulation terminology, or client
calculated progression values.

## 2) Hard Constraints (Do Not Violate)

- Keep gameplay deterministic.
- AI is storytelling-only, never gameplay authority.
- PostgreSQL is source of truth.
- Azure Container Apps only.
- No Kubernetes, Service Bus, RabbitMQ, or unnecessary infrastructure.
- Keep migrations forward-only.
- Preserve auth ownership checks on write paths.

## 3) Current Worker Plane State

- Dedicated worker runtime exists:
  - `src/wuxia/application/worker_plane.py`
  - `src/wuxia/worker.py`
- Worker entrypoint command: `wuxia-worker`
- Staging workflow deploys worker in shadow mode by default:
  - `WORKER_SHADOW_MODE=true`
- Production workflow deploys worker in active mode:
  - `WORKER_SHADOW_MODE=false`
- Staging burn-in script:
  - `scripts/staging_worker_shadow_burn_in.sh`

## 4) Mandatory First Commands

```bash
git status --short
.venv/bin/alembic heads
```

For live deployment drift or production readiness checks, validate the exact Azure sync path before claiming success:

```bash
az keyvault secret show --vault-name wuxia-prod-kv --name DB-URL --query value -o tsv
az containerapp secret list -g wuxia-prod-northeurope-rg --name wuxia-api-prod -o table
az containerapp job start --name wuxia-migrate-prod --resource-group wuxia-prod-northeurope-rg
curl -sS https://$(az containerapp show -g wuxia-prod-northeurope-rg --name wuxia-api-prod --query properties.configuration.ingress.fqdn -o tsv)/readyz
```

If the task touches staging/production deployment or Azure validation, run:

```bash
./scripts/setup_dev.sh --with-azure
```

If deployment commands require an explicit region, use the real location of the target resource group. Do not assume `eastus` if the environment has been created in another region.

```bash
az group show --name wuxia-staging-rg --query location -o tsv
```

If staging is operating in North Europe, export:

```bash
export LOCATION=northeurope
```

If Container App create or update fails with ACR `UNAUTHORIZED`, bind registry access to managed identity before retrying revisions:

```bash
export ACR_NAME=wuxiaplatformacr
export ACR_ID=$(az acr show --name "$ACR_NAME" --query id -o tsv)
export ACR_LOGIN_SERVER=$(az acr show --name "$ACR_NAME" --query loginServer -o tsv)
```

Then set `az containerapp registry set --identity system` for API and worker and assign the `AcrPull` role to each Container App principal.

Then run one focused test suite for the area you changed.

## 5) Worker-Plane Safety Rules

- Use transactional row claims with `FOR UPDATE SKIP LOCKED`.
- Use advisory locks only for singleton sweep guards.
- Persist retry diagnostics: `last_error`, `retry_count`, `dead_lettered_at`.
- Ensure idempotent replay: no duplicate canonical events for same deterministic identity.

## 6) Staging Shadow Burn-In

Run on a machine with Azure CLI and access:

```bash
RESOURCE_GROUP=wuxia-staging-rg \
WORKER_CONTAINER_APP_NAME=wuxia-worker-staging \
BURN_IN_MINUTES=10 \
POLL_SECONDS=30 \
./scripts/staging_worker_shadow_burn_in.sh
```

## 6.1) CI Replay Gate Activation

Dedicated CI replay/idempotency gate job is mandatory on pull requests and pushes for protected branches (`main`, `release`, `production`).

The workflow provisions an internal PostgreSQL service for this gate; no external integration secret is required for CI execution.

Workflow file:

- `.github/workflows/ci.yml` (`Replay Idempotency Gate` job)

## 6.2) Rehearsal proof workflow

The operational proof flow used for live and staging throughput validation is handled through operational scripts and the `wuxia-ops` agent:

- agent: `.github/agents/wuxia-ops.agent.md`
- skill: `.github/skills/wuxia-ops/SKILL.md`
- live runner: `scripts/staging_alpha_rehearsal_report.sh`
- summary renderer: `scripts/render_alpha_rehearsal_report.py`

Required auth inputs for that workflow:

```bash
export ACCESS_TOKEN="<bearer access token from /api/v1/auth/login or /api/v1/auth/refresh>"
export REFRESH_TOKEN="<refresh token from the same auth flow>"
export ADMIN_API_KEY="$(az keyvault secret show --vault-name <staging-kv> --name ADMIN-API-KEY --query value -o tsv)"
export METRIC_DATE="$(date -u +%F)"
```

Use the same workflow after any production or worker fix. The next deployment gate is to validate the story-chain timezone patch, re-enable the worker, and rerun the rehearsal report until the dashboard shows real throughput and no blocking operational alerts.

## 7) Handoff Format (Required)

Every completion note or PR handoff must include:

- Goal and scope
- Files changed
- Migration delta and head
- Verification commands and results
- Risks and no-go triggers
- Single next action

Token rule:
- handoff must be delta-only and must not restate unchanged repository context

Reference: `CONTRIBUTING_AI.md`.

Alpha frontend handoff:
- frontend source: `frontend/`
- frontend architecture and design system: `docs/architecture/frontend-alpha.md`
- frontend checks: `npm run typecheck` and `npm run build` from `frontend/`

## 8) Prompt Template For Any AI Tool

Use this starter prompt:

"Read QUICKSTART_AI.md first, then follow its bootstrap order and constraints. Before coding, report scope, touched files, and focused verification plan. After coding, report migration head, test results, risks, and one next action."
