# Chronicles of the Unknown Principal Project Review (2026-09-08)

## Scope

This review covers product, simulation design, backend architecture, frontend architecture/UX, security, operations, scalability, and retention using repository evidence as of 2026-09-08.

Assumptions:

- This is a repository-grounded review; live production telemetry is not assumed unless represented in committed code/docs.
- The project continues to evolve on existing architecture; this is an evolution roadmap, not a rewrite recommendation.
- AI remains narration-only and does not mutate gameplay state.

---

## Section 1: Current Maturity Scores

| Area | Score (0-10) | Notes |
|---|---:|---|
| Product Maturity | 7.9 | Core fantasy is clear and differentiated; readability and onboarding still need work |
| Backend Maturity | 8.5 | Deterministic simulation, idempotency, replay safety, and worker/outbox patterns are strong |
| Frontend Maturity | 7.2 | Strong route coverage and query architecture; still uneven in role boundaries and route-level polish |
| Architecture Maturity | 8.4 | Clear layering and domain boundaries; some scheduler/runtime wiring drift risk |
| Game Systems Maturity | 7.8 | Relationships/memories/story chains are strong; long-tail systems still partial |
| Security Maturity | 7.7 | Good auth/CSRF/idempotency baseline; admin authorization boundaries need tightening |
| Operations Maturity | 7.4 | Good runbooks/gates; scale and SLO confidence beyond closed alpha is still limited |
| Retention Maturity | 7.1 | Strong narrative hooks, but cohort-grade evidence is still shallow |
| Alpha Readiness | 7.8 | Conditional Go for closed alpha after P0 hardening items |
| Beta Readiness | 6.4 | Conditional No-Go until scale rehearsal and retention proof improve |
| Version 1.0 Readiness | 5.6 | No-Go: requires stronger product proof, scale confidence, and live-ops maturity |

---

## Section 2: Product Review

### Product-Market Fit

Status: Promising for a niche strategy/narrative audience, unproven for broader market.

### Core Fantasy

Status: Strong and coherent.

The core question "What happened today?" is materially present in Chronicles, Notifications, social state, and Sect Evolution.

### Emotional Attachment

Strength: High potential through disciples/elders/rivalries/friendships/history.

Gap: Emotional salience is not yet consistently first in every surface; some screens still read as operational dashboards first.

### Retention Mechanics

Strengths:

- Daily chronicle loop
- Relationship/memory consequence surfaces
- Notification-driven curiosity loop

Weaknesses:

- Return-behavior instrumentation is mostly top-line
- Cohort and story-chain attribution is limited

### Unique Selling Points

- Deterministic simulation truth + AI narrative meaning split
- Emergent sect identity without class selection
- Event-store + replay-safe narrative continuity

### Player Motivations

Current strongest motivations:

- Discover social consequences
- Track sect identity drift
- Read daily narrative continuity

Current weaker motivations:

- Long-term school/lineage mastery identity ownership is still partial

### Competitive Positioning

Relative position: Distinct vs idle/resource-heavy games; adjacent to narrative colony/management games but with stronger deterministic + chronicle framing.

### Strengths

1. Clear, differentiated narrative-management fantasy.
2. Strong AI safety boundary around simulation authority.
3. Event truth can support long-lived narrative trust.
4. Daily cadence aligns with habitual mobile/web return behavior.
5. Sect identity arc is an enduring meta-loop.

### Weaknesses

1. Onboarding to emotional stakes is still light.
2. Some UI surfaces foreground metrics before meaning.
3. Social drama depth varies by route.
4. Long-horizon progression systems are not fully legible yet.
5. Retention analytics granularity is underpowered for optimization.

### Risks

1. Players may perceive a stat dashboard instead of living social history.
2. Alpha feedback can over-index on reliability and miss emotional quality.
3. Insufficient segmentation can misread why users return or churn.

### Recommendations

1. Put the top daily social consequence above all KPI widgets on Today.
2. Add explicit "why this matters" framing in every route header.
3. Add cohort slices for Chronicle-open, relationship-shift viewers, and notification-only users.
4. Track and surface first meaningful relationship event time-to-value.
5. Prioritize emotional clarity over feature breadth in alpha.

---

## Section 3: Backend Review

### Category Status and Scores

| Category | Status | Score |
|---|---|---:|
| Domain Model | Mostly Complete | 8.5 |
| Event Store | Complete | 8.8 |
| Outbox | Mostly Complete | 8.2 |
| Worker Plane | Mostly Complete | 8.1 |
| Story Chains | Partial to Mostly Complete | 7.4 |
| Chronicle Engine | Mostly Complete | 8.0 |
| Authentication | Mostly Complete | 8.2 |
| Replay Safety | Complete | 8.8 |
| Idempotency | Mostly Complete | 8.4 |
| Database Design | Mostly Complete | 8.3 |
| APIs | Mostly Complete | 7.9 |

### Risks

1. Scheduler mode wiring risk can create behavior drift between intended and actual runtime orchestration.
2. Story-chain depth and read models are still uneven versus long-term product expectations.
3. Metrics endpoints can become expensive without query/index pressure-testing at larger user counts.
4. Admin endpoint authorization model relies heavily on key-path controls and needs explicit role enforcement checks.

### Recommendations

1. Add an explicit scheduler mode integration test around dependency wiring.
2. Formalize story-chain read model contracts for detail and causality surfaces.
3. Add query plans/index validation for admin metrics paths at 100+ synthetic user load.
4. Enforce strict admin authorization checks at API boundary, not only in frontend/BFF surfaces.
5. Add deterministic replay scenario suite for composite identity and drift-heavy timelines.

### Technical Debt

1. Legacy compatibility paths around Qi naming still exist and should be gradually retired.
2. Some operational assumptions are documented as target-state rather than as-is runtime behavior.
3. API error contracts are not yet fully normalized across all endpoints.

---

## Section 4: Frontend Review

### Architecture Scores

| Area | Score |
|---|---:|
| Folder structure | 7.8 |
| State management | 8.0 |
| API integration | 7.6 |
| Error handling | 7.4 |
| Authentication flows | 7.7 |

### UX Route Scores

| Area | Score |
|---|---:|
| Dashboard | 7.1 |
| Chronicle screen | 7.6 |
| Agent screen | 7.4 |
| Relationship screen | 7.1 |
| Gossip screen | 7.0 |
| Daily Decisions screen | 7.5 |
| Sect Evolution screen | 7.7 |

### Quality Attribute Scores

| Area | Score |
|---|---:|
| Mobile-first readiness | 7.6 |
| Accessibility | 7.2 |
| Performance | 7.4 |
| Information architecture | 7.1 |
| Design consistency | 7.3 |
| Loading states | 7.5 |
| Error states | 7.4 |
| Offline handling | 5.6 |
| PWA readiness | 6.3 |
| User onboarding | 5.8 |

### Top 10 Frontend Strengths

1. Clear App Router route model for core product surfaces.
2. TanStack Query adoption with centralized query keys and hooks.
3. Centralized mutation and error-path normalization improvements.
4. CSRF/idempotency-aware BFF mutation path.
5. Route-level loading/error boundaries are expanding in high-value routes.
6. Playwright coverage includes auth/session/notification/decision reliability flows.
7. Mobile-usable layouts in key gameplay routes.
8. Operations internal route now has actionable threshold visibility.
9. Notification flow supports batch actions and focused entry points.
10. Consistent typography/color variable usage across major views.

### Top 10 Frontend Weaknesses

1. Dashboard still over-indexes on panels vs strongest narrative moment.
2. Offline-first strategy is minimal.
3. Onboarding and first-session emotional guidance are weak.
4. Role-based access boundaries for admin/internal surfaces are under-specified.
5. Some routes still have compacted one-line TSX patterns that hinder maintenance.
6. Information scent between related routes (chronicle <-> relationships <-> story chains) is improving but incomplete.
7. Accessibility test depth is narrow beyond login criticals.
8. PWA affordances are present but not fully productized.
9. Error messaging style is not fully consistent between routes.
10. Client stack description says Axios, but implementation uses fetch/BFF patterns.

### Top 10 UX Risks

1. "What happened today" may be diluted by operational UI framing.
2. New users may not understand why specific events matter emotionally.
3. Social relationships can feel abstract without stronger cause/effect storytelling.
4. Story chains can appear as metadata unless causality is made tangible.
5. Decision outcomes can feel transactional when not tied to character consequences.
6. Too many low-signal notifications could reduce curiosity.
7. Chronicle quality variance can affect trust in daily return value.
8. Internal/admin screens could leak into player perception if not separated.
9. First meaningful event time may be too slow for casual users.
10. Progression legibility from insight to tradition/identity is not yet obvious in UI.

### Immediate Fixes

1. Emphasize one "today's most meaningful social change" module above metrics.
2. Add route-level context ribbons linking events to relationship and chronicle consequences.
3. Harden admin/internal route guards and affordances.
4. Add consistent empty-state emotional prompts for no-data conditions.

### Alpha-Ready Fixes

1. First-session onboarding that explains the daily emotional loop in 60 seconds.
2. Chronicle -> source event -> relationship chain drilldown continuity.
3. Notification prioritization tiers to reduce fatigue.
4. Accessibility and keyboard pass for all primary route controls.

### Beta Improvements

1. Personalized continuity recap across 3-day and 7-day windows.
2. Social graph and rivalry trajectory views.
3. Better mobile performance and hydration optimization under slow networks.

### Version 1.0 Improvements

1. Advanced archive search and timeline replay.
2. Deep sect identity journals and multi-school historical lenses.
3. Richer shared-world interaction surfaces with strict simulation authority boundaries.

---

## Section 5: Gameplay Review

### Current Systems Assessment

| System | Retention Contribution | Emotional Attachment | Current Feel |
|---|---|---|---|
| Relationships | High | High | Memorable |
| Memories | Medium-High | High | Memorable |
| Goals | Medium | Medium | Transitional |
| Story Chains | Medium-High | High potential | Emerging |
| Chronicles | High | High | Memorable when quality is high |
| Momentum | Medium | Low | Transactional support system |
| Decisions | High | Medium-High | Mixed; strongest when tied to social outcomes |

### Future Systems Assessment

| System | Status | Notes |
|---|---|---|
| Masteries | Partial | Core logic present, player legibility needs work |
| Lineages | Partial | Important for identity depth |
| Schools | Partial | Key long-term differentiation vector |
| Traditions | Partial | Strong retention anchor once surfaced clearly |
| Sect Identity | Partial to Mostly Complete | Strong conceptual and system foundation |

### Determinations

Systems that currently create retention:

- Chronicles
- Relationship shifts
- Discovery-driven notifications
- Sect evolution snapshots

Systems that currently create emotional attachment:

- Rivalries/friendships
- Memory-linked relationship consequences
- Identity drift/discovery storytelling

Systems that currently feel transactional:

- Raw Momentum visibility when detached from narrative consequence

Systems that currently feel memorable:

- Chronicle beats grounded in canonical event change
- Relationship events with clear hooks

---

## Section 6: Retention Review

### Why Players Return Tomorrow

Primary reason: uncertainty plus emotional continuity in social and institutional change.

### Current Retention Hooks

- Daily chronicle open behavior
- Notification of meaningful changes
- Relationship and gossip consequences
- Emerging identity and tradition evolution

### Missing Retention Hooks

1. Explicit unresolved-thread framing that teases tomorrow's stakes.
2. Character continuity recap (what changed for the 3-5 people you care about most).
3. Better archive milestones that reward understanding, not grinding.

### Hook Strength Ratings

| Hook | Strength |
|---|---:|
| Chronicles | 8.4 |
| Rivalries | 7.6 |
| Friendships | 7.4 |
| Gossip | 7.0 |
| Traditions | 7.2 |
| Discoveries | 7.8 |

### Retention Risks

- D1: If first chronicle/social event is weak, users may classify game as passive dashboard.
- D3: Insufficient unresolved social threads can collapse curiosity loop.
- D7: If progression visibility remains numeric-over-narrative, emotional stickiness weakens.
- D30: Without deeper school/lineage/tradition ownership and archive continuity, long-term identity retention may flatten.

---

## Section 7: Security Review

### Coverage

- Authentication: Mostly Complete
- Authorization: Partial (admin boundary tightening needed)
- CSRF: Mostly Complete
- Idempotency: Mostly Complete
- Secrets Management: Mostly Complete
- Frontend Security: Mostly Complete
- API Security: Mostly Complete

### Ranked Risks

1. High: Admin data boundary exposure risk on internal operational surfaces if role checks are not strict enough.
2. Medium: Inconsistent authorization policy expression between frontend middleware and backend admin routes.
3. Medium: Secret and runtime env drift risk between CI/staging/production.
4. Medium: Error contract inconsistency can leak operational details if not normalized.

### Mitigation Steps

1. Enforce explicit admin claims/role checks at backend and BFF boundaries.
2. Add tests for unauthorized access to admin metrics path.
3. Standardize authz decisions and failure contracts (`401` vs `403`) across admin routes.
4. Keep secret references in Key Vault paths only and validate with deployment gates.

---

## Section 8: Operations Review

Operational maturity score: 7.4/10

### Assessment

- Deployment: Mostly Complete
- Monitoring: Mostly Complete
- Alerting: Mostly Complete
- Readiness checks: Mostly Complete
- Replay gates: Mostly Complete
- Worker health: Mostly Complete
- Outbox health: Mostly Complete

### Top Risks

1. Scale behavior beyond closed-alpha assumptions is under-validated.
2. Scheduler-mode/runtime wiring drift can create hidden production behavior differences.
3. Alert thresholds need live tuning with owner runbooks after first alpha cohorts.

### Launch Blockers

1. Admin authorization hardening for operations/internal route access.
2. Scheduler-mode behavior validation under deployment topology.
3. 50-100 user rehearsal with objective queue-lag/latency/dead-letter thresholds.

---

## Section 9: Scalability Review

### Backend Scalability

| Concurrent User Band | Assessment | Main Bottlenecks |
|---|---|---|
| 20 users | Go | None significant beyond standard operations drift |
| 50 users | Conditional Go | Worker cadence and queue lag spikes |
| 100 users | Conditional No-Go | Throughput tuning and query/index pressure need proof |
| 1,000 users | No-Go | DB pool/query pressure and worker parallelism model unproven |
| 10,000 users | No-Go | Requires partitioning strategy, stronger observability SLO regime, and load architecture evolution |

### Frontend Scalability

| Concurrent User Band | Assessment | Main Bottlenecks |
|---|---|---|
| 20 users | Go | Minimal |
| 50 users | Conditional Go | Mostly backend dependency latency |
| 100 users | Conditional Go | API latency sensitivity and cache invalidation pressure |
| 1,000 users | Conditional No-Go | Need stronger CDN/cache strategy and endpoint resilience tuning |
| 10,000 users | No-Go | Requires mature edge caching, perf budgets, and backend scaling confidence |

---

## Section 10: Gap Analysis vs Long-Term Vision

| Capability | Status |
|---|---|
| Masteries | Partial |
| Enlightenment/Insight progression | Partial |
| Lineages | Partial |
| Schools | Partial |
| Traditions | Partial |
| Sect Identity | Partial to Mostly Complete |
| Diplomacy | Planned |
| PvP | Planned |
| Realm Systems | Missing |
| Notifications | Mostly Complete |
| Historical Archives | Partial |

---

## Section 11: Roadmap Review

### Next 30 Days

1. Harden admin authorization boundaries for operational surfaces.
2. Validate scheduler mode wiring and add tests.
3. Execute 50-user deterministic rehearsal with queue/latency/dead-letter thresholds.
4. Improve dashboard emotional hierarchy and first-session onboarding.
5. Add retention cohorts for chronicle-open and relationship-shift behaviors.

### Next 90 Days

1. 100-user rehearsal with remediation loop and SLO baselines.
2. Expand story-chain and archive continuity depth.
3. Build stronger social trajectory views for rivalries/friendships.
4. Formalize incident runbooks and on-call ownership for queue/chronicle failure classes.

### Alpha Roadmap

1. Reliability/security closure.
2. Emotional readability and onboarding closure.
3. Telemetry and retention attribution baseline.

### Beta Roadmap

1. Scale confidence and operational hardening.
2. Social depth and identity continuity.
3. More robust live-backend E2E confidence.

### Version 1.0 Roadmap

1. Shared-world diplomacy/contest expansion through canonical event model.
2. Deep archive + continuity experiences.
3. Long-horizon identity progression polish (lineage, school, tradition).

Prioritization lens:

- Impact: highest for reliability + emotional clarity + authorization hardening.
- Effort: mostly S/M for immediate alpha closure, M/L for beta/v1 systems.
- Retention value: highest for social consequences, unresolved story chains, identity continuity.

---

## Section 12: Go / No-Go

| Stage | Decision | Why |
|---|---|---|
| Internal Testing | Go | Core deterministic and auth/replay patterns are strong |
| Closed Alpha | Conditional Go | Needs admin boundary hardening + scale rehearsal proof |
| Open Alpha | No-Go | Product/ops confidence still too narrow |
| Beta | Conditional No-Go | Needs stronger retention evidence and scale readiness |
| Version 1.0 | No-Go | Requires deeper progression depth and production-scale confidence |

---

## Section 13: Top Recommendations

### Top 10 Backend Tasks

1. Enforce explicit admin role checks on admin metrics paths.
2. Add scheduler mode integration test coverage.
3. Expand replay tests for identity drift/discovery chains.
4. Optimize and benchmark admin metrics query paths.
5. Add stricter API error contract normalization.
6. Harden outbox and worker observability tags for incident triage.
7. Add per-route authorization matrix tests.
8. Continue Qi compatibility retirement in non-critical paths.
9. Add deterministic fixture packs for high-pressure simulation days.
10. Add migration/run-mode smoke gate for scheduler variants.

### Top 10 Frontend Tasks

1. Promote strongest daily social event to top of Dashboard.
2. Add first-session onboarding for emotional loop.
3. Harden admin/internal route guard UX and behavior.
4. Extend accessibility checks beyond login route.
5. Improve cross-route causal navigation between Chronicle/Relationships/Story Chains.
6. Add offline-aware retry messaging patterns.
7. Consolidate route-level empty states with emotional context.
8. Add performance budget checks for mobile devices.
9. Add archive timeline continuity surfaces.
10. Align technical docs with actual fetch/BFF stack usage.

### Top 10 Product Tasks

1. Define "time-to-first-meaningful-change" KPI.
2. Instrument unresolved-thread follow-up opens.
3. Add social consequence summary card in Today.
4. Improve progression legibility from Insight -> Tradition.
5. Add 7-day sect continuity recap.
6. Prioritize rivalry/friendship arc visibility.
7. Add archive milestone achievements tied to understanding, not grind.
8. Define churn hypotheses and test plan by cohort.
9. Add narrative quality acceptance rubric for chronicle outputs.
10. Create player interview protocol for emotional attachment validation.

### Top 10 Retention Tasks

1. Chronicle-open cohort segmentation.
2. Notification interaction cohort segmentation.
3. Relationship-change return attribution.
4. D1/D3/D7/D30 funnel views by narrative engagement.
5. Unresolved-story follow-up notifications.
6. Streak logic tied to meaningful social events.
7. Re-entry summaries for missed days.
8. Personalized "people you care about" panel.
9. Rivalry milestone surfacing.
10. Identity drift/discovery milestone reminders.

### Top 10 Technical Debt Items

1. Remove remaining stale docs about lockfile/idempotency state.
2. Clarify current vs target scheduler architecture docs.
3. Normalize admin auth contract docs and tests.
4. Reduce one-line TSX dense files where still present.
5. Unify API error mapping semantics across frontend and backend.
6. Improve typed route contract consistency.
7. Consolidate duplicated formatting helpers.
8. Add query performance validation docs for metrics endpoints.
9. Tighten env contract docs for CI/staging/prod parity.
10. Keep migration examples current to avoid operator drift.

### Top 10 Features to Delay

1. Full realm system expansion.
2. Broad PvP feature set beyond canonical event constraints.
3. Premium cosmetics/social sharing packages.
4. Large localization breadth expansion.
5. Non-critical framework migrations.
6. Broad UI redesign not tied to retention outcomes.
7. Deep economies unrelated to current emotional loop.
8. Heavy personalization layers before cohort instrumentation matures.
9. Multi-region deployment before single-region SLO confidence.
10. Large-scale content expansions before alpha reliability and retention proof.

---

## Final Output

### 1. Executive Summary

Chronicles of the Unknown has a strong deterministic-simulation foundation and a differentiated narrative-management fantasy. The project is ready for controlled closed alpha after targeted hardening around admin authorization boundaries and scale rehearsal proof. The next phase should optimize emotional readability and retention attribution rather than broad feature expansion.

### 2. Overall Project Score

7.7/10

### 3. Backend Score

8.5/10

### 4. Frontend Score

7.2/10

### 5. Gameplay Score

7.8/10

### 6. Retention Score

7.1/10

### 7. Alpha Readiness Score

7.8/10 (Conditional Go)

### 8. Top Strengths

1. Deterministic simulation integrity and replay safety
2. Strong narrative meaning layer separated from simulation truth
3. Compelling social-emotional game loop potential
4. Operational guardrails and deployment hardening momentum
5. Clear long-term identity progression vision

### 9. Top Weaknesses

1. Admin authorization boundaries need stricter enforcement
2. Scale confidence above closed alpha is not proven
3. Emotional hierarchy in key UI surfaces is inconsistent
4. Retention telemetry granularity is still limited
5. Onboarding to social stakes is underdeveloped

### 10. Recommended Next Sprint

P0 closure sprint:

1. Admin boundary hardening + tests
2. Scheduler-mode wiring validation + tests
3. 50-user deterministic rehearsal + threshold report
4. Dashboard emotional-priority polish
5. Retention cohort instrumentation pass

### 11. Recommended Stop-Building Point Before Launch

Stop adding new gameplay features once:

1. P0 closure sprint passes
2. 7-day stable chronicle/outbox reliability window is achieved
3. Closed-alpha telemetry confirms curiosity-driven daily return signals

Then run stability, balance, and narrative quality tuning only.

### 12. Final Go / No-Go Decision

Closed Alpha: Conditional Go.

Conditions:

1. Enforce admin authorization boundaries for operations/internal routes.
2. Validate scheduler runtime mode behavior in deployment-like environments.
3. Complete 50-user rehearsal with queue/latency/dead-letter thresholds at or under target.
4. Keep the product question centered on "What happened today?" across all primary player surfaces.
