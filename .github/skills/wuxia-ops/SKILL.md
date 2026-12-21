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
17. Follow the latest execution decision in `docs/architecture/living-chronicle-next-evolution-sprint-plan.md`: player studies/feedback and real staging provisioning, deployment, hosted rehearsal, and deployed approval remain deferred until all implementation/UI are complete, including Sprint 25. Its sustained route-work design requires Product/Simulation acceptance and producer/consumer implementation; neither design review nor exclusion/deferral passes entry without a new explicit owner scope decision. Continue local verification, static deployment checks and runbook preparation. After the milestone, confirm subscription, resource scope, region, cost owner/budget and explicit provisioning/deployment authority before billable Azure writes. Operations approval remains separate from release.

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

For Sprint 28, use the sprint plan's current local readiness record and gated
execution runbook. Historical candidate freezes do not cover the current dirty
worktree. Complete all implementation/UI, including Sprint 25, before staging
or player studies. Its sustained route-work contract specifies measured performer
checkpoints, a bounded pre-award work-budget consumer, daily qualification and
atomic source/outbox/growth. Approve the contract before implementation;
document review is not runtime or balance acceptance. A no-go, exclusion or
disposition of unfinished work does not satisfy entry without a new explicit
owner scope decision. All other acceptance gates remain unchanged. Retain
unexecuted SQL checks and unknown database revisions explicitly. After
target/owner authority, use explicit approved resource names and
`AUTO_REGISTER_PROVIDERS=false` for non-registering staging preflight. Collection,
typecheck, static workflow checks and synthetic cohorts are preparation evidence,
not candidate, deployed, player or release acceptance.

The current migration head is `2026_12_29_0063`; references to `0061` below
describe historical Sprint 23 acceptance. Current route/detection migrated
fixtures require `0063`, so upgrade to the current head before rerunning them.

Sprint 26 uses default-off `PHYSICAL_CHALLENGES_ENABLED` and
`NEXT_PUBLIC_PHYSICAL_CHALLENGES_ENABLED`. Migration `0063` adds paid physical
challenge receipts and event-attributed Strength without changing legacy
training, skill XP or Endurance. On a private disposable migrated target, run
`tests/integration/test_physical_challenges_postgres.py` with the route/retreat
compatibility selector. Ruleset v3 limits each challenge to one attempt per
performer/canonical simulation date and blocks further attempts after a
successful challenge or other same-date Strength award, without charge.
Repeating a failed challenge that date is also blocked without charge; another
distinct challenge can still be tried before success, with its normal Momentum
cost. Exact idempotency retries replay their committed receipt. Verify
cross-challenge/per-performer limits, next-date eligibility, immutable
qualification/prior-source snapshots, cost/outcome/event/outbox/growth atomicity,
rollback/retry, concurrent distinct-key writers, v1/v2 flag-off replay and
migration parity. Foundation is an intentional bounded bootstrap. The 30% base
price remains the existing `elite_training` action cost; do not treat local
engineering verification as Product/Balance approval.
Keep accepted receipt replay/history available after flag rollback. Hosted CI,
product/balance, staging, player and release acceptance remain separate.

Final Sprint24 local acceptance at `0062` passed **47 combined PostgreSQL cases**
(**17 SafeRetreat + 30 legacy route/Perception**, 30 deselected), using
`tests/integration/test_historical_sites_postgres.py` and
`tests/integration/test_survival_retreat_postgres.py` with
`-k 'authored_route or perception_detection or retreat' -q`. Frontend typecheck,
CI YAML validation and CRLF-aware whole-worktree diff checks passed. The
coordinator stopped the task-owned PostgreSQL instance after verification.
These are local results and static CI configuration checks, not hosted CI or
production acceptance. Both Survival flags remain default off; balance, staging,
player and release gates remain open.

- Sprint 24 SafeRetreat migrates through `2026_12_29_0062` with nullable
  legacy-preserving snapshots, typed exposure/response/first-success ledgers
  and ORM check parity. On an explicitly approved disposable PostgreSQL target,
  run `.venv/bin/pytest tests/integration/test_survival_retreat_postgres.py -q`
  after head/compatibility verification; the existing Route Detection PostgreSQL
  Gate runs this suite. Never use table-rebuilding fixtures for acceptance.
  Verify explicit command→normal API→worker→response, immutable thresholds,
  cap/preparation provenance, failure pause, permanent withdrawal, atomic
  event/outbox/growth rollback, concurrent receipts and legacy/flags-off drain.
  Keep both Survival flags default off; accepted exposures resolve synchronously
  even after flag rollback. No response worker or automatic hazard caller exists.
  Local implementation does not pass balance/staging/player/release gates.
- Sprint 21 Wisdom timing uses default-off `WISDOM_RESEARCH_EFFECT_ENABLED`. Disable it for new schedules on rollback; retain compatible completion workers for already committed timing audits. Never recompute their Wisdom or deadlines. Report persisted eligibility and actual completion lag separately; the configured 2-second poll is not a latency guarantee. Verify only on an isolated approved PostgreSQL target.
- Sprint 22 route traversal uses default-off API `EXPLORATION_ROUTE_TRAVERSAL_ENABLED` and frontend `NEXT_PUBLIC_EXPLORATION_ROUTE_TRAVERSAL_ENABLED`. Rollback disables new route submissions first; preserve exact replay and keep compatible workers draining accepted traversal snapshots without recomputing deadlines. Verify migrations `2026_12_21_0057` and `2026_12_22_0058`; never treat browser-intercepted outcomes as worker proof.
- Sprint 22/23 PostgreSQL reproduction runs in the isolated `Route Detection PostgreSQL Gate` CI service: migrate a fresh database to `0056`, run `.venv/bin/pytest tests/integration/test_historical_sites_postgres.py::test_sprint22_migration_preserves_populated_development -q` through `0058`, upgrade to head (`2026_12_29_0061`), then run `.venv/bin/pytest tests/integration/test_historical_sites_postgres.py -k 'authored_route or perception_detection' -q`. These tests cover source provenance, event/outbox atomicity, rollback/retry, concurrency, cap, accepted snapshots, competing detectors, constraints and schema parity; include explicit hazard producer/attempt cases in the acceptance matrix. Local destructive execution requires an explicitly approved disposable target with matching expected database/schema/URL values; never run legacy table-rebuilding fixtures against shared targets. A configured CI gate is not proof until green.
- Sprint 23's API `PERCEPTION_DETECTION_ENABLED` and frontend `NEXT_PUBLIC_PERCEPTION_DETECTION_ENABLED` remain default-off. `SiteOriginEventProducer.record_source_outcome` explicitly accepts optional `perception_difficulty`; `record_site_hazard` appends `historical_site.hazard_recorded` and its outbox atomically for an existing same-sect site. Exact site/subject/region/owner/visibility and active `unstable_passage` facts are required; regional/world scope needs public exposure. Neither command has an automatic caller. New route/attempt APIs derive canonical difficulty and reject threshold overrides; missing/inactive/mismatched rules return `DETECTION_RULE_UNAVAILABLE`, while valid sources are reachable. Keep accepted snapshots draining and legacy markers content-free; no inferred hazard or Survival mitigation. Actual isolated PostgreSQL acceptance passed populated `0056` to `0058` (1 test), head `2026_12_29_0061` and 30 route/detection tests, including canonical hazard/API/worker, source/outbox rollback and replay, latest inactive rejection, accepted flag-off drain and schema parity. Product/balance/rollout gates remain open.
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
