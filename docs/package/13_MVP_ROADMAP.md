# Product and Feature Roadmap

## Purpose

This roadmap defines the path from closed alpha to long-term product vision. The product is not trying to prove that players will optimize Momentum efficiently. It is trying to prove that players return because they care about what happened in their sect.

Roadmap refactor note:

- this document remains the execution-facing index for near-term delivery
- phase-by-phase product design and implementation depth now lives in `docs/package/22_LIVING_REALM_ROADMAP.md`
- Momentum, session fairness, progression pacing, and retention design now live in `docs/package/23_MOMENTUM_SESSION_RETENTION_VISION.md`
- Relationship-first frontend sequencing now lives in `docs/architecture/frontend-living-chronicle-implementation-plan.md`

## Product positioning

Wuxia is a story-first sect simulation where players return to discover what changed in their world: rivalries sharpened, disciples rose or fell, traditions emerged, and the sect's identity crystallized around moments that mattered. Momentum is the engine, but the product is the living chronicle: a cultivation world that feels active even when the player is away. It is not a spreadsheet, not a fitness tracker, and not a pure resource loop.

## Current Delivery State (2026-09-08)

Minimum closed-alpha execution scope is now captured in:

- `docs/package/18_CLOSED_ALPHA_EXECUTION_PLAN.md`
- `docs/package/19_PRODUCT_EVOLUTION_STATUS.md`

Use those documents as the implementation source of truth for alpha launch sequencing, product stage assessment, DoD, and go/no-go checks.

Current stage: Conditional Go for Closed Alpha.
The product is healthy enough for a controlled alpha under strict operational guardrails, but it is not yet broad public-launch ready.

Execution status against this roadmap:

- Sprint 1 foundations: complete
- Sprint 2 autonomous agents, relationships, memory: complete for MVP depth
- Sprint 3 storytelling and scheduler path: substantially complete, with canonical chronicle pipeline and identity reveal integration in place
- Sprint 4 hardening: in progress, with event-store/outbox reliability, auth ownership checks, and admin observability largely implemented

Recently completed milestones:

- sect evolution domain, persistence, and deterministic scoring
- canonical mastery/composite discovery and drift event materialization
- event-driven chronicle reveal anchoring from canonical identity events
- player notification inbox with persistent acknowledge/dismiss read-state
- notification ergonomics: batch acknowledge/dismiss endpoints and page/page_size defaults
- frontend notification consumption guidance implemented end to end: paged inbox reads, batch acknowledge/dismiss actions, unread summary consumption, and dashboard entry coverage
- admin sect-evolution trend, by-sect comparison, and dashboard endpoints
- SQLAlchemy qi-allocation relationship overlap warning remediation via bidirectional ORM mapping
- dedicated worker runtime and entrypoint implementation for closed alpha execution plane
- staging/prod workflow wiring for dedicated worker app deployment
- staging shadow-mode burn-in automation via CI (`scripts/staging_worker_shadow_burn_in.sh`)
- deployment hardening checklist operationalized as a CI policy gate (`scripts/check_deploy_hardening.sh`) with production readiness smoke checks
- targeted frontend notifications Playwright validation via `npm run test:e2e:notifications` and `scripts/frontend_notifications_e2e.sh`
- retention telemetry instrumentation via canonical engagement events (chronicle opens and notification interactions) feeding daily metrics
- operational dashboard and threshold-based alert API for outbox lag, chronicle latency/failure, and retention signals
- full Postgres replay/idempotency release gate now includes event-store, relationship replay, sect-action idempotency persistence, and story-chain/sect-evolution replay coverage in one command (`scripts/replay_idempotency_gate.sh`)
- alpha feature-freeze stop-building policy is now operationalized as a CI gate with explicit allowlist and blocklist controls, plus temporary exception support for narrow approvals (`scripts/check_feature_freeze.sh`, `.github/alpha-feature-freeze-allowlist.txt`, `.github/alpha-feature-freeze-blocklist.txt`, `.github/alpha-feature-freeze-temp-allowlist.txt`)
- scheduler/runtime mode confidence is now backed by API dependency selection tests, deploy-contract checks, and explicit `SIMULATION_SCHEDULER_MODE=job` workflow wiring for API and worker revisions
- the 50-100 user rehearsal gate now has a concrete staging command and threshold report artifact via `scripts/staging_alpha_rehearsal_report.sh`
- production North Europe bootstrap is now grounded in the live fix path: Azure PostgreSQL password + DSN alignment, `?ssl=require` compatibility, migration rerun, and final readiness validation via `/readyz` and `/healthz`
- early-game emergent progression redesign specified: 5-member starting cast (1 Master, 1 Elder, 3 Disciples), zero upfront hall selection, 21 affinity dimensions (7 Weapons, 8 Elements, 6 Disciplines), 21 emergent unlockable halls, 6-layer disciple combat model, split vs. grouped expedition strategy, and 3-phase early pacing curve (`docs/package/25_EARLY_GAME_EMERGENT_PROGRESSION_SPECIFICATION.md`)
- comprehensive 26-realm cultivation ladder (Mortal to Eternal Sovereign) and cultivation prestige multipliers defined
- prestige-driven recruitment system specified across 5 sect renown tiers ($3\text{--}8$ to $150+$ disciples) with 5 recruit potential tiers and talent affinity preferences
- ALPHA-12 core DNA wiring implemented: the existing `evolution_mastery_states` JSON vector now supports 21 canonical dimensions, and daily sect-evolution processing consumes deterministic latent-affinity signals from agent traits
- ALPHA-12 event/action mapping implemented: canonical training, breakthrough, discovery, diplomacy, espionage, competition, and existing agent actions now reinforce DNA through the current simulation event path
- ALPHA-13 dynamic hall discovery implemented: DNA threshold plus canonical milestone event emits an idempotent hall discovery and persists the discovered hall projection
- Emergent school formation implemented: three matching milestone events after hall discovery persist hall history and emit an idempotent school discovery with provenance
- Emergent tradition formation implemented: three matching school-era milestones persist school history and emit an idempotent tradition discovery with hall and school provenance
- Public recognition reinforcement and cron-style historical drift implemented: recognition-heavy events strengthen school and tradition persistence while routine passes decay the same signal when visibility fades

Next roadmap milestones:

- verify ALPHA-11 roster provisioning through a Postgres-backed registration integration test and local rich-sect seed path
- complete ALPHA-12/13 integration evidence against Postgres, then validate composite sect identity, school drift, and public-recognition persistence in the live simulation loop
- incorporate Split vs. Grouped expedition strategy cards into Daily Decisions (completed in the active daily decision flow)
- execute the 50-100 user staging rehearsal, archive the threshold report, and tune alert thresholds from the observed data

Release ladder after closed-alpha stabilization:

1. Closed Alpha: alpha hardening, 5-member founding roster, emergent 21-affinity DNA tracking, and reliability proof
2. Open Alpha: identity update, dynamic hall unlocks, split/grouped expeditions, and realm discovery
3. Beta: NPC sect expansion, player sect discovery, social systems
4. Social Beta: ruins and expeditions with cross-sect pressure
5. PvP Foundations: tournaments, prestige circuits, doctrine competition
6. Version 1.0: influence, diplomacy, realm politics, and legacy continuity

## Assumptions

- sprint length is two weeks
- one cross-functional team owns backend, design, and infrastructure
- the initial success condition is a playable daily curiosity loop with chronicles, gossip-worthy consequences, and meaningful sect history

## Alpha UX priorities

Alpha UX must prove the game is legible at a glance. The first screen should answer: what happened today? and why does it matter? The product should lead with the daily narrative summary, then reveal supporting context such as gossip, agent conflict, tradition drift, and sect identity shifts. Raw numbers should remain secondary context, never the primary layer.

The UI should not lead with repeated resource rows or admin-style totals. It should lead with the story: major discoveries, rivalry escalation, institution changes, and the people affected.

### UX execution order

The Alpha front door follows this order:

1. Chronicle of the Day.
2. People involved and the tension between them.
3. One human response.
4. Immediate canonical consequence.
5. Follow-up person, relationship, discovery, or unresolved question.

Day 1-2 exposes only Today and People. Day 3 adds bonds inside People. Day 10 adds Annals. Day
20 adds Sect history with evolution nested beneath it. Currency, optimization, hidden DNA, broad
decision catalogs, and operations surfaces are secondary or hidden until the relevant era.

The product-fit gate is passed only when alpha testers describe a living record of people and
consequences rather than a dashboard of available systems.

## Alpha Vision

Alpha should prove that 20-50 players return daily because the sect feels alive while they are away.

Alpha success questions:

- Did something worth reading happen today?
- Can players explain why it happened?
- Do players feel attachment to disciples, elders, rivalries, and emerging traditions?

Alpha should not try to prove fitness retention or deep economy mastery first.

Momentum and session policy for alpha:

- Momentum is optional leverage, not a hard play gate
- baseline daily completion must be possible without step input
- 20 to 30 minutes is the target session envelope; longer sessions should increase understanding and flexibility, not permanent power

## Beta Vision

Beta should expand the story-bearing layers that make sect history feel unique over months:

- stronger institutional rivalry
- visible schools and lineages
- richer gossip and social explanation surfaces
- cross-sect recognition of traditions
- broader inter-sect political pressure
- trusted mobile health ingestion with offline sync, duplicate reconciliation, and anti-cheat safeguards

## Sprint 1

### Theme

Foundations: daily curiosity loop, sect core, progression catalyst, and baseline persistence.

### Deliverables

- player and sect persistence
- activity ingestion for walking, running, cycling, workouts
- Momentum generation and basic allocation as progression catalyst, not primary payoff
- baseline API endpoints
- local development environment and CI foundation
- sect identity and emergent mastery design notes
- mastery combination and composite identity notes

### Acceptance Criteria

- a player can create or load a sect
- activity can be submitted and converted into Momentum
- Momentum can be allocated into at least two sinks
- database schema can be created and migrated locally
- engineers can run core tests in a consistent environment

### Risks

- auth model implemented; remaining risk is operational policy hardening (session analytics, incident response)
- schema churn before migration discipline is established
- real-world activity normalization may require later rebalancing

## Sprint 2

### Theme

Autonomous agents, relationships, and memory.

### Deliverables

- agent lifecycle implementation
- perception, evaluation, decision, and action flow
- relationship scoring and type transitions
- memory creation, replay, and decay
- event generation for training, exploration, conflict, and breakthrough

### Acceptance Criteria

- a sect-day can simulate multiple agents deterministically
- at least one relationship transition can be observed in tests
- memories affect future action scoring
- events are persisted for all meaningful agent actions

### Risks

- agent simulation performance may degrade with too-large perceptions
- relationship and memory tuning can become noisy without good thresholds
- emergent mastery combinations can feel arbitrary if thresholds are too low

## Sprint 3

### Theme

Storytelling, reports, rival sect pressure, and cross-player interaction.

### Deliverables

- daily chronicle generation
- gossip and rumor surfacing for social tension
- journal and dialogue prompt strategy
- rival sect domain model and daily event generation
- cross-player sect interaction layer for diplomacy, trade, espionage, and prestige contests
- daily report view model
- background scheduling for sect-day runs

### Acceptance Criteria

- a completed sect-day produces a readable chronicle that answers what happened and why it matters
- rival sect events appear in daily output
- a player sect can participate in structured interaction with other players' simulations or sects without breaking deterministic state rules
- story generation is non-blocking relative to deterministic state changes
- batch jobs can run daily simulation from a scheduler entrypoint

### Risks

- Azure OpenAI cost could spike if prompt budgets are not enforced
- rival sects can feel shallow if only narrative and not systemic

## Sprint 4

### Theme

MVP hardening for production and commercial test readiness.

### Deliverables

- Azure deployment baseline
- auth and authorization
- monitoring and alerts
- onboarding documentation
- first pass retention metrics and live-ops dashboards
- first pass daily curiosity and chronicle-consumption telemetry
- event-store and outbox hardening with dead-letter operations
- daily KPI endpoint for simulation and AI-cost metrics

### Acceptance Criteria

- staging deployment works end to end
- all write endpoints are authenticated and ownership-checked
- daily simulation failures are observable and retryable
- a new engineer can set up the project in one day

### Risks

- operational polish can consume feature bandwidth
- without strong telemetry, tuning feedback will be weak

## MVP Exit Criteria

- one player can return for daily chronicles, discoveries, and gossip rather than resource totals alone
- agents act autonomously and create persistent world history
- relationships and memories visibly matter
- events reliably produce readable daily reports
- Azure-hosted staging environment is stable enough for internal playtests
- sect evolution can be derived from repeated behavior without manual mastery selection
- individual achievement can plausibly propagate into lineage, school, tradition, and sect identity over time
- mastery combinations can emerge from repeated cross-trait behavior without manual combo selection
- players can review and clear major sect evolution discovery/drift notices via a persistent inbox read model