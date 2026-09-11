# Chronicles of the Unknown Product Evolution and Project Stage

## Purpose

This document tracks the current product maturity, architectural readiness, release stage, and next strategic milestones for Chronicles of the Unknown.

It is meant to complement the roadmap, product vision, and execution plan rather than replace them. The goal is to keep product evolution, technical maturity, and launch-readiness aligned in a single source of truth.

## Current Snapshot (2026-09-11)

Project stage: Go for Closed Alpha (20–50 players)

Principal review summary (2026-09-11): the project is architecture-healthy, technically verified, and product-coherent, with a strong backend (8.8/10), greatly improved mobile-first frontend (8.4/10), and strict FinOps cost containment (€0–20/mo solo dev, €20–50/mo alpha). The decision is Go for Closed Alpha, with No-Go for Open Alpha and V1 until retention is empirically measured in user return behavior. See `docs/package/24_PRINCIPAL_PROJECT_REVIEW_2026-09-11.md`.

Recent major capabilities delivered:
- unified mobile-first `AppShell` with 44px touch targets and bottom navigation bar
- interactive 3-step New Player Orientation guide (`NewPlayerGuide`) with Settings restore capability
- custom sect naming at registration (`/register`) and in-game renaming (`PATCH /api/v1/sects/{sect_id}/name`)
- FinOps emergency brake in Azure (Log Analytics capped to minimum quota, staging Postgres stopped when idle)
- local one-command runner (`scripts/start_local_game.sh`) and rich sect seeder (`scripts/seed_local_rich_sect.py`)
- full Playwright e2e test suite (8/8 passing) and 267 backend unit tests passing

---

## 1. Current Maturity Scores

| Area | Score / 10 | Summary |
|---|---:|---|
| Product Maturity | 8.2 | Strong fantasy and retention logic; 3-step daily loop clearly framed in UI and onboarding |
| Backend Maturity | 8.8 | Strongest area in the repo; deterministic safety, outbox leasing, and replay paths are mature |
| Frontend Maturity | 8.4 | Mobile-first AppShell, zero manifest conflicts, responsive layout, dark-palette consistency |
| Architecture Maturity | 8.7 | Strong domain boundaries; strict narrative AI isolation (AI never decides simulation state) |
| Game Systems Maturity | 8.1 | Relationship, memory, story-chain, and emergent sect evolution systems operating coherently |
| Security Maturity | 8.2 | JWT family rotation, CSRF origin/token validation, constant-time comparisons, rate limiters |
| Operations Maturity | 7.8 | Runbooks and gates in place; FinOps cost lock active; ephemeral staging strategy documented |
| Retention Maturity | 7.6 | Strong narrative hooks; daily loop verified; cohort-level return telemetry to follow in alpha |
| Alpha Readiness | 8.5 | Go for controlled Closed Alpha (20–50 players) |
| Beta Readiness | 6.8 | Conditional Go; requires 2–4 weeks of alpha telemetry and balance tuning |
| Version 1.0 Readiness | 5.8 | Foundation is solid; long-horizon depth (ruin expeditions, diplomacy) planned post-beta |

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
