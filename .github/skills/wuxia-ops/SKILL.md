---
name: wuxia-ops
description: "Use when: validating migrations, local Postgres integration, scheduler mode changes, Azure deployment checks, or debugging runtime regressions in the Wuxia project."
---

# Wuxia Operations Skill

This skill is for operational work on the Wuxia codebase.

## Use this skill when
- the task involves local setup and integration verification
- live deployment drift, Azure secret rotation, or Postgres DSN mismatch is blocking readiness
- a migration or schema change may affect Postgres behavior
- the scheduler or run ledger is being refactored
- scheduler/runtime mode confidence must be proven across dependency wiring and deployment configuration
- 50-100 user rehearsal evidence must be captured as a threshold report before closed-alpha go/no-go
- synthetic rehearsal cohorts need deterministic sect ownership bootstrap via admin API before enqueue proof
- deployment plumbing or Azure Container Apps instructions need review
- the repo needs a low-risk, evidence-driven workflow for bug investigation
- memory retention, relationship event hooks, or future-story influence regressions need validation
- story-chain causality, scheduled consequence steps, multi-day arc validation, or event-store lineage issues need validation
- a design change introduces relationship, memory, or goal pressure into future narrative generation and needs deterministic proof
- a design change adds a new culture pack or locale data and must verify that the config changes remain presentation-only and do not alter game rules or outcomes
- a design change introduces player-vs-player or sect-vs-sect interaction and must preserve the canonical event model while making the interaction legible through culture-aware rendering and diplomacy/trade/escalation events
- simulation execution, run finalization, outbox processing, and chronicle completion need dedicated worker-plane operationalization
- admin/internal routes need authorization closure across FastAPI guards, BFF forwarding behavior, and approved-principal test coverage

## Required workflow
1. Gather a minimal, root-cause-oriented read of the affected area.
2. Prefer a failing targeted test or a minimal reproduction.
3. Apply the smallest fix consistent with project architecture.
4. Verify with the narrowest relevant command.
5. Update the relevant docs when behavior or setup assumptions change.
6. If the task changes workflow, contracts, deployment expectations, or operational behavior, also update the matching guidance in `.github/agents/` and `.github/skills/` so the repo keeps a single source of truth.
7. For story chains, validate that generated steps are deterministic, idempotent, and causally linked back to the root event before claiming completion.
8. For worker-plane work, follow `docs/architecture/worker-execution-plane-closed-alpha.md` and prove lease, retry, dead-letter, and crash recovery behavior.
9. Use token-budget rounds: search first, then open only evidence-bearing files; expand by at most 3 files per round unless escalation is necessary.
10. Keep completion notes delta-only and include unknowns with exact commands when evidence is incomplete.
11. For admin/internal route work, verify both unauthorized red paths and approved-principal green paths in backend and frontend BFF tests before claiming closure.
12. For scheduler/runtime mode work, verify both mode selection in code and explicit `SIMULATION_SCHEDULER_MODE` wiring in deploy workflows before claiming closure.
13. For rehearsal-gate work, produce and review the markdown threshold report artifact plus raw samples before claiming readiness.
14. For synthetic throughput proof, call `POST /api/v1/admin/events/rehearsal/seed-sects` and report `created_count`, `existing_count`, and `missing_players` before enqueueing runs.
15. For throughput proof claims, include explicit evidence that `chronicle_attempts > 0` for the metric date.
16. When proof fails, classify the runtime signature first: enqueue overflow, duplicate outbox idempotency key, auth contract mismatch, or stale secret/runtime drift.

## Safety rules
- Keep AI in storytelling layers, not gameplay state transitions.
- Preserve tenant and sect ownership boundaries.
- Keep migration behavior deterministic and compatible with existing forward-only policy.
- For outbox metadata reconciliation, preserve migrated uniqueness, retry and lease indexes and server defaults; compare against an isolated disposable Postgres cluster without suppressing Alembic drift.
- For world-history metadata, preserve migration-defined replay constraint names, check names and chronology indexes; verify against isolated disposable PostgreSQL without suppressing drift.
- For discovery metadata, preserve replay keys, checks, defaults and indexes from migrations, including the lowercase SHA-256 fragment digest check.
- For contest metadata, preserve named replay keys, outcome checks, defaults and indexes from migrations; verify on disposable PostgreSQL.
- For event/run/chronicle and culture metadata, preserve migrated uniqueness, chronology indexes, JSONB, timezone and defaults; verify replay and sect bindings on disposable PostgreSQL.
- For auth and projection metadata, preserve case-folded identity indexes, ownership uniqueness, retry indexes and story-issue checks; verify on disposable PostgreSQL.
- For index/constraint parity, preserve migration-defined tenant, chronology, replay, site and expedition guards; verify on disposable PostgreSQL and leave ambiguous types unchanged.
- For destructive PostgreSQL integration tests, require explicit owner approval, `POSTGRES_INTEGRATION_DESTRUCTIVE_APPROVAL=approved`, expected database/schema values, and matching `DATABASE_URL`/`POSTGRES_INTEGRATION_URL` targets. Use migration-required fixtures that verify Alembic revision and tables without `create_all`; never run destructive tests against an unapproved or ambiguous target.
- Do not broad-scope unrelated refactors while fixing a production issue.
- No silent retry loops: all retryable work must persist `last_error`, `retry_count`, and `dead_lettered_at` before escalating to dead-letter state.
- Outbox and story-chain materialization must be idempotent; repeated processing of the same identity must not create duplicate chain rows or duplicate world events.
- Dead-letter rows require explicit admin replay or repair; they are not reprocessed automatically.
- AI may narrate only committed facts from the canonical event stream; it must not invent missing causes, mechanics, or outcomes.
- Advisory locks are for singleton loop guards only; row claims must use transactional leasing with `FOR UPDATE SKIP LOCKED`.

## Verification commands
- Story Issue validation requires API `STORY_ISSUES_ENABLED=true` and frontend build `NEXT_PUBLIC_STORY_ISSUES_ENABLED=true`; both default off. Section 10 of `docs/architecture/story-prioritization-implementation-plan.md` owns rollback, explicit outcome command, self-report telemetry semantics, and the accepted bounded daily-update-query exception.
- Sprint 17 research-focus remains disabled until Product/Narrative approval: API `RESEARCH_FOCUS_ENABLED` and frontend build `NEXT_PUBLIC_RESEARCH_FOCUS_ENABLED` both default off. If approved later, deploy compatible API/worker code before the frontend flag; rollback disables new submissions first and drains committed work with compatible workers. Preserve exact legacy no-focus request hashes and committed same-key replay.
- Sprint 18 real response-loss proof: after the documented disposable-target approval and migrated-head checks, run `SPRINT18_REAL_BROWSER_TEST=1 .venv/bin/pytest tests/integration/test_auth_abuse_postgres.py::test_real_browser_committed_research_response_loss -q`. The harness owns its loopback API, temporary Next copy, test-control token, and Playwright processes; it uses destructive auth cleanup. Do not run its Playwright config against shared servers. Collection/typecheck are preparation, not a passing real-browser/database gate.
- Query rehearsal: `.venv/bin/python scripts/rehearse_story_issues.py --sect-id <owned-synthetic-sect-uuid> --samples 200 --concurrency 4` with `POSTGRES_INTEGRATION_URL` supplied in the terminal. The tool is read-only and redacts predicates; service latency alone is not staging acceptance. Set `AUTO_REGISTER_PROVIDERS=false` for read-only staging preflight.
- Unit/scheduler checks: `.venv/bin/python -m pytest tests/unit/application -q`
- Local Postgres integration: `.venv/bin/python -m pytest tests/integration/test_relationship_system_postgres.py -q`
- Migration validation: `.venv/bin/python -m alembic upgrade head`
- Sprint 18 migrated PostgreSQL fixtures require `POSTGRES_INTEGRATION_EXPECTED_DATABASE`, `POSTGRES_INTEGRATION_EXPECTED_SCHEMA`, and the approval marker above; a passing fixture check does not prove the full migration chain from an empty database.
- Backend admin authorization unit checks: `.venv/bin/python -m pytest tests/unit/api/test_admin_authorization_guards.py tests/unit/api/test_admin_metrics_api.py -q`
- Backend admin authorization Postgres checks: `bash ./scripts/postgres_integration_gate.sh tests/integration/test_admin_metrics_postgres.py`
- Frontend admin authorization checks: `bash ./scripts/frontend_admin_authorization_e2e.sh`
- Scheduler mode confidence gate: `bash ./scripts/scheduler_mode_confidence_gate.sh`
- Staging rehearsal gate: `bash ./scripts/staging_alpha_rehearsal_report.sh`
- Synthetic cohort sect bootstrap: `POST /api/v1/admin/events/rehearsal/seed-sects` (bearer + `X-Admin-Key` required)
- For rehearsal gate auth, prefer `ACCESS_TOKEN` + `REFRESH_TOKEN` so long sampling windows survive token expiry without manual interruption.
- For chronicle failure-rate interpretation, treat `chronicle_attempts == 0` as `n/a`, not a rate breach; the separate activity gate fails and the report exits nonzero. Metric-date attempts may predate the sampling window.
- A passing sample report does not verify its declared target cohort, actual work, queue drain, recovery, deployed revision, or approvals; capture those independently before Sprint 13 signoff.
- Staging rehearsal access preflight: `bash ./scripts/check_staging_rehearsal_access.sh`
