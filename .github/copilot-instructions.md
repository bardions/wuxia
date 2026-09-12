# Wuxia Copilot Instructions

## Project intent
- This repository is a deterministic cultivation/simulation game backend.
- Keep AI features scoped to storytelling and narrative generation only.
- Do not let AI systems decide gameplay outcomes, combat outcomes, sect ownership, or simulation state transitions.

## Architecture guardrails
- Prefer the existing FastAPI + SQLAlchemy async architecture.
- Preserve tenant/sect ownership checks in API handlers and dependency layers.
- Keep migrations forward-only and idempotent-friendly when necessary.
- Prefer minimal, system-safe refactors over broad rewrites.
- Treat story-chain generation as a deterministic causal pipeline: root event -> relationship pressure -> memory and goal influence -> scheduled follow-ups -> materialized events -> chronicle summarization. The AI storyteller must consume facts, not invent missing causes or outcomes.
- Keep culture packs flavor-only: names, titles, lore, localized prose, and chronicle templates must never alter simulation rules, balance, or event validity.
- Support player-to-player and sect-to-sect simulation interaction as a future product layer: external diplomacy, prestige contests, espionage, or trade should be modeled as canonical events and rendered through culture and locale layers, not as ad hoc gameplay exceptions.
- Treat sect specialization as an identity and narrative bias layer that changes event emphasis, relationship tendencies, memory weight, story-chain cadence, and chronicle style without introducing a new core mechanic or resource loop.
- Treat sect evolution as an emergent mastery layer where repeated priorities create hidden affinities that surface as discoverable masteries without manual class selection or irreversible choices.
- Treat sect evolution composite identities as hybrid masteries that emerge only when multiple base masteries stay reinforced together over time.
- Treat `Momentum` as the canonical runtime sect resource and keep `Qi` as a deprecated compatibility layer only where required for older schemas, historical state, or migration continuity.

## Verification standard
- Before claiming a fix is complete, run the smallest relevant verification command.
- For API and scheduler changes, prefer the targeted unit/integration test that exercises the affected behavior.
- Use the repo-local virtual environment via `.venv` when running Python checks.

## AI narrative review gate
- Generate chronicle text only from canonical events and structured context; the storyteller must not invent missing causality.
- Before finalizing any chronicle output, run a causal audit check to confirm the text is supported by the event stream, memory state, and relationship facts.
- Keep deployment-sensitive validation separate from narrative generation: migration, scheduler, Postgres replay, and deployment checks stay in the ops path and must not be mixed into the storytelling workflow.
- Culture and locale rendering are presentation-only; they must not alter event validity, outcome logic, or game rules.

## Local validation workflow
- Validate Postgres and migration flow using the guidance in `docs/deployment/postgres-integration-testing.md`.
- For scheduling changes, verify both the legacy path and the job-backed path when applicable.
- For worker-plane operationalization, follow `docs/architecture/worker-execution-plane-closed-alpha.md` and preserve the lease+idempotency model (`FOR UPDATE SKIP LOCKED` row claims, advisory locks for singleton loops only).
- For deployment-sensitive changes, cross-check the runbook in `docs/deployment/azure-container-apps-runbook.md`.
- For live Azure drift or secret rotation work, follow the repair sequence exactly: rotate the PostgreSQL admin password, sync the Key Vault `DB-URL` with the definitive `?ssl=require` DSN, propagate the secret to API/worker/job container apps, restart the active revisions, and run the migration job before trusting `/readyz`.
- Before any cloud promotion, validate local Postgres-backed replay of outbox and story-chain materialization to confirm retry/dead-letter behavior and idempotent writes.
- Treat replay safety as a release gate: a repeated due step or outbox payload must not create duplicate world events or duplicate chain rows.
- Story-chain and outbox retries must never be silent: persist `last_error`, `retry_count`, and `dead_lettered_at` and escalate only after `max_retries` is reached.

## Agent invocation checklist
- Current-state project review: use the project-health-review agent and skill for principal-level technical, security, SRE, game systems, product, retention, and monetization assessments.
- Narrative work: use the storyteller agent to render canonical events into chronicle prose.
- Sect identity and specialization work: use the sect-specialization agent to review identity, story bias, and non-loop design.
- Sect evolution work: use the sect-evolution agent to review mastery emergence, threshold tuning, and reversible progression design.
- Founding roster work: use the founding-roster-provisioning agent and skill for deterministic 1 Master + 1 Elder + 3 Disciples onboarding, idempotency, and registration transaction checks.
- Sect evolution UI work: use the sect-evolution agent and `docs/architecture/frontend-sect-evolution-ux.md`; keep identity screens provenance-first and never infer unavailable school, lineage, or elder-contribution state.
- Final review: use the causal-audit agent before finalizing any generated chronicle or summary.
- Validation gate: use the simulation-reviewer agent when checking for narrative drift or presentation-only rule violations.
- Deployment or replay work: keep it in the ops path; do not mix it into story generation.
- Throughput rehearsal proof work (synthetic cohort bootstrap, enqueue, completion processing, and `chronicle_attempts > 0` evidence capture): use the rehearsal-throughput-proof agent/skill first, then validate with wuxia-ops checks.
- Strict token-budget execution or repeated context overflow: use the token-sentry-wuxia agent/skill for bounded evidence rounds and compressed handoffs.

## Change hygiene
- Prefer surgical edits that match the current project style.
- Keep configuration backwards-compatible when introducing new runtime flags.
- Add or update targeted tests with behavior-focused assertions.
- If a bug is caused by environment drift, document the exact verification steps instead of guessing at a fix.
- For every task, review whether relevant docs, operational runbooks, or AI agent/skill guidance must be updated to match the code change; if behavior or workflow changes, update the matching files in `.github/agents/` and `.github/skills/` as part of the task.

## Cross-Tool Context Handoff
- Keep handoff output usable by any AI tool (not only Copilot): include goal, constraints, changed files, verification commands, risks, and next action.
- For worker-plane changes, declare explicit run mode (`WORKER_SHADOW_MODE=true|false`) and expected telemetry outputs.
- For frontend-backend integration, read `docs/architecture/frontend-backend-integration-handoff.md` first; verify `/api/v1` paths, BFF authentication boundaries, idempotency, and live-versus-preview behavior before editing adapters or mutations.
- Preserve the implemented one-refresh-only BFF retry, explicit `NEXT_PUBLIC_DEMO_MODE`, route error/loading boundaries, and Notifications acknowledge/dismiss mutations when editing frontend reliability surfaces.
- Frontend data access: use `frontend/lib/query-keys.ts` and `frontend/lib/hooks.ts`; keep action previews server-authoritative and never enable mutation retries without durable idempotency.
- When deployment workflows are touched, update both staging and production workflow docs and commands to avoid environment drift.
- If local environment lacks Azure CLI or cloud access, report that as an execution blocker and provide exact runnable commands for the staging runner.

## Good default patterns
- Use focused searches before broad reads.
- Keep one root-cause hypothesis at a time.
- Preserve domain boundaries: API -> application -> persistence -> infrastructure.
- For security-sensitive comparisons, prefer constant-time comparison patterns and explicit secret rotation support.

## Token usage optimization defaults
- Start in low-token mode: read `QUICKSTART_AI.md`, `docs/AI_CONTEXT.md`, `docs/README.md`, and one task-specific file.
- Use search-first investigation and open only files with direct evidence value.
- Expand evidence in small rounds (max 3 additional files) and stop when root cause is proven.
- Prefer concise, delta-only handoffs: scope, changed files, verification result, risk, next action.
- If uncertainty remains after focused evidence, report unknowns plus exact commands instead of broad speculative analysis.
- Reference `docs/ai/token-usage-playbook.md` for the complete low-token workflow.
- For strict context budgeting and five-line delta handoffs, route through `.github/agents/token-sentry-wuxia.agent.md` and `.github/skills/token-sentry-wuxia/SKILL.md`.
