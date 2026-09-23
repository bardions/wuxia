# CONTRIBUTING_AI

Compact contributor protocol for humans and AI agents.

## Source of truth

Start here before any implementation:
- QUICKSTART_AI.md
- docs/AI_CONTEXT.md
- docs/README.md
- .github/copilot-instructions.md
- docs/ai/wuxia-ai-operating-contract.md for AI, narrative, prompt, agent, or skill work

For go/no-go release checks and fast-start bootstrap details, use:
- docs/AI_CONTEXT.md (Release Readiness Checklist)
- docs/AI_CONTEXT.md (Contributor Fast-Start Pack)

For worker-plane and deployment continuation, use:
- docs/architecture/worker-execution-plane-closed-alpha.md
- docs/deployment/azure-container-apps-runbook.md
- docs/ai/token-usage-playbook.md

For minimal-context coding/debugging workflow, use:
- .github/agents/token-sentry-wuxia.agent.md
- .github/skills/token-sentry-wuxia/SKILL.md

Replay/idempotency gate in CI is mandatory for protected branches and uses an internal PostgreSQL service by default.
Use `POSTGRES_INTEGRATION_URL` only for local or ad hoc integration runs.

## Fast-start workflow

1. Read only the three source-of-truth files above plus one task-specific architecture doc.
2. Check workspace scope with: git status --short
3. Check schema head with: .venv/bin/alembic heads
4. Run one focused test command for the touched area.
5. Update docs immediately if behavior, API, migration, or workflow changed.

Task routing defaults:
- sect identity or evolution: read `docs/architecture/emergent-sect-identity.md` plus only the owning scorer/model file first
- replay or idempotency: start from the relevant integration test before widening to workflow or docs
- Alpha frontend: read `docs/architecture/frontend-alpha.md`, then work inside `frontend/`
- Alpha authentication UX: read `docs/architecture/frontend-auth-ux.md`, then work inside `frontend/components/auth/` and `frontend/app/api/auth/`
- Dashboard or Chronicle UX: read `docs/architecture/frontend-dashboard-chronicle-ux.md`, then work inside `frontend/components/dashboard/` and `frontend/app/chronicles/`
- Agent Profile UX: read `docs/architecture/frontend-agent-profile-ux.md`, then work inside `frontend/components/agents/` and `frontend/app/agents/`
- Relationships or Gossip UX: read `docs/architecture/frontend-social-ux.md`, then work inside `frontend/components/social/`, `frontend/app/relationships/`, and `frontend/app/gossip/`
- Sect Evolution UI: read `docs/architecture/frontend-sect-evolution-ux.md` and `.github/skills/sect-evolution/SKILL.md`, then work inside `frontend/components/sect-evolution/` and `frontend/app/sect/evolution/`
- Daily Decisions UI: read `docs/architecture/frontend-daily-decisions-ux.md` and `.github/skills/economy-designer/SKILL.md`, then work inside `frontend/components/decisions/` and `frontend/app/decisions/`
- Frontend-backend integration: read `docs/architecture/frontend-backend-integration-handoff.md` before changing frontend adapters, authentication, action mutations, or endpoint paths
- Auth reliability and Notifications: read the integration handoff first; preserve the one-refresh-only BFF behavior and use `/api/backend` for browser mutations.
- Frontend hooks: use centralized query keys and domain hooks; do not duplicate `useQuery` key literals in page components.
- Frontend route changes: add or update a focused Playwright smoke test under `frontend/tests/e2e/` and keep demo-mode checks distinct from live API tests.

If the task includes deployment, staging dry-runs, or cloud checks, run:
- `./scripts/setup_dev.sh --with-azure --skip-migrations --skip-smoke-tests`

Frontend verification from `frontend/`:
- `npm run typecheck`
- `npm run build`

## Required PR handoff format

Use this exact format in PR descriptions, session handoffs, or agent completion notes.

Task Goal and Scope
- What was requested and what was intentionally out of scope.

Changes Made
- Files changed.
- Behavioral summary of each change.

Migrations
- Added: <revision ids> or None.
- Head after change: <alembic heads output>.

Verification
- Focused tests run.
- Result summary (pass/fail and counts).
- Any warnings observed.

Risk and Rollback
- Known risks.
- No-go triggers if relevant.
- Rollback or containment notes.

Next Contributor Step
- Single highest-priority next action.

## Token-efficiency rules

- Do not restate full project context in PR text; link to docs/AI_CONTEXT.md instead.
- Keep handoff to concrete deltas only (what changed, why, verification, risk).
- Reuse the required handoff format verbatim to avoid re-deriving context structure.
- Search before reading: use path-scoped search and open only evidence-bearing files.
- Expansion budget: add at most 3 files per investigation round unless a blocker requires escalation.
- Prefer the owning abstraction over neighboring surfaces: sect identity starts in `sect_evolution_service.py` or `domain/sect/models.py`; replay safety starts in the nearest integration test or deterministic id helper.
- If confidence is still low, return Unknown plus exact verification commands rather than broad speculative reads.

## AI Tool Interoperability Rules

- Keep prompts tool-agnostic: describe expected behavior, constraints, and verification command, not editor-specific actions.
- Include absolute objective first, then constraints (`PostgreSQL source of truth`, `Azure Container Apps only`, `no extra broker infra`).
- Always include one explicit stop-building boundary from `docs/package/18_CLOSED_ALPHA_EXECUTION_PLAN.md`.
- For worker tasks, specify whether mode is `shadow` or `active` and include expected telemetry signals.
- Require output to cite changed files, tests run, and residual risks.
