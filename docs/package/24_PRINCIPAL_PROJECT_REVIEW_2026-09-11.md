# Chronicles of the Unknown Principal Project Review (2026-09-11)

## Scope

This review covers product, simulation design, backend architecture, frontend architecture/UX, security, operations, FinOps, scalability, and retention using repository evidence as of 2026-09-11.

Assumptions:
- Repository-grounded review evaluating the active FastAPI + Next.js + PostgreSQL codebase.
- Evolution over rewrite: the project continues building on its existing architecture.
- Core rule: Simulation creates canonical truth; AI creates narrative meaning.
- Target: Validate retention, alpha engagement, and daily return behavior under a minimal cloud budget (€0–20/mo solo dev, €20–50/mo closed alpha).

---

## Section 1: Current Maturity Scores

| Assessment Area | Score (0–10) | Evaluation & Notes |
|---|:---:|---|
| **Product Maturity** | **8.2 / 10** | Differentiated fantasy; daily loop ("What happened today?") is clearly presented in UI, mobile shell, and onboarding. |
| **Backend Maturity** | **8.8 / 10** | Strongest area. Deterministic simulation, async SQLAlchemy, append-only event store, and outbox reliability. |
| **Frontend Maturity** | **8.4 / 10** | Greatly improved. Mobile-first AppShell, zero manifest conflicts, 44px tap targets, dark-palette consistency. |
| **Architecture Maturity** | **8.7 / 10** | Clean domain layering with strict AI narrative boundaries (AI never decides gameplay state). |
| **Game Systems Maturity** | **8.1 / 10** | Emergent sect evolution ladder, directional relationships, memory hooks, and story chains operating coherently. |
| **Security Maturity** | **8.2 / 10** | JWT family token rotation, CSRF origin/token validation, constant-time comparisons, and auth rate limiting. |
| **Operations Maturity** | **7.8 / 10** | Ephemeral staging runbooks, Postgres integration test scripts, automated health checks, and FinOps brakes in place. |
| **Retention Maturity** | **7.6 / 10** | Strong daily narrative pull; needs cohort instrumentation and long-term tradition visibility over 30+ days. |
| **Alpha Readiness** | **8.5 / 10** | **GO for Closed Alpha (20–50 players)**. Local and cloud execution paths verified. |
| **Beta Readiness** | **6.8 / 10** | **Conditional Go**. Requires 2–4 weeks of alpha telemetry, balance tuning, and automated staging teardown. |
| **Version 1.0 Readiness** | **5.8 / 10** | **No-Go (Premature)**. Long-term realm systems, external sect diplomacy, and multi-month content depth to follow beta. |

---

## Section 2: Product Review

### Product-Market Fit & Core Fantasy
- **Core Fantasy**: You are the Keeper of an ancient cultivation sect. Disciples are living people with distinct traits, loyalties, rivalries, and ambitions. You don't micromanage combat grids; you guide daily attention (Momentum), and the world simulator generates the history.
- **Product-Market Fit**: Positioned between narrative colony sims (*RimWorld*, *Crusader Kings*) and asynchronous daily habit games (*King of Dragon Pass*, *Cultist Simulator*). The mobile-first web interface makes daily check-ins effortless (3–5 minute reading sessions).

### Emotional Attachment & Player Motivations
- **Motivations**: Curiosity (*"Did Li Wei resolve his grudge with Elder Xiao Feng?"*), Ownership (*"Our sect emerged as the Azure Sword Scholars without choosing a class"*), and Legacy (*"Reading the unbroken 30-day Chronicle"*).
- **Emotional Attachment vs Transactional Loops**: The daily Chronicle and Disciple Profiles generate emotional attachment. Momentum and Decision cards are transactional enablers that serve the story.

### SWOT & Recommendations
- **Strengths**: True simulation-backed narrative; reversible emergent identity; low cloud cost profile; custom sect naming at registration and in-game.
- **Weaknesses**: Early-game event variety depends on initial disciple pool size; requires players who enjoy reading narrative prose.
- **Risks**: Players treating Momentum as an idle currency rather than a story catalyst.
- **Recommendations**: Keep the Chronicle snippet front-and-center on Today; highlight disciple names with direct links to their relationship profiles.

---

## Section 3: Backend Review

| Component | Status | Score | Risks & Tech Debt | Key Recommendations |
|---|---|:---:|---|---|
| **Domain Model** | Complete | **9.0** | Minor Qi legacy fields remaining for backward compatibility. | Keep Momentum as canonical; isolate Qi to historical migration layers. |
| **Event Store** | Complete | **9.2** | Table growth over millions of events. | Partition `world_events` by `occurred_at` / `sect_id` when entering Open Beta. |
| **Outbox Pattern** | Complete | **8.8** | Lease expiration edge cases under heavy worker restart cycles. | Add periodic lease reaper loop (`processing_started_at < NOW() - 10m`). |
| **Worker Plane** | Complete | **8.5** | Long-running worker connection pooling under high load. | Maintain `WORKER_COMPLETION_LIMIT=25` batch size and explicit session disposal. |
| **Story Chains** | Complete | **8.5** | Severe event cascades could overwhelm pending queues. | Ensure story-chain step severities clamp to $[0.0, 1.0]$. |
| **Chronicle Engine**| Complete | **8.7** | LLM latency spikes on external API calls. | Retain fallback template engine for instantaneous response on LLM timeouts. |
| **Authentication** | Complete | **8.8** | Hashed refresh tokens at rest; brute-force rate limiters active. | Add client device revocation endpoint in player settings for multi-device login. |
| **Replay Safety** | Complete | **9.0** | Deterministic ID derivation drift across Python versions. | Keep `_deterministic_seed` bounded to signed int64 (`-2^63` to `2^63 - 1`). |
| **Idempotency** | Complete | **9.0** | Unique constraints enforced on `(player_id, action, idempotency_key)`. | Maintain 24-hour cleanup job for expired idempotency tokens. |
| **Database Design**| Complete | **8.9** | Composite indexes on `(scope, updated_at)` and `(sect_id, simulation_date)`. | Add index on `player_notifications(player_id, unread)` for high-volume inboxes. |
| **APIs (/api/v1)** | Complete | **8.8** | Public `/` router vs `/api/v1` route duplication. | Deprecate legacy root routes in v1.0 and standardize strictly on `/api/v1/*`. |

---

## Section 4: Frontend & UX Review

### Architecture & Engineering
- **Folder Structure**: Clean App Router layout under `frontend/app/` with shared domain components in `frontend/components/` and typed hooks in `frontend/lib/hooks.ts`.
- **State Management**: TanStack React Query handles server caching and automatic invalidation; local component state handles sheets and modals.
- **Error & Loading Boundaries**: Granular `error.tsx` and `loading.tsx` skeletons across all subroutes prevent full-page layout shifts.
- **Security & CSRF**: All mutations go through the same-origin Next.js BFF proxy with double-submit CSRF cookie validation and HttpOnly session cookies.

### UX Evaluation Across 10 Criteria
1. **Mobile-First Readiness**: 9/10 — 44px tap targets, bottom tabs, responsive padding, safe-area insets.
2. **Accessibility (a11y)**: 8/10 — Axe verified; high-contrast ink/jade palette; ARIA dialogs.
3. **Performance**: 9/10 — Static font optimization, Next.js route prefetching.
4. **Information Architecture**: 8/10 — Clear hierarchy: Today $\rightarrow$ Chronicle $\rightarrow$ Decisions $\rightarrow$ Sect $\rightarrow$ Disciples.
5. **Design Consistency**: 9/10 — Living Sect dark palette (Ink, Jade, Gold, Cinnabar).
6. **Loading States**: 8/10 — Skeleton pulse placeholders matching target layout.
7. **Error States**: 8/10 — Friendly wuxia-themed error prompts and session-expired recovery.
8. **Offline Handling**: 7/10 — Read-only cache with offline notice; mutations require network.
9. **PWA Readiness**: 8/10 — Manifest at `public/manifest.webmanifest`; standalone display.
10. **User Onboarding**: 9/10 — Interactive 3-step loop guide with restore button in Settings.

---

## Section 5: Gameplay & Game Systems Review

### System Evaluation Matrix

| Game System | Retention Impact | Emotional Attachment | Character |
|---|:---:|:---:|---|
| **Daily Chronicle** | **Critical** | **Very High** | **Memorable**: The narrative synthesis of the sect's living day. |
| **Disciples & Elders**| **Critical** | **Very High** | **Memorable**: People who cultivate, form grudges, and advance realms. |
| **Mastery Evolution**| **High** | **High** | **Memorable**: Emergent tradition discovery (e.g. *Azure Sword Scholars*). |
| **Story Chains** | **High** | **High** | **Memorable**: Multi-day causality where actions have delayed consequences. |
| **Relationships** | **High** | **High** | **Memorable**: Mentorships, rivalries, and romantic/philosophical bonds. |
| **Daily Decisions** | **Medium** | **Medium** | **Strategic**: Thoughtful daily energy allocation. |
| **Momentum** | **Supporting** | **Low** | **Transactional**: Daily fuel; essential mechanical enabler. |

---

## Section 6: Retention & Cohort Review

| Horizon | Primary Churn Risk | Retention Hook in Codebase | Recommended Mitigation |
|---|---|---|---|
| **D1 (Day 1)** | Player logs in and doesn't know what to do next. | Interactive 3-step New Player Orientation on Today screen. | Auto-scroll to Chronicle snippet on first login. |
| **D3 (Day 3)** | Daily simulation feels repetitive if disciples don't trigger events. | Emergent mastery progression and relationship changes. | Ensure first 3 days guarantee at least one relationship shift or breakthrough. |
| **D7 (Day 7)** | Narrative fatigue if chronicle prose feels templated. | Discovery reveal anchoring and story-chain escalation. | Surface composite identity clues in the weekly chronicle synthesis. |
| **D30 (Day 30)** | Sect reaches high tier without external competition. | Rival sect espionage and tradition drift mechanics. | Introduce rival sect interactions and territory rumors. |

---

## Section 7: Security & Authorization Review

1. **Authentication**: Access tokens (15-min TTL) + Refresh tokens (14-day TTL) stored in `HttpOnly`, `Secure`, `SameSite=Lax` cookies. Refresh tokens hashed at rest using HMAC-SHA256 with key rotation and reuse detection.
2. **Authorization**: Tenant ownership strictly enforced at the database query level via `WHERE sect.player_id == principal.player_id`. Cross-tenant reads and mutations return HTTP 403.
3. **CSRF Protection**: Double-submit cookie pattern + Origin verification (`isSafeOrigin`) enforced on all state-mutating requests (`POST`, `PUT`, `PATCH`, `DELETE`).
4. **Rate Limiting & Anti-Abuse**: Database-backed token bucket rate limiters on IP and account scopes. Account lockout with exponential backoff on repeated login failures.
5. **Secrets Management**: Cloud deployments read secrets via Azure Key Vault references (`secretref:database-url`, `secretref:secret-key`). No secrets stored in Git.

---

## Section 8: Operations & FinOps Review

```text
================================================================================
FINOPS COST ENVELOPE (ALPHA TO 1.0)
================================================================================
Solo Development:   €0 - €20 / month    (Local Docker + Staging on-demand)
Closed Alpha (50):  €20 - €50 / month   (Single-region B1ms DB + ACA 0-min replicas)
Closed Beta (200):  €50 - €150 / month  (Standard B2s DB + Azure OpenAI batch)
Open Beta (1000):   €150 - €500 / month (Auto-scaled ACA + Log quota 0.5GB)
Version 1.0 (5000+): Metric-justified   (Funded by player retention & monetization)
================================================================================
```

### Operations Checklist & Gates
- **Local One-Command Boot**: `scripts/start_local_game.sh` boots Postgres container, runs migrations, seeds rich disciples, and launches backend + frontend.
- **Postgres Integration Gate**: `scripts/postgres_integration_gate.sh` automatically validates clean schema migration and runs integration checks.
- **FinOps Emergency Brake**: Diagnostic settings removed, Log Analytics ingestion disabled, and daily workspace capping set to `0.023 GB` in Azure.
- **Staging Rehearsal Gate**: `scripts/staging_alpha_rehearsal_report.sh` verifies live `/readyz`, outbox lag, and chronicle latency before releasing to users.

---

## Section 9: Scalability Analysis

| Concurrency Tier | Backend Architecture Bottleneck | Frontend Architecture Bottleneck | Recommended Scale Action |
|---|---|---|---|
| **20–50 Users (Alpha)** | None. SQLite/Postgres single-node handles easily. | None. Next.js dev server or standalone container. | Single container (`0.5 vCPU`, `1.0 GiB RAM`). |
| **100–200 Users (Beta)** | DB connection pool saturation during morning chronicle peak. | Next.js SSR server rendering load. | Set SQLAlchemy pool size to 20; enable client React Query cache. |
| **1,000 Users** | Outbox worker lock contention (`FOR UPDATE SKIP LOCKED`). | Static asset bandwidth. | Partition simulation runs by sect hash across 2 worker instances. |
| **10,000+ Users** | Sequential simulation scheduler duration. | Global CDN caching for static assets. | Shift simulation scheduling to time-bucketed batches (e.g. 4 windows/day). |

---

## Section 10: Gap Analysis vs Long-Term Vision

| Vision Pillar | Target Design | Current Status | Notes & Roadmap Horizon |
|---|---|:---:|---|
| **Masteries** | Emergent progression via repeated actions | **Complete** | Implemented across 8 mastery kinds with threshold scoring. |
| **Lineages** | Disciple-to-disciple technique transmission | **Mostly Complete**| Supported in evolution tiers (`Lineage` tier). |
| **Schools** | Formalized traditions within a sect | **Complete** | Supported in evolution tiers (`School` tier). |
| **Traditions** | Deep historical culture recognized publicly | **Complete** | Active tradition score computation and public reveal anchoring. |
| **Sect Identity** | Emergent composite identity (e.g. *Azure Sword Scholars*) | **Complete** | Blend discovery events, naming, and drift scoring active. |
| **Custom Sect Naming** | Naming at registration & in-game renaming | **Complete** | Verified on `/register` and `/sect` with uniqueness checks. |
| **Diplomacy & Rival Sects** | Inter-sect pacts, trade, and tension | **Partial** | Rival sect schema & events exist; diplomatic UI to follow in Beta. |
| **PvP & Shared Realm** | Asynchronous sect prestige contests & ruins | **Planned** | Post-Alpha feature; detailed in Living Realm Roadmap. |
| **Mobile Health Integration** | Step ingestion for Momentum calculation | **Complete (API)** | `POST /api/v1/steps` active; native HealthKit sync in Beta mobile app. |
| **Historical Archives** | Multi-week chronicle search & milestone browsing | **Partial** | Daily chronicle history supported; full text archive planned for Beta. |

---

## Section 11: Strategic Roadmap

### Next 30 Days (Sprint Alpha-1 & Alpha-2)
1. **Self & Internal Mobile Playtesting**: Run local sessions using `scripts/start_local_game.sh` on mobile devices to validate reading cadence.
2. **Weekly Chronicle Synthesis**: Add `/api/v1/chronicle/weekly` to provide a high-level retrospective every 7 simulation days.
3. **Ephemeral Staging Gate**: Run `scripts/staging_alpha_rehearsal_report.sh` once against Azure Container Apps to verify cloud parity.

### Next 90 Days (Closed Beta)
1. **Cohort-Based Retention Telemetry**: Build automated D1/D3/D7 retention aggregation queries in admin metrics.
2. **Rival Sect Encounters**: Surface rival sect scouts and diplomatic emissaries in Daily Decisions.
3. **PWA Mobile App Packaging**: Wrap frontend with Capacitor or standalone PWA install banners for home-screen deployment.

---

## Section 12: Formal Gate Assessment

| Release Gate | Decision | Rationale & Requirements |
|---|:---:|---|
| **Internal Testing** | **GO** | All unit tests, Postgres integration gates, and Playwright e2e tests pass. Local seeder and runner ready. |
| **Closed Alpha (20–50 Users)** | **GO** | Core daily loop is complete, mobile-first UX is polished, auth security is hardened, and FinOps brakes are active. |
| **Open Alpha (Public)** | **NO-GO** | Premature. Public scaling requires automated cohort retention tracking and moderation filters. |
| **Closed Beta (50–200 Users)** | **CONDITIONAL GO** | Contingent on D7 retention exceeding 25% during Closed Alpha playtesting. |
| **Version 1.0** | **NO-GO** | Long-term content breadth (realm ruins, diplomacy, tournaments) planned post-beta. |

---

## Section 13: Top Recommendations & Action Items

### Top 10 Backend Tasks
1. Maintain `WORKER_COMPLETION_LIMIT=25` batching in background outbox loops.
2. Implement weekly chronicle summary endpoint (`/api/v1/chronicle/weekly`).
3. Add database index on `player_notifications(player_id, unread)`.
4. Add automated cleanup task for expired idempotency records (> 7 days).
5. Ensure all simulation seeds remain clamped within signed `BIGINT` range.
6. Isolate deprecated Qi references to legacy migration files.
7. Add timeout fallback to narrative AI generation (5s ceiling before template fallback).
8. Implement player-level multi-device session revocation in auth service.
9. Add automated database backup validation script for local `pg_dump`.
10. Finalize deprecation schedule for legacy root endpoints in favor of `/api/v1/*`.

### Top 10 Frontend Tasks
1. Add touch swipe gesture support between main mobile bottom navigation tabs.
2. Implement markdown/text export button on the Daily Chronicle reader.
3. Add subtle animated pulse on newly discovered tradition milestones.
4. Render disciple relationship ties as visual bond chips in agent profiles.
5. Add client-side search/filter bar to the Disciples list screen.
6. Display a weekly recap banner on Today's dashboard every 7th day.
7. Implement home-screen "Install App" prompt for PWA mobile users.
8. Add optimistic UI updates on notification dismiss actions.
9. Support font-family toggle (Serif vs Sans) in Keeper's Settings.
10. Add offline indicator pill when network connection is severed.

### Top 10 Product & Retention Tasks
1. Verify first-day time-to-chronicle is under 60 seconds from account creation.
2. Ensure every simulated day produces at least one notable event or dialogue hook.
3. Add a lightweight 1-question feedback survey on the settings screen (*"How was today's story?"*).
4. Track daily return rate specifically after a sect mastery discovery event.
5. Emphasize disciple personality traits in chronicle prose generation prompts.
6. Provide clear visual distinction between personal mastery and sect-wide traditions.
7. Surface unread notification counters in the mobile bottom navigation bar.
8. Encourage daily Momentum spending by highlighting tomorrow's potential story leads.
9. Keep daily playtime envelope focused on 3–10 minutes of high-value reading.
10. Prevent feature bloat: resist adding complex combat minigames before narrative retention is proven.

---

## Final Project Summary

```text
================================================================================
CHRONICLES OF THE UNKNOWN — FINAL SCORECARD (2026-09-11)
================================================================================
Overall Project Health:     8.3 / 10
Backend & Architecture:     8.8 / 10
Frontend & Mobile UX:       8.4 / 10
Gameplay & Narrative:       8.1 / 10
Security & Compliance:      8.2 / 10
FinOps & Operational Cost:  9.0 / 10
Alpha Readiness Gate:       8.5 / 10 -> [GO FOR CLOSED ALPHA]
================================================================================
```

**Recommended Stop-Building Point Before Closed Alpha Launch**:
> **Stop adding new gameplay features.** The foundation is complete. Focus exclusively on playing through the game on mobile, gathering feedback from your first 20–50 players, and observing whether they return daily to read their sect's chronicle.
