# Closed Alpha Execution Plan

## Purpose

This plan defines the minimum work required to launch a successful closed alpha for 20-50 players and validate the core daily simulation and chronicle retention loop.

## Alpha Vision

Closed alpha exists to validate one product truth above all others:

- players come back because they want to know what happened today in their sect

Activity remains a catalyst. Momentum remains an input. The player-facing destination is the chronicle and the social consequences behind it.

Worker execution design source:
- `docs/architecture/worker-execution-plane-closed-alpha.md`

Scope policy:
- prioritize risk reduction over feature expansion
- ship only what improves chronicle reliability, trust, daily curiosity, and emotional attachment
- postpone non-critical content breadth until after alpha signal quality is proven

## 1. Priority Matrix

Local release-proof automation is available through `scripts/local_alpha_readiness_gate.sh`.
It validates the backend suite, deployment hardening contract, production frontend build, and
Chromium browser suite. It intentionally does not claim to replace Azure/staging rehearsal or
real closed-alpha retention evidence.

The server-side frontend BFF contract is now explicit: authenticated server routes use only
`FASTAPI_INTERNAL_URL`; `NEXT_PUBLIC_API_URL` is not used as a production fallback.

| Item | Impact | Effort | Risk Reduction | Priority |
|---|---|---|---|---|
| ALPHA-01 Dedicated worker loop for simulation and chronicle completions | Very High | M | Very High | P0 |
| ALPHA-02 Outbox drain worker with lag and dead-letter alerts | Very High | M | Very High | P0 |
| ALPHA-03 Auth abuse controls for register/login/refresh | High | M | High | P0 |
| ALPHA-04 Production deploy readiness gate parity with staging | High | S | High | P0 |
| ALPHA-05 Replay idempotency verification for story-chain and sect-evolution events | High | M | Very High | P0 |
| ALPHA-06 Retention telemetry: chronicle open rate, notification interaction, daily return | High | M | Medium | P1 |
| ALPHA-07 Ops dashboards: queue lag, chronicle latency, failure rates | Medium | S | High | P1 |
| ALPHA-08 Notification UX guidance and paging defaults adoption | Medium | S | Medium | P1 |
| ALPHA-09 UTC datetime deprecation cleanup | Low | S | Low | P2 |
| ALPHA-10 Public alpha scale/load rehearsal beyond closed-alpha targets | Medium | L | Medium | P2 |
| ALPHA-11 Emergent founding cast initialization (1 Master, 1 Elder, 3 Disciples) | High | S | High | P1 |
| ALPHA-12 Hidden Sect DNA 21-dimension affinity accumulator & decay engine | High | M | High | P1 |
| ALPHA-13 Dynamic 21-Hall unlock evaluation in daily simulation cycle | High | M | High | P1 |
| ALPHA-14 Split vs Grouped team expedition decision execution | High | M | Medium | P1 |
| ALPHA-15 26-Realm Cultivation Ladder and deterministic combat power curve | High | S | High | P1 |
| ALPHA-16 Cultivation prestige multiplier and prestige-driven recruitment tiers | High | M | High | P1 |
| ALPHA-17 Public prestige contest as a realm-facing decision layer | High | S | High | P1 |
| ALPHA-18 Rival retaliation and counter-intelligence escalation after public pressure | High | S | High | P1 |
| ALPHA-19 Public feud escalation for sustained hostile rivalry | High | S | High | P1 |
| ALPHA-20 Sect conflict escalation for sustained hostile rivalry | High | S | High | P1 |
| ALPHA-21 Realm Discovery & Sect Recognition State Machine (Unknown->Rumor->Recognition->Discovery->Contact->Relationship) | High | M | High | P1 |
| ALPHA-22 Ancient Ruins & Expedition Exploration State Machine (Discovered->Investigating->Prepared->Expedition->Resolved->Exhausted) | High | M | High | P1 |
| ALPHA-23 Story-Driven Sect Tournaments & Deterministic Bracket Resolution (Martial Circuit & Doctrine Debate) | High | M | High | P1 |
| ALPHA-24 Inter-Sect Diplomacy Treaties, Non-Aggression Pacts & Regional Influence Engine | High | M | High | P1 |
| ALPHA-25 Seasonal World Snapshotting, Historical Archive & Diplomacy Console UI | High | M | High | P1 |
| ALPHA-26 Live API and persistence integration for diplomacy/archive | Very High | M | Very High | P0 |
| ALPHA-27 Scheduled seasonal snapshot materialization and replay safety | Very High | M | Very High | P0 |
| ALPHA-28 Full daily-loop deployment proof (register->enqueue->worker->chronicle) | Very High | M | Very High | P0 |
| ALPHA-29 Frontend live-mode contract and Playwright coverage for new realm surfaces | High | M | High | P1 |
| ALPHA-30 Auth identity, frontend environment, and CSRF hardening | High | M | High | P1 |
| ALPHA-31 Worker throughput and multi-user rehearsal | High | M | High | P1 |

## Status as of 2026-09-12

- Backend P0 safety: complete and verified. Durable sect-action idempotency, request-hash conflict detection, Postgres-backed replay behavior, and 268 unit tests are passing.
- Frontend P0 & Mobile overhaul: complete. All primary screens use the unified `AppShell` with mobile bottom tabs, safe-area padding, and 44px tap targets. Playwright E2E smoke tests pass 8/8.
- Onboarding & Orientation: complete. `NewPlayerGuide` interactive 3-step loop guide added and verified.
- Custom Sect Naming: complete. Registration allows optional custom sect name; in-game renaming is available via `PATCH /api/v1/sects/{sect_id}/name`.
- ALPHA-11 Founding Cast: complete for new registration. Each new sect receives exactly 1 Sect Master, 1 Founding Elder, and 3 Disciples; role and latent-affinity provenance is stored in agent traits, and repeated provisioning is idempotent.
- ALPHA-13 Dynamic Halls: core discovery projection complete. A canonical DNA dimension must reach 100 and receive a matching milestone event before its hall discovery event is emitted; discovered halls persist in the identity summary and duplicate unlocks are suppressed.
- ALPHA-15 26-Realm Cultivation Ladder: complete. Deterministic power curve scaling across 26 tiers ($10$ pts Mortal to $1\text{B}$ pts Eternal Sovereign) with exact attribute, mastery, trait, mentor relationship, and seeded PRNG roll ($\pm 5\%$) calculations in `src/wuxia/domain/cultivation/`.
- ALPHA-16 Prestige Scaling & Recruitment Tiers: complete. Scaled prestige gains by realm tier and status multiplier, sect prestige multipliers, and dynamic 5-tier recruitment distribution ladders in `src/wuxia/domain/cultivation/prestige.py`.
- ALPHA-17 Public prestige contests: the next additive layer after split/grouped expeditions is a public contest action that drives recognition pressure, rival attention, and a clear cost/benefit decision without creating a new hidden economy.
- ALPHA-18 Rival retaliation: after prolonged negative relations and espionage or public challenge pressure, rivalry now escalates deterministically into a `retaliation` event that induces counter-intelligence tasks and trust erosion without inventing a parallel combat loop.
- ALPHA-19 Public feud escalation: sustained hostile rivalry now crystallizes into a public `feud` event, raising sect-level honor stakes, relationship drift, and future challenge pressure without detaching from canonical sect history.
- ALPHA-20 Sect conflict escalation: the feud can now resolve into a wider sect `conflict` event when hostility remains severe and public pressure remains high, creating the institutional rupture that becomes the next stage of shared-world retaliation and story pressure.
- ALPHA-21 Realm Discovery & Sect Recognition: complete. Deterministic 6-stage progression state machine (`unknown` -> `rumor` -> `recognition` -> `discovery` -> `contact` -> `relationship`) with visibility accumulation, dossier evolution, and event provenance tracking in `src/wuxia/domain/sect/discovery.py`.
- ALPHA-22 Ancient Ruins & Expedition Exploration: complete. 6-stage ruin lifecycle (`discovered` -> `investigating` -> `prepared` -> `expedition` -> `resolved` -> `exhausted`), knowledge artifact salvage, mentor protection calculations, and deterministic Split vs Grouped outcome evaluation in `src/wuxia/domain/expeditions/`.
- ALPHA-23 Story-Driven Sect Tournaments & Bracket Engine: complete. Deterministic elimination brackets (2, 4, 8 participants) for Martial Circuits and Doctrine Debates, dynamic upset detection, scaled prestige distribution, and social consequence generation in `src/wuxia/domain/tournaments/`.
- ALPHA-24 Inter-Sect Diplomacy Treaties & Regional Influence: complete. Contract lifecycle (`proposed` -> `active` -> `fulfilled` / `breached` / `expired`) across non-aggression pacts, trade agreements, research unions, and defensive alliances, with breach penalty enforcement and deterministic regional landmark dominance mapping in `src/wuxia/domain/diplomacy/`.
- ALPHA-25 Historical Archive, Seasonal Snapshots & Diplomacy Console: complete. Multi-year seasonal snapshotting engine (`spring`, `summer`, `autumn`, `winter`), historical epoch summarization, scheduled worker plane snapshot materialization job, regional landmark dominance chronicle overlays, and full interactive Next.js Diplomacy & Treaties (`/diplomacy`) and Realm Archive (`/archive`) consoles with live/demo data in `src/wuxia/domain/archive/`, `src/wuxia/application/archive_service.py`, `frontend/components/diplomacy/`, and `frontend/components/archive/`.
- ALPHA-26/27 implementation: durable `treaties`, `regional_landmarks`, and `seasonal_realm_snapshots` ORM tables plus forward-only migrations `2026_09_15_0015_realm_archive_diplomacy.py` and `2026_09_15_0016_treaty_idempotency.py` are implemented; authenticated read routes are available at `/api/v1/diplomacy/treaties`, `/api/v1/diplomacy/landmarks`, `/api/v1/archive/snapshots`, and `/api/v1/archive/epoch-summary`; treaty proposals require an `Idempotency-Key`, validate trust, persist a canonical diplomacy event and outbox record, and snapshot writes are idempotent by `simulation_day`; archive counters now derive from canonical events and fulfilled treaties; the worker checks the completed simulation calendar at a configurable 90-day boundary. Local Postgres migration proof is green. Remaining: staging verification and broader live deployment evidence.
- ALPHA-28 deployment proof: production workflow now includes a disposable-account register -> player sect lookup -> simulation enqueue -> worker status polling -> operational dashboard assertion. Staging workflow now supports an explicit `active_rehearsal` dispatch input while retaining shadow-mode burn-in by default.
- ALPHA-29 frontend live coverage: `/diplomacy` and `/archive` now have focused Playwright contract coverage with demo mode disabled at the BFF boundary; frontend typecheck and the focused browser test pass.
- ALPHA-30 hardening: registration/login email identity is canonicalized to lowercase with forward migration `2026_09_15_0017_email_identity_normalization.py`; the frontend uses the server-only `FASTAPI_INTERNAL_URL` contract; production authenticated mutations require explicit origin evidence for CSRF; and live BFF refresh behavior remains covered by the browser regression suite.
- ALPHA-31 persistence and rehearsal hardening: treaty mutation regression paths now have durable idempotency constraints; regional landmark influence shares persist in `regional_landmark_influence` and link to seasonal snapshots; production synthetic proof and opt-in staging active rehearsal are wired in deployment workflows. Azure/GitHub workflow execution remains an external release gate.
- ALPHA-30/31 verification: treaty tests cover trust rejection, missing keys, same-key replay, conflicting payload reuse, canonical diplomacy event creation, and outbox creation; local migration head is `2026_09_15_0019`; backend suite is green (320 passed); frontend typecheck and all 17 Playwright browser tests pass.
- BFF single-flight concurrency: verified via Playwright server-contract test in `frontend/tests/e2e/admin-authorization.spec.ts`, proving 5 concurrent expired-session requests trigger exactly 1 token rotation without race conditions.
- D1/D7 alert thresholds: integrated into `AlertThresholds`, `OperationalDashboard`, and the admin metrics route with `D1_RETURN_RATE` and `D7_RETURN_RATE` alert evaluation.
- NPC population scaling: standalone rehearsal runner `scripts/rehearse_npc_population_cohorts.py` and test suite `tests/unit/application/test_npc_population_rehearsal.py` benchmarked at 50, 100, and 500 sects (>145,000 decisions/sec, <10ms latency).
- NPC decision persistence: `NpcSectDecisionORM` and migration `2026_09_15_0019_npc_decision_persistence.py` persist deterministic NPC decision history linked to canonical events and rival daily records.
- Feud resolution emission: `RivalSectService` deterministically resolves feuds (`public_win`, `public_loss`, `truce`, `long_feud`), materializes canonical `EventORM` and `RivalSectDailyEventORM` rows, updates relations, and feeds the `ChroniclePipeline` narrative with dedicated priority bonuses and agent journal reflections.
- Contest consequence layer: public recognition and rival pressure now project to bounded `local`, `regional`, or `renowned` recruitment reach plus a 1.0x-1.5x prestige multiplier; this remains a read-side consequence of canonical signals.
- FinOps & Cost Controls (verified 2026-10-06): no Log Analytics workspaces are currently visible in the active Azure subscription, and the staging resource group has no Container Apps environment or apps. The staging deployment workflow now refuses deployment unless its environment uses `logs-destination none`, and explicitly disables application telemetry. The previously documented 0.023 GB/day daily cap was not a zero-cost guarantee; any ingestion under a cap may still be billable. Staging Postgres idle-stop and ephemeral staging remain separate cost controls.
- Local Runner & Seeder: complete. `scripts/start_local_game.sh` and `scripts/seed_local_rich_sect.py` enable one-command mobile and desktop local playtesting.
- Overall Alpha Assessment: **CONDITIONAL GO for controlled internal testing; NO-GO for wider 20–50 player exposure until ALPHA-26, ALPHA-27, and ALPHA-28 pass with fresh evidence**.

## 1.1 Alpha Risk Register

The following risks are release-control items, not optional cleanup. New domain models and demo screens do not count as production-complete until they survive persistence, worker execution, API access, frontend live mode, and replay.

| Risk | Area | Severity | Required solution | Release gate |
|---|---|---:|---|---|
| Diplomacy/archive UI calls have no complete verified FastAPI persistence/read path | Backend + frontend | Critical | Add ORM models, forward-only migrations, authenticated read routes, treaty mutation routes, ownership checks, and live contract tests | ALPHA-26 |
| Seasonal snapshot helper is not part of the normal worker tick | Backend | Critical | Schedule snapshots from the simulation calendar every 90 simulated days, persist an idempotency key, and expose created/skipped/failed metrics | ALPHA-27 |
| Archive service can construct projections without durable historical storage | Backend/data | Critical | Persist snapshots and sect records transactionally from canonical event aggregations; remove placeholder counts | ALPHA-26/27 |
| Deployment smoke tests do not prove the player daily loop | Operations/backend | Critical | Add synthetic register -> enqueue -> worker finalize -> chronicle completion -> chronicle read transaction | ALPHA-28 |
| Staging rehearsal/access parity is not continuously proven | Operations | High | Require fresh staging preflight, scheduler mode validation, worker active-mode validation, and threshold report before cohort expansion | ALPHA-28 |
| Worker claims only one simulation run per tick | Backend/scalability | High | Add bounded finalize batching, preserve per-run leases, and benchmark 50/100/500/2,000 simulated sects | ALPHA-31 |
| Mixed-case email lookup can diverge from normalized rate-limit identity | Security/backend | High | Lowercase on write and lookup, migrate existing records, add a functional unique index, and test mixed-case login | ALPHA-30 |
| Frontend production environment contract is ambiguous | Frontend/deployment | Medium | Make `FASTAPI_INTERNAL_URL` the sole server-side BFF contract and remove production ambiguity around `NEXT_PUBLIC_API_URL` | ALPHA-30 |
| New diplomacy/archive screens are primarily demo-backed | Frontend | High | Add live FastAPI contract tests and Playwright flows with the real local backend, not only mocked routes | ALPHA-29 |
| CSRF origin fallback accepts requests with no origin signals | Frontend/security | Medium | Add production strict mode requiring explicit same-origin evidence for authenticated mutations, with telemetry before enforcement | ALPHA-30 |
| Canonical event, daily-rival, tournament, ruin, treaty, and archive records can drift | Backend/data | High | Standardize causation/correlation IDs and require every derived record to reference a canonical event | ALPHA-26/27 |
| First-week experience can expose too many systems at once | Product/frontend | Medium | Gate diplomacy, archive, and regional influence complexity behind the first-week onboarding progression | ALPHA-29 |

## 1.2 Release Gates

The alpha status cannot be promoted by unit tests alone. Before wider closed-alpha exposure, all gates below must be green:

- Fresh staging artifact from `scripts/staging_alpha_rehearsal_report.sh` with `readyz` green, `chronicle_attempts > 0`, zero simulation failures, zero dead-letter backlog, and thresholds within limits.
- Synthetic deployment transaction proves registration, simulation enqueue, worker completion, outbox drain, chronicle persistence, and chronicle read.
- Diplomacy and archive endpoints exist, are authenticated, ownership-safe where applicable, migration-backed, and covered by live-mode API tests.
- Seasonal snapshot scheduling runs from simulated time, is idempotent under worker retry, and is visible in operational metrics.
- Frontend `/diplomacy` and `/archive` pass Playwright tests against a running local FastAPI/Postgres stack with demo mode disabled.
- Mixed-case auth, BFF refresh, CSRF strict mode, and frontend environment contract tests pass.
- Bounded worker throughput is measured and documented for the intended alpha cohort.

### Evidence Required Before Promotion

The 2026-10-31 local review is not a release approval. Backend unit tests pass, but the Ruff/MyPy gates still require repair. Safe import/formatting cleanup does not substitute for type or database integration validation.

| Gate | Evidence to attach | Current review status |
| --- | --- | --- |
| Static quality | Successful CI Ruff and MyPy runs at the reviewed commit | Still failing locally; do not suppress diagnostics or relax strictness to claim completion. |
| Staging daily loop | Environment, revision, timestamp, synthetic transaction and rehearsal threshold report | Not verified in this review. |
| Worker capacity | Dedicated PostgreSQL benchmark with one and multiple workers, batch size, p95 finalization latency, backlog-drain rate, duplicate/failure counts | Not measured. Finalization currently holds the global `worker:run-finalization` advisory lock; additional replicas do not parallelize that stage. Measure before changing lock scope. |
| Character attachment | Consented participant sessions and the recall/comprehension findings from the existing playtest protocol | Not measured. Automated rendering and click counts are not attachment evidence. |

Use a dedicated disposable database for replay/throughput work. `scripts/replay_idempotency_gate.sh` defaults to resetting its local `public` schema; do not point it at a developer or production database with valuable data. No destructive database checks were run in this review.

ALPHA-11 acceptance evidence:

- `tests/unit/application/test_auth_founder_roster.py` verifies the five roles, Foundation/Qi Condensation stages, latent seeds, and idempotent repeat behavior.
- The registration transaction flushes the sect before provisioning agents, so the cast is committed or rolled back with the account and sect.
- No schema migration is required: the existing `agents.traits` JSON field carries role and latent-seed metadata.

ALPHA-13 acceptance evidence:

- `tests/unit/application/test_sect_evolution_service.py` verifies DNA threshold plus milestone gating, hall persistence, and idempotent repeat behavior.
- Hall discoveries are materialized through the existing canonical `EventType.DISCOVERY` path and exposed through the existing sect evolution read model.
- No manual hall selection or construction action was added.

## Status as of 2026-09-08 (Historical)

- Backend P0 safety: green for the current validation set. Durable sect-action idempotency, request-hash conflict detection, and Postgres-backed replay behavior have passed targeted API and integration checks.
- Frontend P0 safety: green for TypeScript compilation in the project Node environment. CSRF and idempotency headers are enforced on the mutation route path and the logout flow is hardened against same-origin mismatch.
- Frontend/BFF admin safety: green for targeted authorization coverage. Missing-session admin dashboard requests now fail locally in the BFF, missing admin-key configuration returns an explicit service error, and approved-principal forwarding is verified in Playwright.
- Scheduler mode wiring safety: green for code and deploy-contract validation. API wiring now honors `SIMULATION_SCHEDULER_MODE`, and staging/production workflows explicitly set `SIMULATION_SCHEDULER_MODE=job` for both API and worker revisions.
- Remaining P0 gate: execute the staging 50-100 user rehearsal and archive its threshold report. The required frontend CI `Frontend Production Gate` now builds with `NEXT_PUBLIC_DEMO_MODE=false` and an explicit `FASTAPI_INTERNAL_URL` value. Runtime Azure configuration remains a release check; frontend lockfile is now present.
- P1 progress: retention telemetry instrumentation is now wired through canonical engagement events for chronicle opens and notification interactions.
- P1 progress: ALPHA-07 operational dashboard and threshold-based alert API view are now available for queue lag, chronicle latency/failure, and retention-signal watch.
- P1 queue: operational dashboard consumption is wired into deploy/runbook checks; broaden route-level confidence for remaining high-risk player flows, tune live alert thresholds from alpha data, and complete a 50-100 user rehearsal with explicit lag/latency/error targets.
- P1 queue: operational dashboard consumption is wired into deploy/runbook checks; broaden route-level confidence for remaining high-risk player flows, tune live alert thresholds from alpha data, and execute `scripts/staging_alpha_rehearsal_report.sh` to produce the threshold report artifact for review.
- P2 queue: continue timezone cleanup and low-risk maintenance after the launch gate is stable.

## 2. Next Sprint (Sprint Alpha-1)

Goal: guarantee daily chronicle delivery reliability and secure basic player/account flows.

Narrative retention goal:

- every simulated day should produce enough explainable change that the next login feels like opening the next chapter of the sect

Committed items:
- ALPHA-01 Dedicated worker loop for simulation and chronicle completions
- ALPHA-02 Outbox drain worker with lag and dead-letter alerts
- ALPHA-03 Auth abuse controls for register/login/refresh
- ALPHA-04 Production deploy readiness gate parity with staging
- ALPHA-05 Replay idempotency verification for story-chain and sect-evolution events

Exit criteria:
- every queued run reaches completed or explicit dead-letter state with observable reason
- outbox backlog and retry growth are visible and alertable
- auth endpoints have practical brute-force friction
- production deployment cannot pass when ready checks fail
- admin/internal route authorization boundaries are enforced in backend and BFF checks
- scheduler mode behavior is verified in deployment-like topology

## 3. Next 3 Sprints

### Sprint Alpha-1

- reliability and security launch gate (ALPHA-01..ALPHA-05)

### Sprint Alpha-2

- alpha telemetry and player loop instrumentation (ALPHA-06, ALPHA-07, ALPHA-08)
- tuning pass for chronicle relevance and notification fatigue

### Sprint Alpha-3

- stabilize from live alpha feedback
- fix top churn and failure causes from telemetry
- complete low-risk cleanup (ALPHA-09)

## 4. Exact Backlog Items

The following are the exact backlog items for minimum closed-alpha launch.

### Existing Product Backlog IDs

- Story 4: daily summary on login
- Story 8: milestone notification for major changes
- Story 17: duplicate activity rejection
- Story 49: deterministic tie-breaking
- Story 58: directional relationship rows
- Story 61: memory continuity
- Story 66: memory source-event linkage
- Story 81: append-only world events
- Story 88: outbox reliability
- Story 91: daily sect chronicle
- Story 96: AI prompt and gameplay isolation
- Story 105: emergent mastery by repeated priorities
- Story 108: hidden affinity thresholds
- Story 110: deterministic mastery derivation
- Story 111: compatible mastery combinations
- Story 113: sustained composite identity emergence
- Story 115: deterministic composite derivation

### Execution Backlog IDs (Operational)

- ALPHA-01 Worker loop deployment and scheduling
- ALPHA-02 Outbox operationalization and alerting
- ALPHA-03 Auth abuse controls
- ALPHA-04 Deployment readiness gate hardening
- ALPHA-05 Replay and idempotency verification gate
- ALPHA-06 Retention telemetry instrumentation
- ALPHA-07 Operations dashboard and alerts
- ALPHA-08 Notification UX and paging rollout
- ALPHA-09 Datetime warning cleanup
- ALPHA-10 Scale rehearsal for post-alpha

## 5. Definition of Done for Each Item

### Story 4
- player sees chronicle summary for previous simulation day
- summary source is canonical events only
- fallback narrative exists when LLM fails

### Story 8
- notification list, summary, acknowledge, dismiss, and batch actions function for owned sect events
- unread behavior is deterministic and persisted per player

### Story 17
- duplicate activity submission is rejected with stable error contract
- no duplicate Momentum accrual from replayed client requests

### Story 49
- deterministic ordering verified in tests for same-day equivalent candidates
- tie-breaking key is stable across replay

### Story 58
- relationship directionality preserved in storage and retrieval
- interaction updates both directional edges as designed

### Story 61
- memory hooks materialize into durable memory rows for relevant relationship outcomes

### Story 66
- memory rows include source_event_id/event linkage for auditability

### Story 81
- world event append path enforces stream version correctness and idempotency behavior

### Story 88
- outbox supports pending, processing, failed, dead_letter, published with retries and backoff
- health snapshot endpoint reports current queue state

### Story 91
- one completed simulation day produces one daily chronicle artifact
- generated chronicle stores token usage and fallback state

### Story 96
- LLM imports and calls remain isolated to storyteller infrastructure module
- CI boundary check passes

### Story 105
- sect mastery state updates from repeated deterministic signals

### Story 108
- threshold stages exist and are applied deterministically

### Story 110
- same signal history yields same mastery outcomes

### Story 111
- compatible mastery combinations can emerge from sustained reinforcement

### Story 113
- composite identities require sustained cross-mastery reinforcement, not one-off spikes

### Story 115
- composite discovery derivation is deterministic and replay-safe

### ALPHA-01
- automated worker process regularly claims queued/failed runs and finalizes chronicle outputs
- stale leases are recoverable without duplicate completion
- run status transitions are observable

### ALPHA-02
- automated outbox drain process with bounded retries and dead-letter handling
- alert triggers for backlog lag, failure rate, and dead-letter growth

### ALPHA-03
- rate limiting and brute-force mitigation on auth endpoints
- audit trails contain enough context for incident triage

### ALPHA-04
- production deployment includes health and readiness gates equivalent to staging
- deploy fails on migration drift or queue readiness failure

### ALPHA-05
- replay tests confirm idempotent behavior for story-chain and sect-evolution discoveries/drifts
- no duplicate canonical events under retry/replay scenarios

### ALPHA-06
- telemetry exists for chronicle open rate, notification interaction, and day-over-day return
- telemetry can distinguish curiosity-driven return from pure resource-collection behavior

### ALPHA-07
- dashboard surfaces operational and retention metrics with alert thresholds, and deploy/runbook smoke checks consume the admin operational-dashboard route

### ALPHA-08
- paging defaults and batch notification semantics are documented and consumed consistently
- dashboard notification entry reaches the canonical inbox route instead of a placeholder anchor
- focused frontend regression covers both the paged inbox batch-action flow and the dashboard entry path

### ALPHA-09
- timezone-aware datetime usage replaces deprecated UTC naive paths in touched modules

### ALPHA-10
- reproducible load rehearsal script and target metrics for >50 players

## 6. Alpha Launch Checklist

- migration head is single and current
- readiness checks pass for database, migration state, and simulation queue health
- worker and outbox processors are running continuously in target environment
- replay/idempotency checks pass for story-chain and sect-evolution event paths
- auth abuse controls enabled and validated
- key player loop endpoints pass focused regression tests
- chronicle fallback path validated under forced LLM failure
- notification read-state and batch endpoints validated end-to-end
- incident triage owner and on-call handoff are documented

## 7. Production Readiness Checklist

- separate migration job is used before API revision cutover
- secrets are delivered via Key Vault and secret references only
- no plaintext secret logging in workflows or app logs
- deployment smoke checks include health and readiness gates
- dead-letter requeue procedure is documented and tested
- dashboard and alert thresholds are configured for queue lag, retry growth, and chronicle failure
- staging rehearsal report exists for the 50-100 user window with explicit PASS/FAIL output for outbox lag, failed messages, dead-letter count, chronicle failure rate, average latency, p95 latency, and simulation failures
- backup and restore/PITR plan validated for PostgreSQL
- rollback procedure for bad revision is documented

## 8. Features That Should Be Postponed

- world interaction expansion stories 101-103
- broader rival sect depth expansion stories 98-100 beyond existing baseline
- additional narrative style/localization breadth stories 92-95
- large content expansion around territories and external strategy map

## 9. Technical Debt That Should Be Postponed

- broad refactor of legacy Qi compatibility paths that are not blocking alpha
- major architecture consolidation beyond required event consistency guardrails
- deep platform cost optimization for scale beyond 50 players
- non-critical framework upgrades unrelated to security or reliability

## 10. Recommended Stop-Building Point

Stop adding new gameplay features once ALPHA-01 through ALPHA-05 are complete and validated, plus Stories 4, 8, 81, 88, and 91 are green in focused regression.

At that point, switch to:
- two-week stability and telemetry cycle
- bug fixing, balance tuning, and chronicle quality calibration only
- no new mechanics unless they directly improve daily return for the core loop
- enforce the CI feature-freeze gate with allowlist, temporary blocklist, and narrow exception file support (`scripts/check_feature_freeze.sh`) for non-expansion focus during the stability cycle

Closed alpha go threshold:
- stable chronicle delivery for at least 7 consecutive simulated days
- no unresolved critical reliability or auth abuse issues
- operational dashboards and alerts active with owners assigned
- authorization and scheduler-mode verification checks remain green after one full rehearsal cycle
- 50-100 user rehearsal report passes via `scripts/staging_alpha_rehearsal_report.sh`
- player sessions can answer "what happened today?" with concrete social or institutional changes
