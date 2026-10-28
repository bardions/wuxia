# Alpha Readiness: Systems Audit and Implementation Plan

**Date:** 2026-10-22
**Status:** Local implementation in progress. The duplicate-event fix and local site-to-expedition vertical slice are implemented and tested; deployment and player validation remain blocked on staging.
**Evidence base:** caller search, local playtest DB, migrated scratch DB, tests, and browser workflow; no Azure resources or participant sessions are available (see Phase 0 and Implementation Update).

## 1. Audit Findings

### 1.1 Product reality

The live game is a deterministic daily-simulation loop:
register, onboard, queue sect actions, advance the day, workers run NPC decisions and the outbox, then Chronicles, journals, memories, relationship changes, sect-evolution scoring, treaties, landmarks, rivals, and seasonal archive snapshots appear. Culture packs and voice cards style the prose. Prose comes from Azure OpenAI with word-budget and banned-phrase guards.

Before the local alpha work below, the Sprints 6-10 chain was disconnected. In the current code, a completed player expedition action creates a private ruined site, and the Historical Sites UI allows expedition submission and result viewing. This is locally implemented; it has not been deployed to an alpha environment.

- The archive-fire producer remains explicit and has no automatic simulation caller. Site production is now wired to completion of player expedition actions.
- The frontend now calls the site and expedition APIs; the dashboard card routes to Historical Sites instead of claiming a scheduled return time.
- The site-origin and expedition worker loops are connected to the player survey and submission flow.
- `DiscoveryContestService`, `LegendaryDiscoveryService`, `LostDiscoveryService`, `WorldHistoryService`, and `WorldHistoryEngine` are called only from tests.

### 1.2 Player-experience matrix

| System | Experienceable today? |
|---|---|
| Daily Simulation, Chronicles, Relationships, Memories | YES |
| Identity / Sect Evolution, Profiles, Culture Packs | YES |
| Diplomacy, Treaties | YES |
| Agent Decisions, Seasonal Archives, Voice Cards, Grounding, Traditions / Discovery Engine | PARTIALLY |
| Historical Sites and site-based Expeditions | PARTIALLY (local UI and producer; not deployed or playtested) |
| Ruins resolver | PARTIALLY (reachable after site submission; requires a site resolution profile) |
| Fragments, Rediscovery, Scars, Lost / Contested / Legendary Discoveries, World History | NO (no player UI/live caller) |
| World Disasters | PARTIALLY (archive-fire projection exists, but no automatic simulation caller) |

### 1.3 Dormant stack (approximate lines of code)

World History Engine 562 + 262 domain; Legendary ~404; Contested 592; Lost Discoveries 453; World History Service 187; Historical Site Service 285; Site Origin Producer 195; Expedition Resolution 694; Ruins and expeditions domain 328; sites domain 513; discoveries domain 919.

### 1.4 Validation status

Every subsystem is validated by code and tests only. There is no production telemetry in the repo, and no participant sessions have been recorded. Treat all subsystems as UNPROVEN with players.

### 1.5 Conclusions

- Most overbuilt: the discovery / legend / world-history stack.
- Most underbuilt: player-facing surface after the Chronicle.
- Highest player value: Daily Chronicles fed by memories and relationships.
- Next work: connect one producer and one UI to the site chain, then playtest.
- Not next: more discovery, legend, or lineage layers.

## 2. Principles

- One vertical slice, no new subsystems.
- Hide what a tester cannot reach or explain.
- No AI authority; everything stays deterministic, idempotent, and replay-safe.
- Use repo `.venv`; run the smallest relevant test suites before claiming completion.

## 3. Implementation Plan

Order: Phase 0, then 1, then 2, then 3 and 4 in parallel, then 5, then 6. Phase 2 is the critical path.

### Phase 0: Establish ground truth

**Goal:** replace audit inferences with measured facts.

| # | Task | Verification |
|---|---|---|
| 0.1 | Query staging and production for row counts in `historical_sites`, `expedition_submissions`, `world_history_evidence`, `world_history_legacy`, `future_generation_impacts`, `lost_discoveries`, `discovery_contests`, `legendary_discoveries` | Counts recorded in this file |
| 0.2 | Inspect worker logs and job counts for the site-origin and expedition loops (`run_outbox_once`, `run_expedition_resolution_once`) | Idle vs error state recorded |
| 0.3 | Confirm deployed migration head is `2026_10_21_0041` | `alembic current` on staging |
| 0.4 | List Azure OpenAI and worker settings for the alpha environment | Checklist recorded |
| 0.5 | Provision staging (infra, migrations, secrets, API, worker) because no environment is deployed; re-run 0.1-0.4 afterwards | Staging reachable and measured; Measured State updated |

**Exit:** a "Measured State" section is added below with actual numbers.

### Phase 1: Contain the dormant stack (implemented locally)

**Goal:** nothing dormant runs, logs noise, or is documented as live.

| # | Task | Files | Verification |
|---|---|---|---|
| 1.1 | Add `alpha_history_layer_enabled` setting | `src/wuxia/core/config.py`, `.env.example` | Setting defaults on; worker entrypoint propagation covered by unit test |
| 1.2 | Retain the opt-out gate for archive/site projections, expedition production/resolution, frontend route, and site/expedition API | `src/wuxia/application/worker_plane.py`, `src/wuxia/api/v1/sects.py`, `src/wuxia/worker.py`, frontend route/nav | 20 focused tests and frontend build/typecheck pass; off mode remains testable |
| 1.3 | Keep tables, migrations, and code; do not delete | none | No schema changes made |
| 1.4 | Mark current reachability and deployment state accurately | this document | Local feature exists; no deployment claim |
| 1.5 | Remove duplicate or stale sprint prose | existing docs | Not changed in this phase |

With the flag off, Historical Sites entry points/page are hidden and the four site/expedition APIs return 404; Chronicle completions, ordinary action completion, research evidence, and other worker jobs continue. The tables and migrations remain intact. Current local, Docker build, staging workflow, and production workflow defaults are now set to on at the user's request. Staging is not deployed, so production availability still depends on a successful deployment and a frontend image built with `NEXT_PUBLIC_ALPHA_HISTORY_LAYER_ENABLED=true`.

### Phase 2: One vertical slice (critical path)

**Slice:** simulation outcome, site, UI, expedition, Chronicle.

| # | Task | Verification |
|---|---|---|
| 2.1 | Choose a producer: completed player expedition survey, not an automatic disaster | Implemented with explicit source facts and profile |
| 2.2 | Keep the feature local until the staging gate; do not represent it as deployed | Pending staging |
| 2.3 | Call producer from action lifecycle worker with replay-stable IDs | Implemented; PostgreSQL integration passes |
| 2.4 | Project the source into `historical_site.created` and a ruined site row | Implemented; PostgreSQL integration passes |
| 2.5 | Frontend site list | Implemented; Playwright route test passes |
| 2.6 | Expedition form with roster and validation feedback | Implemented; Playwright route test passes |
| 2.7 | Pending, resolved, blocked, and result states | Implemented in UI; API route unit-tested |
| 2.8 | Link result to canonical consequence event | Implemented; event source link rendered in result row. Integration verifies the resolved result has a canonical `EventORM` and outbox row. |
| 2.9 | Fresh account to Chronicle mention on staging | Pending staging only; local flow proves survey -> site -> submission -> resolved result event, but staging is not deployed. |

### Phase 3: Make the loop understandable (implemented locally)

| # | Task | Verification |
|---|---|---|
| 3.1 | First-session guidance: read the Chronicle, meet people, respond and follow the confirmed consequence | Orientation updated; participant walkthrough remains pending |
| 3.2 | Dashboard pending-state messages | Scheduled sect actions show server status and expected return time; retry/empty states included |
| 3.3 | Clarify daily cadence without implying a manual day-advance button | Today explicitly says server records daily world events; player responses and scheduled actions are distinct |
| 3.4 | Replace or label the static "Expedition Crossing" card so it does not imply historical-site expeditions | Implemented; card routes to Historical Sites with current behavior described |
| 3.5 | Name the active culture and voice effect once in the UI | Visible in one place |

Phase 3 verification: production frontend build and TypeScript check pass; focused first-session, deterministic-Chronicle, and deep-link Playwright tests pass. A historical `routes.spec.ts` run on 2026-10-23 had **39 passed / 15 failed** while dummy test cookies could reach the real backend. After route/mock repairs, the complete Chromium suite passed **96 tests on 2026-10-28** (see Phase 5). No participant walkthrough has occurred, so comprehension remains unproven.

### Phase 4: Measure the alpha (implemented locally; staging verification pending)

| # | Task | Verification |
|---|---|---|
| 4.1 | Extend engagement events: registered, onboarded, daily run enqueued, action submitted, Chronicle opened, site viewed, expedition submitted, result viewed | Implemented using existing opt-in telemetry; PostgreSQL tests verify daily unique-player counts |
| 4.2 | Expose funnel counts, same-day conversion rates, return rates, and time to first Chronicle | Added to the admin Operational Pulse endpoint and UI; staging query remains pending |
| 4.3 | Track worker failures and storyteller fallback/failure counts | Failure-only worker tick ledger plus Chronicle `used_fallback` / `generation_mode` counts are exposed in Operational Pulse |
| 4.4 | Validate `scripts/render_alpha_rehearsal_report.py` against current metrics | Script now includes funnel peaks, conversion rates, first-Chronicle latency, worker and storyteller failure gates; unit tests pass |

Phase 4 verification: 33 focused backend tests passed, including real PostgreSQL worker-failure and engagement funnel metrics; Operations dashboard Playwright test passed; frontend typecheck passed. Staging has not been deployed, so actual staging telemetry collection and report sampling remain pending.

### Phase 5: Reliability gate

| # | Task | Verification |
|---|---|---|
| 5.0 | Fix duplicate `pk_events` in sect-evolution discovery materialization | Implemented; reproduced under `autoflush=False`; scratch run completed 9 Chronicles with 0 worker failures; PostgreSQL replay regression passes |
| 5.1 | Full test suite plus targeted PostgreSQL integration suites | Backend GREEN: 1,161 passed on a fresh database at head `2026_10_23_0042`; frontend Chromium E2E is GREEN at 96 passed |
| 5.2 | Frontend e2e suite, updated for site and expedition screens | GREEN: full Chromium suite passes after repairing the six route/mock assertions; current result is 96 passed |
| 5.3 | Fresh-account rehearsal on staging: registration through three simulated days, no manual database edits | BLOCKED: no staging environment is deployed |
| 5.4 | Worker restart, replay, and stale-outbox recovery | PARTIAL: clean-database outbox lease/reclaim, dead-letter/requeue, duplicate-discovery replay, and site-result replay tests pass; worker restart rehearsal remains outstanding |
| 5.5 | Azure failure behavior: a Chronicle failure must not block the day | BLOCKED: requires deployed staging and Azure storyteller credentials |
| 5.6 | Rollback: flag off plus database backup before alpha | BLOCKED: requires deployed staging and a rehearsed backup/rollback |

Phase 5 verification snapshot (2026-10-23):

- `POSTGRES_INTEGRATION_URL=... .venv/bin/pytest -q`: **1,161 passed** on a fresh database migrated to head `2026_10_23_0042`.
- Added append-only culture pack revisions for the new historical-site and expedition tradition wording: Wuxia `1.2.0`; Nordic, Scholar, and Great River `1.0.1`. Existing pack versions remain unchanged. The Wuxia cast fingerprint was deliberately advanced with the pack version, and registration/pin-resolution tests verify the new version while preserving old pins.
- Clean-database reliability slice (`test_postgres_event_store.py`, `test_story_chain_sect_evolution_replay_postgres.py`, and the expedition-to-site/result integration): **6 passed**. This covers lease claims and stale reclaim, dead-letter/requeue, readiness, duplicate discovery materialization with `autoflush=False`, and the site result/outbox path.
- `test_treaty_fulfillment_events_and_outbox_are_atomic_and_replay_safe`: **1 passed** on the clean database after retaining the treaty ID before rollback, avoiding async lazy loading of an expired ORM attribute.
- Founding journey integration: **1 passed** after updating stale assertions to require the source-linked relationship Chronicle while allowing additional canonical events/memories and keeping the daily-summary contract distinct.
- Focused versioned-pack, migration-head, culture-blindness, tradition-wording, and archive-fire projection tests pass; Ruff passes on all touched Python tests.
- `CI=1 npm --prefix frontend run test:e2e:chromium -- --retries=0 --reporter=line`: **96 passed** on 2026-10-28. Frontend typecheck passes.
- Local backend and frontend automated reliability gates are GREEN. Staging fresh-account, Azure storyteller-failure, worker-restart, and rollback rehearsals remain blocked because no staging environment is deployed.

### Phase 6: Run the playtest

| # | Task | Verification |
|---|---|---|
| 6.1 | Use `docs/architecture/people-before-sect-playtest-protocol.md` and its variant accounts, each on a fresh baseline | VERIFIED locally 2026-10-28: 8 accounts, 4 per variant; no Arrival completions or simulation runs; credential artifact is owner-only; DB at `2026_10_23_0042` |
| 6.2 | Run the protocol sample of 8-12 moderated sessions, split 4-6 per variant | BLOCKED: recruit and schedule human participants; no sessions have been run. This follows the protocol and supersedes the older 3-5-session target. |
| 6.3 | Ask the same questions and tasks in every session | READY: exact prompts, timing, task steps, and scoring are in the playtest protocol; do not coach participants during timed tasks |
| 6.4 | Record results in the docs, replacing "outstanding" claims with evidence | PENDING sessions; no participant evidence has been recorded |

Phase 6 preparation snapshot (2026-10-28): the isolated local playtest database is at migration head `2026_10_23_0042` and contains 8 authenticated accounts, 8 sects, and 40 agents. Variant A and B each have 4 accounts; all 8 are tagged to their assigned variant, and the player records show 0 Arrival completions and the database has 0 simulation runs. The credential artifact exists with mode `0600`; its contents were not displayed. The local API `/readyz` returned `ready` and the frontend returned HTTP 200. The full Chromium suite passed 96 tests. Local playtest services are running at `http://localhost:3000` (frontend) and `http://localhost:8000` (API), connected to `localhost:5433/wuxia`. The API uses placeholder Azure OpenAI credentials, so this does not validate live storytelling or staging. No human sessions or outcome data are claimed.

## 4. Exit Criteria

- The flag hides all dormant systems and nothing dormant runs.
- A fresh account gets a site, sends an expedition, and reads the result in the Chronicle with no manual steps (or the slice is hidden per 2.2).
- Funnel and error telemetry exist and work.
- Tests are green and replay checks pass.
- A rollback path is written and rehearsed.

## 5. Out of Scope

- New discovery, legend, or lineage layers.
- Contest, legendary, and lost-discovery UIs.
- Automatic generation scheduling for the World History Engine.
- Any change to AI authority or gameplay rules.

## 6. Risks

| Risk | Mitigation |
|---|---|
| Audit inferences are wrong (sites exist via a path I missed) | Phase 0 measures actual state first |
| Producer in the daily path breaks replay or idempotency | Stable keys, replay integration test (2.3) |
| Slice slips past the alpha window | Go/no-go gate (2.2): hide rather than half-ship |
| Dormant workers mask failures behind empty queues | Flag gating (1.2) and worker counters (4.3) |
| No player evidence even after the alpha | Fixed question set and telemetry (4.1, 6.3) |

## 7. Measured State (fill in during Phase 0)

Phase 0 result (2026-10-22): no staging or production environment could be measured, because none is deployed in the reachable Azure subscription.

| Item | Value | Date |
|---|---|---|
| Azure environments (0.1-0.4) | `az` is logged in to "Azure subscription 1". The four resource groups `wuxia-staging-rg`, `wuxia-staging-northeurope-rg`, `wuxia-prod-rg`, `wuxia-prod-northeurope-rg` exist but `az resource list` returns no resources in any of them. No container apps, jobs, databases, or Key Vault to query. | 2026-10-22 |
| Local playtest DB (`wuxia-playtest-db-1`, `localhost:5433`) | Docker is now available; the container was stopped and was started for this check. Migration head is `2026_10_09_0031` (before 2026-10-22 migration), which was 10 migrations behind the repo head `2026_10_21_0041` (0035-0041 add expedition resolution, site lifecycle, lost discoveries, contests, legendary discoveries, and world history). It was then migrated to `2026_10_21_0041` on 2026-10-22; the 8 players, 8 sects, 40 agents, and 8 events were unchanged, and the new tables (`historical_sites`, `expedition_submissions`, `world_history_*`, and the discovery tables) now exist and are empty. It holds 8 players, 8 sects, 40 agents, 8 events, 0 world events, and 0 daily chronicles: fresh variant accounts with no simulation run. | 2026-10-22 |
| Local integration DB (`127.0.0.1:55432/wuxia_integration`) migration head | `2026_10_21_0041` | 2026-10-22 |
| Local integration DB row counts | `historical_sites` 118, `expedition_submissions` 23, `world_history_evidence` 56, `world_history_legacy` 8, `future_generation_impacts` 8, `lost_discoveries` 32, `discovery_contests` 5, `legendary_discoveries` 15. These are residue from automated test runs against a shared test database, not player data, so they say nothing about real-world usage. | 2026-10-22 |
| Worker job state (code only) | `WorkerPlane.run_once` runs finalize, outbox (including `process_pending_site_origin_projections`), action lifecycle, treaty lifecycle, and `run_expedition_resolution_once` on every tick, so those loops poll even with empty queues. Entry point is `src/wuxia/worker.py`. Runtime job logs could not be inspected because nothing is deployed. | 2026-10-22 |
| Azure OpenAI / worker settings | Not measurable without a deployed environment. `.env.example` and the staging/production deploy workflows define them (`AZURE_OPENAI_*`, `DATABASE_URL`, worker app `wuxia-worker-staging` / `wuxia-worker-prod`). | 2026-10-22 |

### Live-run check (2026-10-22)

Run on a scratch copy (`wuxia_sitecheck`, cloned from the migrated playtest DB) so the participant accounts stayed untouched: 3 sects, 3 simulated days, 9 runs enqueued, 4 `WorkerPlane.run_once` ticks per day, Azure OpenAI set to a dummy value.

| Observation | Result |
|---|---|
| World events produced | 45, all `daily.agent.action`; no `world.disaster.*`, site, or discovery world events |
| Memories / relationship changes | 90 / 90 |
| `historical_sites`, `expedition_submissions`, `world_history_evidence`, `lost_discoveries` | 0 in every table |
| Runs before fix | 9 of 9 stuck at `chronicle_pending`, 0 chronicles; a dummy Azure storyteller setting did not configure successful narration |
| Outbox before fix | 54 rows still `pending` |
| Worker failures before fix | 9 of 12 ticks reported at least one failure |
| Re-run after duplicate-ID fix | 9 of 9 runs completed and wrote 9 Chronicles; all 12 ticks reported `failures=0` |

Conclusions:
- Confirmed by the pre-fix worker run: daily simulation emitted no site source event. Site production was subsequently wired to completed player expedition actions; see Implementation Update.
- Confirmed duplicate: two sect-evolution discoveries with the same deterministic event ID were queued in one `autoflush=False` session. The materializer now de-duplicates queued IDs; a PostgreSQL regression reproduced the failure before the fix and passes after it.
- The post-fix three-day run completed its Chronicles with no worker failures. It did not create sites because it had no completed player expedition actions; the dedicated action-lifecycle-to-site integration test now exercises that path.

- There is no deployed alpha environment. A new task is added: provision staging (infrastructure, migrations, secrets, worker) before Phases 4-6 can run. Staging deploys are gated by the repository variables checked in `.github/workflows/ci.yml`, and the workflow refuses to deploy unless the Container Apps logs destination is `none`.
- Phase 0.1/0.2/0.4 become measurable once staging exists; re-run them after provisioning and replace the "not measurable" entries above.

## 8. Implementation Update (2026-10-22)

The following local alpha blockers are addressed:

| Work | Implementation | Verification |
|---|---|---|
| Duplicate sect-evolution event failure | `_materialize_sect_evolution_discoveries` ignores deterministic IDs already queued in the same call. The PostgreSQL replay test uses `autoflush=False` and supplies duplicate discoveries in one batch. | Regression failed before the fix and passes after it. |
| No historical-site producer | A due player `expedition`, `split_expedition`, or `grouped_expedition` action emits a deterministic verified discovery source event. The existing projector creates a private ruined site with an explicit deterministic profile. | Integration test covers worker -> source event -> site projection. |
| No player site/result workflow | Added the `/historical-sites` screen, site list, roster/strategy submission, expedition-history API, pending/blocker/result display, and a canonical result-event link. Added a Decisions link and replaced the misleading static dashboard promise. | Playwright test covers site selection and submission; API tests cover owner scope and returned blocker state. |
| Alpha funnel events | Registration, onboarding, daily-run enqueue, action submit/completion, Chronicle open, site view, expedition submit/result view use the existing opt-in player engagement telemetry. | Code and PostgreSQL/API tests; staging telemetry is not verified. |
| Daily worker runtime | On the scratch copy, 3 sects over 3 simulated days completed 9 Chronicles with zero worker failures after the duplicate-ID repair. | Local scratch DB, not staging or player data. |
| Full history gameplay chain | One Postgres test now runs completed player expedition action -> verified source -> site projection -> roster submission -> deterministic resolution -> persisted outcome, canonical event, and outbox row. | `test_completed_expedition_action_produces_resolvable_site_and_result` passes. |

Local verification: 53 focused Python tests passed in the site/expedition/daily/replay slice; site and Phase 3 focused Playwright workflows passed; TypeScript and production frontend build passed; targeted editor diagnostics found no errors; Ruff passed on changed server/test modules; CRLF-aware `git diff --check` passed.

Phase 1 verification: 20 focused worker/API/PostgreSQL tests passed, including the real site producer; frontend typecheck, enabled production build, and Playwright workflow passed. The opt-out gate remains tested. No migrations or data were removed. Backend defaults and deploy workflows now opt in.

### Still blocking alpha invitation

- **No staging environment:** reachable Azure resource groups are empty. Infrastructure provisioning, secrets, migration deployment, API/worker deployment, and runtime log/health checks remain outstanding.
- **No Azure storyteller validation:** the scratch run used a dummy Azure OpenAI configuration. Test real credentials and failure/fallback behavior in staging.
- **No player validation:** the browser test uses mocked APIs. Run three to five moderated sessions with fresh accounts.
- **No staging telemetry evidence:** funnel and operational metrics are implemented, but staging deployment, telemetry enablement, and sampling remain to be verified.
- **No staged end-to-end Chronicle proof:** the result links to its canonical consequence event, but fresh-account-to-Chronicle behavior must be verified in staging.

### Next actions

1. Provision staging and set the repository/environment variables required by `.github/workflows/deploy-staging.yml`.
2. Deploy current migrations, API, and worker; verify settings, health, logs, and telemetry configuration.
3. Rehearse a fresh account through three days, a completed expedition survey, a site submission, the deterministic resolution, and its Chronicle/consequence link.
4. Build and verify the staging funnel and failure dashboard; rehearse rollback.
5. Run the prepared moderated playtest protocol. Keep Contested, Legendary, Lost Discoveries, and World History Engine out of alpha scope; they remain without player UI or automatic runtime callers.
