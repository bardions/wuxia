# Living Realm Roadmap and Implementation Plan

## Section 1: Executive Summary

Companion design reference:

- Momentum, session, progression pacing, and retention fairness details are defined in `docs/package/23_MOMENTUM_SESSION_RETENTION_VISION.md`.

### Overall vision

Chronicles of the Unknown evolves from a single-sect daily loop into a living realm where sects become historical actors across years of simulated time.

Product north star:

- simulation creates truth
- AI creates meaning
- players return to learn what happened, why it happened, and what changed in the realm

### Product evolution strategy

The strategy is additive and architecture-preserving.

- keep the current FastAPI, SQLAlchemy async, PostgreSQL, outbox, and worker-plane model
- expand existing event-first systems instead of building parallel multiplayer subsystems
- keep diplomacy, rivalry, ruins, tournaments, and territory as deterministic event pipelines
- keep AI strictly in chronicle and gossip rendering from canonical state

### Review-backed corrections for the next roadmap window

The 2026-09-18 project review identified the following as the highest-priority gate for the next alpha milestone. These findings are now treated as concrete roadmap requirements, not advisory ideas:

- daily-loop clarity: every first-screen experience must answer "What happened today?" and "Why does it matter?" without requiring technical inspection of event records
- social stakes: relationship outcomes must feel personal, with visible trust, tension, and future leverage rather than generic record updates
- early identity: the founding era must feel like an emergent sect story, not a static checklist or admin dashboard
- no-wait consequence: immediate or short-horizon outcomes must resolve from canonical events so players sense causality on first play
- retention telemetry: track story-open behavior, return-after-event behavior, and relationship growth as measurable alpha signals before broader scope expansion

### Core retention strategy

Retention moves from sect curiosity to realm attachment.

- closed alpha: what happened inside my sect today
- open alpha and beta: what happened between my sect and others
- social beta and 1.0: what legacy did my sect leave in the world

### Alpha release gate derived from review findings

Before expanding the roadmap beyond the founding-era loop, the team must complete the following alpha gates:

1. Daily return clarity
   - the dashboard and first-day experience explain the current story, the relevant people, and the immediate consequence of the player's last decision
2. Relationship legibility
   - each player-visible relationship includes a clear emotional and practical shift, not only a numeric delta
3. Immediate causality
   - all first-session actions produce immediate or near-immediate canonical results, with the UI reflecting the same truth as the server event pipeline
4. Retention instrumentation
   - track chronicle opens, relationship milestone completion, and return-after-consequence metrics
5. Operational stability
   - environment correctness, migration safety, and admin/runtime hardening remain green before any broader public alpha exposure

These gates are now the prerequisite for entering the next major realm-expansion milestone.

## Section 2: Phase Breakdown

### Alpha product-fit correction: Living Chronicle front door

Before adding more realm systems, Alpha must prove that the first five minutes feel like a living
record of people rather than a management dashboard. The owning implementation plan is
`docs/architecture/frontend-living-chronicle-implementation-plan.md`.

The corrected Alpha order is:

1. Chronicle of the Day.
2. People involved and what changed between them.
3. One human response.
4. Immediate canonical consequence.
5. Follow-up person, relationship, discovery, or unresolved question.

The following surfaces are not Alpha front-door priorities: currency optimization, decision
catalog breadth, reputation stars, hidden DNA, affinity meters, operations telemetry, or broad
system navigation.

Required early-game gates:

- Day 1-2: Today and People only.
- Day 3: bonds appear inside People.
- Day 5: affinity is prose only.
- Day 10: Annals appears.
- Day 20: Sect history and nested evolution appear after server-authored discovery.

The Alpha stop-building boundary is now a reliable, emotionally legible daily chronicle with
people, consequences, and history. New systems must not be added ahead of this loop.

## Section 2A: Delivery Sprint Plan

The roadmap below is intentionally narrow and execution-focused. Each sprint is designed to prove one product truth and to close one risk before the team broadens scope.

### Sprint 1 — Founding Era Clarity and Causality

Closure status (2026-09-18): Sprint 1 passed implementation and behavioral QA. Chapter labels
derive only from canonical founding events. The server records decision completion, delayed
return after a consequence, chronicle opens, and relationship-history loads. The latter is
deliberately named as a load signal because the dashboard fetches it automatically; it is not
treated as an intentional relationship view.

Goal:

- prove the opening loop is legible, emotionally grounded, and canonically truthful

Scope:

- first-session action response flow
- daily narrative summary and next-step framing
- immediate consequence handling for founding-era events
- server-authorized chapter progression without fake UI state

Deliverables:

- clear "Today / Consequence / Next move" dashboard pattern
- canonical founder-scene generation after the first decisive response
- per-person story consequence shown on the dashboard and agent profile
- no silent or misleading action state once the backend has already resolved the event

Acceptance criteria:

- the player can explain what happened after the first mission without reading raw event payloads
- every first-session action resolves in one server-authorized event path and is visible in UI immediately after success
- the UI does not claim chapter-progress state that the backend has not written
- QA confirms the first-day loop is understandable in under 2 minutes for a new player

Verification record:

- backend focused tests: passed (25 tests)
- frontend typecheck: passed
- founding-flow Playwright acceptance run: passed (1 test)

### Sprint 2 — Relationship Stakes and Retention Proof

Closure status (2026-09-18): Sprint 2 passed implementation and browser validation.
Person profiles surface milestone summaries linked to canonical events. The notifications inbox
prominently highlights consequence loops and sect impact. The backend metrics service and
admin API track decision completion and return-after-consequence player counts.

Goal:

- turn the sect into a social object players care about returning to

Scope:

- relationship impact surfaces
- relationship timeline and emotional shifts
- daily “people affected today” views
- retention telemetry for story opens and return triggers

Deliverables:

- human-readable relationship change cards
- relationship milestone summaries on person profiles
- notification fan-out focused on social consequence and sect impact
- telemetry for chronicle opens, decision completion, and return-after-event behavior

Acceptance criteria:

- relationship deltas are readable in plain language, not only numerics
- each major consequence names who changed and why it matters
- the system records and reports return-after-action signals for a player cohort
- at least one relationship-driven daily loop can be completed in under 15 minutes without grind

Verification record:

- backend focused tests: passed (12 tests)
- Playwright milestone & consequence-loop acceptance: passed (1 test)
- frontend typecheck: passed

### Sprint 3 — Sect Identity and Meaningful Progression

Closure status (2026-09-18): Sprint 3 passed implementation and browser validation.
Sect trajectory and historical momentum are surfaced with dominant and supporting arts.
Lineage progression ladders visualize the 4-stage path (Individual → Hall → School → Domain).
Progression signage and sect tone provide plain-language institutional identity.

Goal:

- make the sect feel like it is becoming an institution, not a checklist

Scope:

- identity summary and lineage framing
- mastery convergence and meaning surfacing
- sect story continuity across multiple days
- identity-driven narratives that connect to actual play decisions

Deliverables:

- sect identity summary page with clear interpretation of current trajectory
- lineage or school progression readout grounded in canonical events
- emotional storytelling around what changed in the sect over time
- progression signage that helps a player explain their sect to themselves and others

Acceptance criteria:

- the player can state their sect identity direction after 3–5 active sessions
- identity progression is driven by canonical state, not hidden values or UI-only labels
- the identity surface is understandable without a rules doc
- stable players can recognize growth in sect tone, social pressure, and historical momentum

Verification record:

- backend focused tests: passed (114 tests)
- Playwright sect evolution trajectory & progression acceptance: passed (1 test)
- frontend production build: passed

### Sprint 4 — Realm Awareness and Discovery

Closure status (2026-09-18): Sprint 4 implemented and verified.
Recognized rival sects with doctrine, disposition, martial pressure, and latest dispatches are live.
Living realm discovery feed surfaces martial discoveries, rival moves, landmark contests, and rumors
with canonical provenance and direct follow-up action responses.
Backend endpoints `/api/v1/diplomacy/rivals` and `/api/v1/realm/world-feed` are active and tested.

Goal:

- expand the player's world from a sect to a living realm without overwhelming them

Scope:

- rumors and discovery pipeline
- rival or neighboring sect recognition states
- realm journal and historical world pressure
- discovery-driven engagement loop

Deliverables:

- discovery feed with provenance and current state
- recognized rivals, rumors, and world events surfaced to the player
- world-state cards that transform hidden systemic activity into readable player context
- follow-up player decisions that respond to discovered pressure or opportunity

Acceptance criteria:

- active players can name at least 2–3 meaningful sects or pressure sources in the realm
- discovery events create follow-up decisions, not passive noise
- discovery states are understandable in under 30 seconds
- the world feed supports player curiosity without requiring a tutorial

Verification record:

- backend realm routes & world feed tests: passed (4 tests)
- Playwright diplomacy rivals & discovery feed acceptance: passed (2 tests)
- frontend production build: passed

### Sprint 5 — Shared World, Legacy, and Long-Horizon Retention

Closure status (2026-09-18): Sprint 5 implementation and local behavioral validation passed.
The public sect dossier aggregates canonical identity, treaties, landmark influence, event-derived
milestones, and long-horizon recall references. The archive exposes that dossier alongside seasonal
chronicles and memorial history. Real repeated-return retention remains a closed-alpha cohort gate.

Goal:

- make the player's sect matter in a broader historical context and prepare for social-scale systems

Scope:

- public historical identity and public sect dossier
- rivalry/alliance and legacy surfaces
- broader world influence without requiring a second economy
- long-horizon memory continuity

Deliverables:

- public sect history card and recall references
- rivalry or alliance summary with world impact context
- long-term milestone surfaces showing what the sect has become over time
- world-driven retention metrics for repeated return behavior

Acceptance criteria:

- a returning player can understand how the sect changed from previous sessions without reading logs
- legacy surfaces are tied to real player actions and world outcomes
- social and historical friction increases emotional investment without breaking parity
- the feature can be measured as a retention driver rather than just a cosmetic layer

Verification record:

- backend suite: passed (325 tests, 19 skipped)
- public dossier API contract: passed (3 focused tests)
- frontend production build: passed
- full Chromium Playwright suite: passed (32 tests)
- Sprint 5 dossier browser acceptance: passed

### Sprint Exit Rule

No sprint closes as complete until the team verifies:

- the feature improves player understanding of the living world
- the feature creates a stronger return reason than the previous version
- implementation remains canonical, deterministic, and replay-safe
- the player-visible outcome matches server truth

### Phase 1: Alpha Hardening

Goal:

- prove operational reliability and narrative legibility for daily return

Review finding applied:

- the first 20 to 40 hours must feel legible, intimate, and causally grounded before the project expands into wider realm systems

Features:

- stable worker-plane finalization and outbox recovery
- chronicle-first dashboard clarity
- rehearsal throughput gate with threshold report artifacts
- clear "today / consequence / next move" layout for the founding era
- relationship-driven micro-loops that surface trust, tension, and opportunity clearly

Backend work:

- enforce idempotent replay for runs, outbox, and story chains
- preserve retry diagnostics and dead-letter paths
- tighten readiness checks and operational dashboard thresholds
- ensure all first-session actions emit human-readable canonical consequences and status updates

Frontend work:

- prioritize daily chronicle and key social consequences on landing
- improve notification triage and archive access
- make the chosen person, their response, and the resulting shift visible in the player-facing narrative without extra UI hunting

Gameplay work:

- ensure daily events always produce meaningful social context
- tie relationship and decision outcomes to clear emotional and practical consequences
- avoid any tutorial-only state that is not later reflected in canonical world memory

Risks:

- deployment drift across region, secrets, and app names
- the world feels narratively rich but emotionally shallow if relationship stakes remain abstract

Success metrics:

- rehearsal pass rate
- chronicle attempts greater than zero
- readiness green percentage
- D1 return driven by chronicle opens
- relationship milestone completion rate
- percentage of players who can state what changed after their first decision

### Phase 2: Identity Update

Goal:

- make identity progression legible as emergent lineage and school history

Features:

- insight and mastery timeline surface
- lineage and school influence summaries

Backend work:

- extend sect evolution read models with milestone provenance
- add identity drift cause summaries from canonical events
- consider an authenticated Memory interpretation projection from the bounded evidence ledger, preserving competing readings as contested and linking every source to authorized canonical events

Frontend work:

- identity map UI showing progression from disciple to sect identity

Gameplay work:

- increase signal quality between daily decisions and mastery reinforcement

Risks:

- identity screens become stats-only and lose emotional framing
- exposing the Memory interpretation projection before producer contracts and authorization-safe provenance links are stable

Success metrics:

- identity screen weekly active usage
- percentage of players who can name their sect identity trend

### Phase 3: Realm Discovery

Goal:

- introduce world awareness without chat-first dependency

Features:

- rumors, sightings, and recognized-sect cards
- discovery progression states: unknown, rumor, recognition, discovery, contact, relationship

Backend work:

- add realm-gossip event projections by player visibility scope
- add sect recognition state machine per player

Frontend work:

- realm journal feed with discovery filters and provenance links

Gameplay work:

- tie discovery to canonical events like tournaments, expeditions, and diplomacy outcomes

Risks:

- feed noise overwhelms signal

Success metrics:

- number of distinct sects discovered per active player
- follow-up interaction rate on discovered sects

### Phase 4: NPC Sect Expansion

Goal:

- make NPC sects primary world drivers at 80 percent of active sect population

Features:

- NPC sect lifecycle events, policy shifts, and reputation arcs

Backend work:

- scheduled NPC decision cycles using existing worker-plane pattern
- NPC diplomatic stance and rivalry evolution events

Frontend work:

- NPC spotlight cards and historical arcs

Gameplay work:

- ensure NPC actions create opportunities and pressure for players

Risks:

- repetitive NPC behaviors reduce novelty

Success metrics:

- NPC-origin event share
- NPC to player interaction density

### Phase 5: Player Sect Discovery

Goal:

- make player sects discoverable by history, not by chat rooms

Features:

- player sect dossiers, public milestones, rivalry summaries

Backend work:

- privacy-safe projection of public sect history and reputation
- deterministic ranking inputs from canonical events

Frontend work:

- sect profile and compare views with event evidence

Gameplay work:

- recognition pathways through gossip, tournaments, and ruins
- bounded prestige-contest consequences that make recognition legible as recruitment reach without adding a second economy

Risks:

- overexposure of private state

Success metrics:

- cross-sect profile view rate
- rival/follow relationship creation rate

### Phase 6: Social Systems

Goal:

- establish durable social history loops

Features:

- rumor credibility bands
- public favor and debt markers
- envoy and embassy lifecycle

Backend work:

- event schemas for favors, debts, mediation, and stance changes
- read models for social graph visibility

Frontend work:

- social map with trust and rivalry timelines

Gameplay work:

- social consequences from broken pacts, rescues, poaching, and prestige insults

Risks:

- social systems feel abstract without consequences

Success metrics:

- agreement fulfillment rate
- social event re-engagement rate

### Phase 7: Ruins and Expeditions

Goal:

- make ruins the major story engine for discovery, rivalry, and diplomacy

Features:

- ruin lifecycle: discovery, investigation, preparation, expedition, resolution, consequence

Backend work:

- ruin state machine and expedition outcome evaluator
- knowledge artifact and lineage record projections
- design decision resolved (2026-10-12): only qualifying structured canonical events create sites; expeditions never spawn sites; players select eligible expedition members, leader, and strategy, with server-side ownership validation
- production integration is still required: define exact source predicates and site visibility, then persist/authorize ruin selection, team, and leader inputs before invoking the evaluator from the owning worker
- materialize canonical outcome events only after that contract exists
- historical evidence may treat only successful outcomes with recovered structured artifact IDs as knowledge; scheduled action completion, failure, and generic discovery alone do not qualify

Frontend work:

- expedition planner, preparation score explainer, consequence recap
- deliver the site dossier and expedition planner mobile-first for the installable PWA; offline mode may reflect approved public site summaries only, while private evidence and all expedition mutations remain online/server-authoritative

Gameplay work:

- role fit by mastery, tradition, preparation, and relationships

Risks:

- perceived randomness if formulas are opaque

Success metrics:

- expedition participation rate
- post-expedition rivalry/alliance generation rate

### Phase 8: Tournaments and PvP Foundations

Goal:

- launch story-driven PvP without action combat

Features:

- sect tournaments, disciple circuits, doctrine debates

Backend work:

- deterministic bracket resolution from canonical preparation and capability
- event outputs that feed relationships, memories, and gossip

Frontend work:

- bracket viewer with upset narratives and consequence threads

Gameplay work:

- prestige and reputation shifts, not direct power spikes

Risks:

- ladder optimization dominates narrative meaning

Success metrics:

- tournament participation by cohort
- rivalry continuity after tournament cycles

### Phase 9: Influence and Diplomacy

Goal:

- make diplomacy and influence core strategic loops

Features:

- alliances, trade agreements, non-aggression pacts, research unions

Backend work:

- treaty contract model with expiry and breach consequences
- influence map per region and landmark

Frontend work:

- diplomacy console, treaty history, regional influence overlays

Gameplay work:

- peaceful rivalry and political maneuvering as high-value play

Risks:

- excessive UI complexity for solo operators

Success metrics:

- treaty uptake and completion
- influence volatility with readable causal chains

### Phase 10: Version 1.0

Goal:

- ship a stable living-realm experience with long-horizon legacy loops

Features:

- mega ruins, coalition politics, historical archive highlights, seasonal realm arcs

Backend work:

- scale-safe worker partitions and observability baselines
- archive materialization jobs and snapshotting
- persist seasonal snapshots and epoch summaries from canonical event aggregates
- expose authenticated archive and diplomacy read models with replay-safe writes
- schedule snapshot generation from simulated time, not wall-clock assumptions

Frontend work:

- long-range timeline, realm map narrative layers, season recap packages

Gameplay work:

- legacy outcomes and reversible cultural drift, no forced class lock-ins

Risks:

- live ops burden outruns team capacity
- archive and diplomacy projections become demo-only if ORM, migrations, API routes, and worker scheduling are incomplete
- frontend realm surfaces can present historical claims that are not backed by persisted canonical events
- worker throughput and snapshot aggregation can create queue lag as the active sect population grows
- production smoke tests can pass while the register-to-chronicle player loop is broken
- frontend BFF environment, CSRF, refresh, and live-mode contracts can drift across deployment environments

Success metrics:

- D180 and D365 return
- multi-season sect legacy completion rates
- snapshot creation success rate and duplicate-suppression rate
- archive read correctness against canonical event replay
- diplomacy/archive live-mode route success rate
- deployment synthetic daily-loop success rate

### Alpha Integration Rule

The roadmap treats a feature as complete only when it has all of the following:

- deterministic domain behavior
- durable ORM schema and forward-only migration
- application service and worker integration
- authenticated API/read model
- canonical event and outbox/replay behavior
- frontend live-mode contract and focused browser coverage
- operational metric and release-gate evidence

Domain prototypes, demo data, or isolated unit tests may support design exploration but do not satisfy alpha completion.

## Section 3: Masteries Roadmap

Insights:

- micro breakthroughs from repeated context-aligned actions

Enlightenment:

- periodic synthesis milestones from insight clusters over time

Masteries:

- Sword Dao
- Fire Dao
- Beast Dao
- Scholar Dao
- Shadow Dao

Specializations:

- remain bias layers that influence event emphasis and story cadence

Progression design:

1. disciple-level insights
2. repeated reinforcement into proto-mastery
3. mastery stabilization through event and mentorship evidence
4. lineage transmission and school codification
5. tradition reinforcement and sect identity emergence

Design constraints:

- no manual class selection
- reversible drift under sustained counter-signals
- replay-safe deterministic outcomes

## Section 4: Lineages and Schools

Mentor systems:

- mentors provide transmission probability boosts based on trust, compatibility, and time

Disciple systems:

- disciples track learning arc, rivalry pressure, and memory burden

Lineage creation:

- lineage appears when a mastery pattern survives across mentor to disciple chains over threshold windows

School formation:

- schools form when multiple lineages align institutionally and receive repeated sect investment

Natural tradition emergence:

- traditions emerge when schools persist through crises and external pressure, not through menu picks

## Section 5: Traditions and Sect Identity

Emergent traditions:

- generated from sustained practice, event outcomes, and recognized schools

Cultural drift:

- drift events triggered by neglect, defeats, leadership turnover, or ideological shifts

Institutional growth:

- halls, archives, pavilions, and sanctuaries increase tradition durability and propagation

Sect evolution:

- deterministic weighted model over relationships, memories, goals, events, and institutions

Target outcome:

- players naturally conclude identity statements such as Sword-Beast sect without explicit selection

## Section 6: NPC Sects

Discovery mechanisms:

- rumors, sightings, tournament records, expedition traces, diplomatic incidents

Reputation systems:

- doctrinal legitimacy, reliability, ruthlessness, scholarship, and prestige

Rumor systems:

- credibility tiers with source provenance and decay

Historical development:

- NPC sect timelines include founder events, school shifts, alliances, scandals, and collapses

Cross-sect interactions:

- cooperative expeditions, influence contests, treaties, betrayals, and knowledge exchanges

Long-term interest strategy:

- rotate NPC ambitions seasonally
- preserve memory of major incidents
- generate successor crises and reform cycles

## Section 7: Realm Events

Event classes:

- festivals
- disasters
- beast outbreaks
- realm discoveries
- political crises

Frequency strategy:

- weekly local events
- biweekly regional events
- monthly realm headline events
- quarterly mega events

Scaling strategy:

- event intensity scales by active sect count, influence overlap, and unresolved rival pressure

## Section 8: Ruins System

Discovery phase:

- map fragments, rumors, historical records, sightings

Investigation phase:

- translation, reconnaissance, dossier confidence scoring

Expedition phase:

- team selection by mastery fit, tradition alignment, relationships, and preparation completeness

Resolution phase:

- deterministic outcome envelope with success, partial success, setback, or scandal

Examples:

- Sword Tomb
- Beast Sanctuary
- Ancient Library
- Spirit Mine
- Lost Palace

Success formula:

- outcome score = preparation quality plus mastery fit plus tradition affinity plus team cohesion plus knowledge completeness minus risk pressure

Role of traditions:

- improve interpretation, logistics, and resilience during setbacks

Role of masteries:

- increase capability in matching ruin archetypes

Multiplayer interaction:

- cooperative expeditions
- competitive claims
- sabotage and counter-intel events
- post-expedition diplomacy outcomes

## Section 9: Player Discovery

Mechanism:

- players discover others through public events, chronicles, rumors, rankings, and expedition reports

Surfaces:

- emerging powers panel
- known rivals feed
- alliance candidate cards
- historical cross-reference links

No-chat discovery rule:

- discovery progression is evidence-driven and event-driven, not chat directory driven

## Section 10: Diplomacy

Diplomatic actions:

- alliance proposal
- trade agreement
- embassy placement
- non-aggression pact
- rivalry declaration

Participation:

- player sects and NPC sects use the same deterministic treaty model

AI boundary:

- AI narrates diplomatic outcomes after simulation settles canonical state

## Section 11: PvP Foundations

Systems:

- sect tournaments
- disciple tournaments
- doctrine competitions
- prestige rankings

Design rule:

- PvP is simulation-driven and story-driven, not action-driven

Outputs:

- canonical event records
- relationship and memory deltas
- gossip and chronicle follow-ups

## Section 12: Territory and Influence

Domain:

- regions, landmarks, sacred mountains, ruins, trade corridors, archives

Competition model:

- non-binary influence shares with presence, influence, dominance, and control tiers

Story impact:

- territory shifts modify event opportunities, diplomatic pressure, and tradition spread narratives

## Section 13: Retention Strategy

D1:

- first chronicle clarity and one meaningful social consequence

D7:

- recognized rival, one identity signal, and one unresolved thread

D30:

- first lineage or school arc and recurring world counterparties

D90:

- durable tradition pressure, diplomacy memory, and tournament identity

D180:

- regional influence stakes and archive attachment

D365:

- multi-season legacy identity with named historical milestones

## Section 14: Monetization

Allowed:

- sect cosmetics
- chronicle themes
- banners and hall visual kits
- archive presentation upgrades
- historian subscription for deep timeline and comparative history tools

Avoid:

- power sales
- direct progression sales
- pay-to-win advantages in tournaments, diplomacy, or ruins

## Section 15: Mobile Roadmap

Platforms:

- Android Health Connect
- Apple HealthKit

Momentum integration:

- server-authoritative normalization pipeline
- duplicate detection, anomaly checks, and delayed reconciliation

Privacy:

- minimum required data retention
- explicit consent and revocation flows

Anti-cheat:

- source-level trust scoring
- suspicious pattern flags and review queues

Data ownership:

- player export and delete pathways for submitted activity records

## Section 16: Final Roadmap

### 6 month roadmap

Expected features:

- alpha hardening
- identity update
- early realm discovery

Expected team size:

- 1 to 3 core contributors

Expected player count:

- 50 to 300 controlled cohorts

Release criteria:

- stable readiness and replay safety
- chronicle-centered D7 improvement

### 12 month roadmap

Expected features:

- NPC sect expansion
- player sect discovery
- social systems baseline

Expected team size:

- 3 to 6 contributors

Expected player count:

- 500 to 2,000

Release criteria:

- stable social graph projections
- reliable cross-sect narrative loops

### 18 month roadmap

Expected features:

- ruins and expeditions
- tournament and PvP foundations
- early diplomacy and influence overlays

Expected team size:

- 5 to 8 contributors

Expected player count:

- 2,000 to 8,000

Release criteria:

- event volume resilience
- meaningful D90 and D180 lift

### 24 month roadmap

Expected features:

- full influence and diplomacy loops
- realm politics arcs
- version 1.0 legacy surfaces

Expected team size:

- 7 to 12 contributors

Expected player count:

- 8,000 to 25,000

Release criteria:

- long-horizon retention stability
- healthy non-pay-to-win monetization conversion
- trusted historical archive as core product identity

## Implementation Technology Guide

Backend technologies:

- FastAPI async APIs
- SQLAlchemy async ORM
- PostgreSQL for canonical state
- Alembic forward-only migrations
- worker-plane job loops with advisory lock guards and row claims
- event outbox with retry and dead-letter controls

Frontend technologies:

- Next.js App Router
- TypeScript
- Tailwind and shared design tokens
- TanStack Query for API state

LiveOps technologies:

- Azure Container Apps for API and worker runtime
- Azure Container Apps Jobs for migrations
- Azure Key Vault for secrets
- Azure Monitor and Log Analytics for readiness and degradation alerting

AI technologies and constraints:

- Azure OpenAI for chronicle and gossip rendering
- strict post-simulation invocation only
- no AI write authority on gameplay state

Implementation rule:

- extend existing bounded contexts and API contracts
- do not rewrite simulation, event store, worker-plane, or auth architecture