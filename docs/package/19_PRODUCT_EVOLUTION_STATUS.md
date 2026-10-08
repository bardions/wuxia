# Chronicles of the Unknown Product Evolution and Project Stage

## Purpose

This document tracks the current product maturity, architectural readiness, release stage, and next strategic milestones for Chronicles of the Unknown.

It is meant to complement the roadmap, product vision, and execution plan rather than replace them. The goal is to keep product evolution, technical maturity, and launch-readiness aligned in a single source of truth.

## Latest Product Evidence (2026-10-06)

Five new players described the latest version as promising, while reporting that choices lack felt meaning, the UI is too text-heavy, the founding-end sect-foundation decision comes too early, the tutorial ends before character understanding, consequences lack visual feedback, and the post-tutorial experience feels managerial rather than relational. Treat these as qualitative signals from five participants, not population estimates or retention evidence.

Product response: pause feature breadth and run the four-week **People Before Sect** sprint. Remove the binding foundation choice at founding completion; show an evidence-backed recap instead. Build one relationship-first opening with a canonical, visually legible consequence; compose two deterministic persisted cast variants; pair short prose with accessible event-backed status indicators; then test both variants with 8–12 players. Full scope and gates: `docs/architecture/people-before-sect-sprint-plan.md`.

Implementation update (2026-10-07): removed the Chapter 5 Sword/Scholar/Alchemy founding-pillar choice. Chapter 5 now frames a conflict over who should speak for the founding circle and offers three interpersonal responses. Service tests cover response-specific consequences; the browser regression confirms the scene/options render without sect-foundation choices. Player comprehension remains unvalidated until Playtest #3.

Validation update (2026-10-07): same-key Chapter 5 response retry is verified at both unit and PostgreSQL integration levels. The real database test confirms the saved consequence is replayed with one Chapter 5 event, one Chapter 6 scene, one relationship event, two reciprocal relationship-history rows, and one momentum spend. Player comprehension remains open until Playtest #3.

Presentation update (2026-10-07): People cards and person dossiers now show both sides of a canonical relationship transition, its named counterpart, and the relationship source thread. The focused cross-surface route regression passes. A fresh, isolated Compose PostgreSQL database was provisioned and all 4 tests in the sect-action idempotency integration file passed, including Chapter 5's response-specific persistence and replay. Playtest #3 still requires participants.

Playtest preparation (2026-10-07): created a facilitator protocol and anonymized capture sheet for 8-12 participants across two persisted cast variants. It includes unprompted prompts, 60-second return-task timing, per-variant decision thresholds, and technical exclusion rules. No recruitment or sessions have occurred; the protocol is linked from the sprint plan and docs index.

Playtest setup preflight (2026-10-07): added a guarded local bootstrapper and provisioned an isolated Compose database with four fresh accounts per deterministic cast variant. Verified variant tags, five-person rosters, owner-only credential-file permissions, API readiness, frontend HTTP response, and all eight accounts' login/player/roster/opening-scene flows. The preflight exposed an auth response persistence race; successful auth mutations now commit session changes before returning tokens, with a focused route regression. A 390px Chromium browser smoke passed login, Arrival, first-situation rendering, five visible cast names, and no horizontal overflow; its account/database were discarded afterward. The replacement participant pool is pristine: all eight arrival letters are incomplete and no founding responses have been committed. The local app is running at `http://localhost:3000`; these are test accounts only, no participant sessions have occurred, and the regular rich-demo seeder must not be used for study sessions.

## Release Readiness Snapshot (2026-10-03)

Project stage: Conditional Go for controlled internal testing; No-Go for wider closed-alpha expansion until fresh-player defects, migration/CI drift, and staging evidence are cleared.

Principal review summary (2026-10-03): Fresh-player fixes include Notifications event-type casting; server-confirmed Arrival gating; Annals missing/pending states; removal of role/name biography inference; consistent relationship labels and reciprocal deduplication; and a single primary consequence. Registration flushes the seeded roster before persisting its deterministic opening scene; PostgreSQL regression verifies deterministic role ordering, five participant links, response options, and future question. Fresh Notices and opening-scene PostgreSQL regressions pass; 333 backend unit tests, 64 Chromium E2E tests, frontend typecheck, forward-only policy, and single Alembic head pass. Storyteller eligibility defaults to priority 55, using deterministic prose for routine events with call-count tests. Migration head is `2026_09_29_0030`; `alembic check` retains legacy type/constraint/index drift. Azure staging is absent and there is no live cohort rehearsal evidence. Immediate next step: moderated first-session playtests, followed by migration drift and staging readiness.

Principal review summary (2026-09-21): Root cause analysis of initial closed-alpha tester feedback conducted in `docs/package/26_CLOSED_ALPHA_ROOT_CAUSE_ANALYSIS_2026-09-21.md`. Discovered that UI dissatisfaction was 85% caused by UX and gating failures (hardcoded `sectDay < 20` lockouts and founding chapter stalling at Chapter 1/2) rather than surface visual issues. Resolved with dynamic 6-chapter narrative state machine, immediate living realm unlocking upon founding completion, clear "Choose Disciple to Train" copy, and upgraded luminous jade/obsidian contrast.

Recent major capabilities delivered:
- unified mobile-first `AppShell` with 44px touch targets and bottom navigation bar
- interactive 3-step New Player Orientation guide (`NewPlayerGuide`) with Settings restore capability
- custom sect naming at registration (`/register`) and in-game renaming (`PATCH /api/v1/sects/{sect_id}/name`)
- FinOps emergency brake in Azure (Log Analytics capped to minimum quota, staging Postgres stopped when idle)
- local one-command runner (`scripts/start_local_game.sh`) and rich sect seeder (`scripts/seed_local_rich_sect.py`)
- full Playwright e2e test suite (8/8 passing) and 267 backend unit tests passing
- founding-era Sprint 1 telemetry for decision completion, delayed return after consequence,
  chronicle opens, notification interactions, and relationship-history loads

---

## 1. Current Maturity Scores

| Area | Score / 10 | Summary |
|---|---:|---|
| Product Maturity | 8.4 | Strong fantasy and retention logic; early-game clarity is now a formal alpha gate rather than an assumption |
| Backend Maturity | 8.9 | Strongest area in the repo; deterministic safety, outbox leasing, and replay paths remain mature |
| Frontend Maturity | 8.5 | Mobile-first AppShell is healthy, and the opening session now reflects server-authoritative state more honestly |
| Architecture Maturity | 8.8 | Strong domain boundaries; strict narrative AI isolation remains correct and valuable |
| Game Systems Maturity | 8.3 | Relationship, memory, story-chain, and emergent sect evolution systems are coherent, but emotional legibility still needs attention |
| Security Maturity | 8.2 | JWT family rotation, CSRF origin/token validation, constant-time comparisons, rate limiters |
| Operations Maturity | 8.0 | Runbooks and gates are in place; environment and replay correctness are now part of launch guardrails |
| Retention Maturity | 7.9 | Strong narrative hooks and daily loop are verified; return behavior and relationship depth must be measured in alpha |
| Alpha Readiness | 8.2 | Go for controlled internal testing; wider Closed Alpha remains blocked by Alembic drift and missing staging evidence |
| Beta Readiness | 7.0 | Conditional Go after alpha telemetry, retention proof, and relationship clarity improvements |
| Version 1.0 Readiness | 6.0 | Foundation is solid; long-horizon depth still planned behind beta validation |

---

## 2. Product Review Summary

### Core fantasy

The product promise is clear and differentiated:

- players return because their sect changed while they were away
- sect history matters more than raw progression totals
- relationships, gossip, traditions, and discovery become the emotional loop
- AI is used to interpret a real simulation rather than inventing one

This is the right long-term fantasy for the project.

### Strengths

- clear emotional orientation around sect life and daily drama
- strong retention question: what happened today?
- excellent fit between simulation and story surfaces
- identity emerges from play rather than class or static selection
- product positioning is more interesting than a generic idle game loop

### Weaknesses

- the daily story value is not yet obvious enough at first glance
- a large share of the product still feels administrative or data-heavy without stronger narrative framing
- the UX needs to feel like a living world, not a management dashboard
- retention proof is still theoretical unless it is measured in user behavior

### Product risks

- players may focus on resource totals instead of story-bearing outcomes
- the frontend may underplay emotional meaning unless the narrative is made central
- sect identity and long-term tradition growth still need stronger product visibility
- daily returns must feel emotionally significant, not just mechanically necessary

### Product recommendations

- center the dashboard around major daily story beats
- treat Momentum as supporting context, not the headline
- ensure each screen answers: why does this matter emotionally?
- make discovery, rivalry, gossip, and sect history primary product hooks
- instrument retention by story-open behavior, replay behavior, and return after discoveries
- enforce an explicit early-game clarity gate: "What happened today?" must be legible in the first view
- make relationship outcomes feel human and consequential, not merely numeric
- require immediate or short-horizon canonical consequences in the founding era before adding wider realm complexity

---

## 3. Release Stage Assessment

### Current stage

Closed Alpha candidate

### Working assessment

| Phase | Assessment | Reason |
|---|---|---|
| Internal Testing | Go | Core systems are stable and deterministic enough for internal testing |
| Closed Alpha | Conditional Go | Strong enough for controlled playtests if operational, authorization, and UX guardrails are enforced |
| Open Alpha | No-Go | Product and operational confidence are not yet broad enough for public exposure |
| Beta | Conditional Go | Likely after retention proof, UX polish, and stronger production validation |
| Version 1.0 | No-Go | Product and operational maturity still lag behind the long-term vision |

### Current release blockers (2026-09-29)

| Priority | Finding | Impact | Next action | Effort |
|---|---|---|---|---|
| P0 | `alembic check` reports broad type/constraint/index drift on a freshly upgraded database; no missing tables remain after revisions `0026`-`0029`. | CI's migration drift gate remains red even though upgrade-to-head now succeeds. | Reconcile legacy ORM/migration contracts or explicitly approve narrowly scoped compare rules; do not disable drift detection globally. | Medium |
| Resolved | Clean PostgreSQL upgrade previously failed at revision `2026_09_15_0019_npc_decision_persistence.py`, which referenced `rival_sects` before a migration created it. | Fresh environment provisioning was blocked. | Fixed pristine path in `0019` and added idempotent revision `2026_09_29_0025` for databases already stamped at `0024`; both paths passed disposable PostgreSQL 16 checks. | Complete |
| Resolved | `scripts/check_forward_only.py` previously failed because revisions `0020`-`0023` lacked policy markers. | The required CI migration-policy step failed. | Added markers; the checker now passes. | Complete |
| Resolved | Refresh token consumption could race before marking `consumed_at`. | Concurrent refresh requests could rotate one token twice. | Row-lock the token, serialize rate-limit bucket creation, and verify one winner/one reuse rejection in PostgreSQL. | Complete |
| Resolved | Production synthetic smoke accepted `chronicle_pending` and date-wide chronicle attempts. | Deployment proof could pass without this run's chronicle. | Status now exposes the persisted run-specific `chronicle_id`; production smoke requires `completed` and a non-empty ID. | Complete |
| P1 | Active staging rehearsal is not available in the local environment; Azure preflight reports no `wuxia-api-staging` app. | Local test success does not establish live worker, outbox, and chronicle health for cohort exposure. | Provision/restore staging API and worker resources, then run and archive the 50-100 user active rehearsal. | Medium; requires Azure access |

Latest validation: 332 backend unit tests, frontend typecheck, focused simulation API tests, concurrent/sequential refresh PostgreSQL tests, and the replay cleanup boundary smoke pass. Clean PostgreSQL upgrade reaches `2026_09_29_0030`; no missing tables remain, but `alembic check` exits nonzero on legacy type/constraint/index drift. Forward-only policy passes with one head. Staging preflight cannot run the rehearsal because `wuxia-api-staging` is absent; no active cohort report exists.

### Decision threshold

Proceed with a controlled alpha only if the team keeps the launch gate strict:

- environment correctness is proven
- admin and internal route authorization boundaries are enforced and verified
- migrations and Postgres lifecycle are validated
- idempotency and replay safety are enforced in production-like conditions
- outbox health, dead-letter handling, and worker readiness are monitored
- daily story surfaces and onboarding are clear enough to make the game legible to players

---

## 4. Product Evolution by Phase

### Phase 1: Foundations

Status: Complete

This phase established the necessary simulation and persistence foundations:

- player and sect persistence
- activity ingestion and momentum-oriented progression catalyst
- event-first simulation and canonical historical state
- core API and local validation foundation

### Phase 2: Person-driven simulation

Status: Complete to Mostly Complete

This phase centered the core emotional systems:

- agents
- memories
- relationships
- competition and rival pressure
- core story generation pathways

### Phase 3: Narrative and identity layer

Status: Mostly Complete

This phase produced the strongest product-facing current direction:

- sect evolution and emergent identity logic
- discovery and drift signals
- chronicle rendering grounded in canonical facts
- notification and read-state surfaces for important world changes

### Phase 4: Alpha product polish and operational proof

Status: In Progress

This is the current gate:

- operational validation
- frontend production-build gate with explicit runtime environment contract
- event-store and outbox health confidence
- frontend product polish and mobile clarity
- daily return story framing
- retention instrumentation and analytics

Sprint 1 closure note (2026-09-18): passed. The canonical founding flow, consequence
framing, server-authored chapter progression, focused backend checks, frontend typecheck,
and Chromium browser acceptance test all pass. Real retention remains a closed-alpha
measurement activity, not a local QA claim.

Sprint 2 closure note (2026-09-18): passed. Person profile milestone summaries, consequence-loop
notification features, and backend decision/consequence retention metrics are in place and verified.

Sprint 3 closure note (2026-09-18): passed. Sect identity trajectory, lineage and school progression
readouts grounded in canonical events, and institution progression signage are in place and verified.

Sprint 4 closure note (2026-09-18): passed. Recognized rival sects, living realm discovery feed,
provincial pressure context cards, and follow-up player decision links are implemented and verified.

Sprint 5 closure note (2026-09-18): implementation and local behavioral validation passed. Public
sect dossiers, legacy milestones, alliance/rivalry world impact summaries, seasonal archive recall,
and canonical turning-point references are implemented. Repeated-return retention still requires
closed-alpha cohort evidence.

Risk remediation update (2026-09-21): local alpha readiness is now automated by
`scripts/local_alpha_readiness_gate.sh`. It validates deployment hardening, the full backend suite,
the production frontend build, and the Chromium browser suite. Server-side BFF routes now use
`FASTAPI_INTERNAL_URL` as the sole backend contract. External staging/Azure rehearsal and live
retention cohorts remain the only unresolved release gates.

### Phase 5: Beta expansion

Status: Planned

This phase should broaden sect identity and social meaning rather than rewrite the core model:

- stronger school and lineage expression
- richer gossip and relational stories
- deeper sect history and archive surfaces
- better narrative continuity over time
- trusted mobile health ingestion through Health Connect and HealthKit with privacy, duplicate prevention, and anti-cheat safeguards

### Phase 6: Version 1.0 expansion

Status: Planned

This phase should deepen world interactivity without losing the core fantasy:

- diplomacy and world systems
- stronger legacy and historical surfaces
- richer sect identity expression
- larger social and political complexity

---

## 5. Current Product Gaps

| Area | Status | Notes |
|---|---|---|
| Masteries | Partial | Good base concept; still not deeply legible to players |
| Enlightenment | Partial | Promising but not yet a strong player-facing pillar |
| Lineages | Partial | Valuable long-term identity and story hook |
| Schools | Partial | Important direction for sect identity |
| Traditions | Partial | Strong long-term identity and retention lever |
| Sect Identity | Partial | One of the best long-term product levers |
| Diplomacy | Missing | Good future expansion, not alpha-critical |
| PvP | Planned | Should not be a near-term alpha priority |
| Realm Systems | Missing | Too large for near-term focus |
| Mobile Health Integration | Planned | Valuable future input layer, but must remain server-authoritative and fraud-resistant |
| Notifications | Mostly Complete | Strong progress, but still needs product polish |
| Historical Archives | Partial | Key to retention and emotional continuity |

---

## 6. Retention Stage Assessment

### Current retention drivers

- daily sect state changes
- relationship consequence and rivalry loops
- discoveries and drift events
- chronicle and gossip surfaces
- personal history across disciples and elders

### Retention risk

The project has the right retention building blocks, but it still needs proof that players return for the social and historical drama rather than just because the system exists.

### Retention target

A player should want to return because they need to know:

- who changed
- what happened in their sect
- what was discovered
- who turned against whom
- what traditions emerged
- what the sect is becoming

---

## 7. Strategic Recommendation

The immediate priority should be product proof, not product breadth.

The team should continue building on the existing architecture and aim to prove the emotional clarity of the core loop before broad feature expansion. This means:

- sharpening daily story surfaces
- improving the player-facing understanding of relationships and identity
- validating operational readiness under realistic conditions
- measuring retention in terms of story consumption and return behavior, not only login count or system throughput

The project is not misaligned with its long-term vision. It is simply still in the middle of proving that the vision feels real and emotionally legible to players.

---

## 8. Recommended next roadmap posture

### Next 30 days

- operational validation and environment correctness
- daily summary product polish
- stronger retention analytics
- UI polish for mobile-first clarity and story-first hierarchy
- final alpha guardrails for mutation safety and worker health
- admin/internal authorization hardening and verification
- scheduler mode wiring verification under deployment-like conditions
- 50-100 user rehearsal for queue-lag and chronicle-latency threshold confidence
- route-level frontend confidence checks for auth, Today, Notifications, and Daily Decisions
- notification-to-Chronicle return flow branded and clarified for the Chronicles of the Unknown experience
- internal Operations route now consumes the canonical operational dashboard for release and runbook visibility
- Operations route repair completed with centralized query-key ownership; legacy malformed duplicate source remains a cleanup item only

### Next 90 days

- sect identity and history visibility improvements
- stronger relationship and gossip surfaces
- more durable story continuity and archive experience
- beta-level onboarding and analytics instrumentation
- architecture and backlog preparation for mobile health sync without making it an alpha launch dependency

### Longer term

- deeper school, lineage, and tradition expression
- broader social and political systems
- higher-order identity and historical continuity
- multi-layered sect culture beyond the initial alpha loop

---

## 9. Final Stage Summary

Chronicles of the Unknown is in a healthy product evolution window:

- strong foundation
- clear fantasy
- compelling simulation identity
- enough backend maturity for controlled alpha testing
- enough product direction to justify continued investment

The project is not yet ready for broad public launch, but it is also not at risk of being a dead-end concept. It has credible alpha potential and a strong long-term direction if the team keeps the core promise intact: the sect must feel alive, and the player must return to discover what happened.
