# Frontend Evolution Implementation Plan

**Date:** 2026-10-31
**Status:** F01-F04 and F07-F16 implemented and validated locally; F05/F06 token migration and F17 route rollout remain in progress; F18-F20 are implemented and validated locally.
**Scope:** Evolve the existing Next.js frontend toward continuous Figma-to-production iteration without changing product rules, routes, or backend contracts.

## 1. Purpose and Guardrails

This document turns the frontend audit into an incremental engineering backlog. It is subordinate to [`frontend-living-chronicle-implementation-plan.md`](frontend-living-chronicle-implementation-plan.md) for product behavior and to [`docs/design/figma-ai-brief.md`](../design/figma-ai-brief.md) for the approved visual direction.

- Preserve current routes, auth/BFF behavior, CSRF, idempotency, API contracts, canonical-event provenance, and server authority.
- Refactor presentation in reversible slices; do not rebuild the app or introduce a parallel frontend.
- Do not add product concepts, client-side simulation, future-system screens, or unsupported narrative claims.
- Keep offline behavior read-only. Private evidence and expeditions remain uncached.
- Every phase leaves a working application and has a measurable exit gate.

## 2. Target Frontend Architecture

```text
Figma AI design + semantic variables
  -> token source and CSS variables
  -> Tailwind semantic utilities
  -> accessible primitives and variants
  -> domain components
  -> feature view models/selectors
  -> route containers and TanStack Query hooks
  -> API adapters with runtime validation
  -> Next.js BFF and existing FastAPI contracts
```

- **Route container:** owns route parameters, query/mutation orchestration, and navigation.
- **View model:** maps canonical API facts to display labels, status, ordering, and links; it does not invent facts or outcomes.
- **Domain component:** renders people, events, relationships, chronicles, memories, decisions, or evidence from typed props.
- **Presentation component:** handles responsive layout, typography, spacing, theme, and visual states only.
- **Primitive:** buttons, fields, tabs, dialogs, surfaces, status, loading, empty, error, and offline states.
- TanStack Query remains the server-state owner. React state remains transient UI state. Use URL state for shareable tabs/filters; do not add a global game-state store.

## 3. Dependency Graph

```mermaid
flowchart TD
  A[F01 session and offline cache isolation] --> B[Approve one design source of truth]
  B --> C[Semantic token contract]
  C --> D[Tailwind token mapping]
  D --> E[Accessible shared primitives]
  E --> F[AppShell policy/data separation]
  F --> G[Arrival and Today pilot]
  G --> H[Chronicle and People migration]
  H --> I[Identity, Archive, Diplomacy, Settings migration]
  E --> J[390 / 768 / 1280 visual and accessibility gates]
  G --> J
  I --> J
  J --> K[Staged rollout and rollback]
```

**Critical path:** F01 → token contract → primitives → shell separation → Arrival/Today pilot → responsive parity gate. Later screens can migrate in parallel only after the pilot validates the component and view-model boundaries.

## 4. Phased Implementation Plan

### Phase 1: Immediate Stabilization

| Task | Reason | Effort / Risk | Dependencies | Acceptance |
|---|---|---|---|---|
| F01 Session/cache isolation | One service-worker data cache is shared by the origin; logout purges Cache Storage, but the app QueryClient has no explicit reset. | M / High | Session lifecycle and offline policy | Account-switch, logout, expiry, stale-query, multi-tab, and same-account offline tests pass; no cross-account data renders. Detailed plan is in Section 13. |
| F02 Remove invented ETA fallback | Decisions must not promise a time the server did not provide. | DONE 2026-10-28 | No API change | Pre-submit and missing/invalid ETA states show no return time; valid server timestamps render as semantic `<time>`; overdue pending actions do not say “0m remaining”; resolved actions show no return countdown. |
| F03 Remove unsupported narrative fallback | Presentation must not assert unrecorded treaty/Chronicle causes or dispatch timing. | DONE 2026-10-28 | No API change | Chronicle/treaty prose renders only from supplied fields; absent or blank prose has an explicit state; fixed dispatch claims and fabricated treaty outcomes/advice are absent; source links remain. |
| F04 Fix minimum targets and page landmarks | Small controls and nested landmarks create mobile/accessibility debt. | DONE 2026-10-28 | None | Audited primary controls meet 44px targets; form controls retain visible keyboard focus; Historical Sites has one page `<main>`. Focused Playwright matrix passes. |
| F05 Reconcile design docs | Frontend architecture summary must not conflict with the approved visual direction. | DONE 2026-10-28 | Existing owner approval is recorded in `docs/design/figma-ai-brief.md`; no new approval required. | `frontend-alpha.md` states parchment-primary/dark-alternate and points to the Figma brief for exact token values; runtime code is unchanged. |
| F06 Establish route screenshot baseline | Prevent redesign regressions and expose current mobile constraints. | DONE 2026-10-28 | Stable deterministic API fixtures | 13 core screen states captured at 390, 768, and 1280px (39 snapshots); production-server visual test command is wired into CI; Archive requires populated dossier fixture data; local visual runs fail rather than reuse an existing server. |

### Phase 2: Design System Stabilization

Deliver semantic color, spacing, typography, shape, elevation, focus, and motion tokens; map Tailwind utilities to those variables; add accessible component variants; document token naming and theme inheritance. Acceptance: changing the palette and type scale does not require feature-file edits, and both parchment and dark themes pass contrast checks.

### Phase 3: Component Refactoring

Extract presentation from behavior-heavy screens while preserving hooks, mutation functions, query keys, and API responses. Migrate one screen at a time; keep existing components available until parity checks pass. Component classifications and migration steps are in Section 5.

### Phase 4: Frontend Architecture Improvements

- Keep App Router route files thin and preserve existing route paths.
- Separate AppShell presentation from nav configuration, milestone policy, and data queries.
- Introduce feature view-model selectors for Today, People/Profile, Chronicle, Identity, and Archive.
- Validate API responses at adapter boundaries using existing Zod dependency, beginning with Player, Event, Action, and Site data.
- Keep server-state in TanStack Query; keep transient view state local; move only shareable state into the URL.
- Treat middleware as a navigation/UX gate, not an authorization boundary; the BFF and API remain authoritative.

Acceptance: a layout-only change can be made without editing API hooks or domain selectors; route guards, query keys, and auth semantics remain covered.

### Phase 5: Figma AI Readiness

Require Figma handoffs to include semantic variable names, component variants, target breakpoints, loading/empty/error/offline/pending/committed states, interaction transitions, route mapping, and canonical API facts. Do not copy generated markup directly into production. Pilot Figma → tokens → primitives → Arrival/Today presentation → screenshot/behavior gate before migrating other routes.

### Phase 6: Mobile Optimization

Prioritize navigation density, 44px controls, safe-area behavior, long-name wrapping, narrative readability, modal bounds/focus, and first-response reachability. Verify each surface at 390px first, 768px second, 1280px third. Measure bundle/Web Vitals before optimizing performance; do not infer performance from source size alone.

### Phase 7: UX Cleanup

Focus on comprehension, discoverability, hierarchy, and accurate status language. Today should answer what happened, who is involved, what changed, and what the player can do. Keep secondary systems secondary; use one shared vocabulary for available, review-only, pending, committed, failed, unavailable, and offline.

### Phase 8: Future-Proofing Extension Points

Do not implement Historical Sites, Expeditions, Discoveries, Rediscovery, or World History features beyond current supported behavior. Keep extension points limited to typed event/site/evidence view models, status renderers, provenance links, and feature-owned query hooks. Unknown event kinds must render a neutral factual fallback; unsupported concepts remain absent or explicitly unavailable.

## 5. Component Migration Plan

| Component / family | Classification | Rationale and migration strategy |
|---|---|---|
| `components/chronicles/chronicle-section.tsx`, `story-status.tsx`, `interactive-narrative.tsx` | Keep, then refine | Useful shared semantic pieces; map their styles to tokens and add variant/state tests. |
| `components/events/consequence-timeline.tsx` | Keep, then refine | Reusable provenance surface; preserve canonical IDs and participant meaning while extracting style variants. |
| `components/agents/agent-memories.tsx` | Keep, then refine | Feature-bound data hook is reasonable; keep API contract and extract only visual list states. |
| `components/layout/app-shell.tsx` | Refactor | Reused but owns data reads, gates, nav, offline state, and shell; split those responsibilities without changing routes. |
| `components/layout/theme-toggle.tsx` | Refactor | Keep behavior; use shared IconButton and theme tokens; meet minimum target and test hydration/theme persistence. |
| `components/dashboard/dashboard-screen.tsx` and embedded Arrival | Refactor | Extract `TodayContainer`, `TodayViewModel`, `ArrivalLetter`, `Situation`, `PeoplePresent`, `Response`, and `Consequence`; keep mutation/idempotency logic intact. |
| `components/decisions/daily-decisions-screen.tsx` | Refactor | Separate server-backed decision data and mutations from cards/sheet presentation; remove client-authored costs/ETAs. |
| `app/chronicles/page.tsx`, `newspaper-layout.tsx`, `daily-annals.tsx` | Refactor | Keep scroll/newspaper variants as presentation; move selection and event mapping to a feature container/view model. |
| `app/agents/page.tsx`, `components/agents/agent-profile-screen.tsx` | Refactor | Extract roster/profile view models, shared PersonCard, relationship summary, memory list, and event timeline. |
| `components/agents/lineage-map.tsx` | Keep, then refine | Preserve as a specialized visualization; ensure list/timeline alternatives work on mobile and with reduced motion. |
| `components/sect/sect-overview-screen.tsx`, `sect-evolution-screen.tsx` | Refactor | Keep evidence semantics and selectors; separate rendering from evolution/status derivation. |
| `components/archive/archive-screen.tsx`, `memorial-hall.tsx` | Refactor | Split by existing tab/domain boundary; share timeline, record, and status components. |
| `components/diplomacy/diplomacy-screen.tsx`, `landmark-heatmap.tsx` | Refactor | Preserve treaty mutation and map facts; split tabs and remove ungrounded narrative fallbacks. |
| `components/social/social-pages.tsx` | Refactor | Split Relationships and Gossip presentation; keep grounded item derivation in explicit selector functions. |
| `components/notifications/notifications-screen.tsx` | Refactor | Preserve paging/idempotent mutation behavior; extract NotificationRow, BatchToolbar, and pagination primitives. |
| `components/sites/historical-sites-screen.tsx` | Keep behavior, refactor presentation | Preserve online-only owner-scoped facts, pending/blocker state, and result provenance; isolate form and record list. |
| `components/auth/*` and auth route handlers | Keep | Preserve BFF, cookie, CSRF, validation, and refresh behavior; redesign presentation only. |
| `components/onboarding/new-player-guide.tsx` | Keep, then refine | Keep existing guide state/behavior; make layout and typography token-driven. |
| `components/operations/operations-screen-fixed.tsx` | Keep, refactor presentation | Admin-only surface; use shared metric/status primitives, preserve BFF authorization. |
| `components/story-chains/story-chain-screens.tsx` | Refactor | Split index/detail presentation while preserving source event and story-step contracts. |
| `components/section-page.tsx` | Removed in F20 | Language-server references contained only the definition; source, tests, and docs contained no consumer. |
| `frontend/app/**/page.tsx` routes | Keep routes; normalize composition | Preserve every route; convert direct Agents/Chronicles/Settings page composition into thin route containers incrementally. |

## 6. Design System Plan

- **Color:** use the approved semantic roles from the Figma brief for parchment primary and dark alternate; components consume roles, not palette-specific hex values.
- **Spacing:** 4px base scale with named 4/8/12/16/20/24/32/40/48/64px steps; no arbitrary spacing for standard layout gaps.
- **Typography:** semantic roles for narrative, interface, data, display, heading, body, label, and caption; preserve Noto Serif/IBM Plex Sans/IBM Plex Mono.
- **Shape:** small controls 4px, standard cards 8px, sheets 16–24px top radius, badges fully rounded. No accidental `rounded-xl`/`rounded-2xl` drift.
- **Elevation:** define none/raised/dialog tokens; avoid per-screen shadow recipes.
- **Motion/focus:** semantic durations and easing, reduced-motion alternative, consistent focus ring and disabled/loading states.
- **Variants:** CVA variants for intent, size, state, and density; component state is not encoded by arbitrary combinations of Tailwind classes in each page.
- **Icons:** continue Lucide; use icon-only controls only with accessible names and tooltips where needed.

## 7. Figma AI Pipeline

1. Designer produces screen frames and semantic variable names from the approved brief.
2. Engineer maps variables to the token source and records any missing token before component work.
3. Components are assembled from existing primitives/domain components; generated HTML is reference material only.
4. Feature container/view model binds canonical API facts to the new presentation.
5. Run route-specific behavior tests, responsive screenshots, keyboard/reduced-motion checks, and factual-state review.
6. Roll out one route behind the existing route/component boundary; retain rollback until parity acceptance.

A handoff is incomplete without 390/768/1280 frames, interaction transitions, data provenance, unavailable states, and a route/component/API mapping.

## 8. Mobile Priority by Screen

| Screen | First priority | Acceptance |
|---|---|---|
| Arrival | Cast readability and one reachable Continue action | Five names wrap; primary action visible without horizontal scroll. |
| Today | Scene and primary response before secondary panels | At 390px, first response is findable within the first screen or one short scroll; no repeated consequence. |
| Chronicle | Reading comfort and source link | 17px narrative, stable line length, readable controls, no clipping. |
| People | Fast roster scanning and person navigation | Names/roles/behavior fit; list remains usable without relying on lineage visualization. |
| Profile | Long-form story order and evidence links | Memories/relationships/events stack cleanly; links meet 44px target. |
| Identity | Evidence and contested states | No dense desktop-only diagrams; unsupported values remain unavailable. |
| Archive | Browse chronology before secondary dossiers | Tabs wrap/scroll accessibly; selected state is visible and URL-restorable where useful. |
| Diplomacy | Treaty list before visualization | Map is optional; treaty actions and states remain keyboard and touch accessible. |
| Settings | Account/theme controls | Sign-out and theme controls meet target size; no claims for nonexistent preferences. |
| Historical Sites | Roster form and blockers | Site facts and submit state remain readable; no private data enters offline cache. |

## 9. UX Acceptance

- A first-time player can identify the person, current situation, and response without a systems tour.
- Every displayed status maps to canonical server state or is labeled as an interpretation/unavailable value.
- A mutation is not presented as committed before server confirmation.
- Consequence, person, and source event remain connected across Today, Chronicle, People, and Story Thread.
- Secondary tabs do not hide the primary task on mobile.
- Empty, pending, failed, offline, and unavailable states are distinct; failed reads never masquerade as empty data.

## 10. Implementation Backlog

| ID | Title / description | Priority | Effort | Risk | Value |
|---|---|---:|---:|---:|---:|
| F01 | Session and offline-cache isolation; detailed in Section 13. | P0 | M | High | High |
| F02 | Remove fabricated ETA and future-time fallback. | P0 | S | Low | High |
| F03 | Remove unsupported Chronicle/treaty narrative fallbacks. | P0 | S | Medium | High |
| F04 | Reconcile dark/parchment docs and approve one visual source. | P1 | XS | Low | High |
| F05 | Define complete semantic token set. | IN PROGRESS 2026-10-31 | Added CSS roles for colors, ink-panel context, spacing, type, shape, elevation, motion, and focus. | Complete the remaining feature-level role audit and verify contrast in both themes before closing. |
| F06 | Map Tailwind to tokens; prohibit new raw palette literals. | IN PROGRESS 2026-10-31 | Tailwind color, spacing, type, shape, elevation, and motion aliases now resolve through CSS variables. | Legacy raw alpha colors and ad hoc palette values remain in feature components; finish migration and add enforcement before closing. |
| F07 | Add accessible CVA primitives and variants. | DONE 2026-10-28 | Existing CSS-variable roles; no route or API changes. | Shared Button/IconButton/Badge variants are used by ThemeToggle, Notifications, and StoryStatus; visual and focused behavior gates pass. |
| F08 | Separate AppShell data, milestone policy, nav config, and presentation. | DONE 2026-10-28 | No route, API, or query-contract changes. | AppShell query composition, milestone/route policy, and navigation config are extracted into dedicated modules; existing JSX remains the presentation layer. Selector, route-gate, typecheck, build, and visual parity checks pass. |
| F09 | Extract Arrival/Today view model and presentation. | DONE 2026-10-31 | Existing route, API, query, and mutation contracts preserved. | TodayContainer and Arrival presentation are separated from DashboardScreen; `getTodayViewModel` derives canonical scene, people, response, and chapter state. Arrival retry, Today behavior, selector parity, and responsive gates pass. |
| F10 | Use server-owned decision availability/cost/ETA contracts. | DONE 2026-10-28 | M | Medium | High |
| F11 | Add runtime Zod validation at high-use API boundaries. | DONE 2026-10-29 | M | Low | High |
| F12 | Extract People/Profile/Identity selectors and domain components. | DONE 2026-10-29 | L | Medium | High |
| F13 | Split Archive/Diplomacy into feature modules without route/API changes. | DONE 2026-10-29 | No route, API, query, filter, or mutation-contract changes. | Archive Chronicle, Dossier, and Memorial views are extracted; Diplomacy query/mutation orchestration remains in the route while treaty, rival, feed, landmark, and proposal presentation is modularized. Route tests, typecheck, production build, and responsive screenshot parity pass. |
| F14 | Standardize async/loading/empty/error/retry/offline states. | DONE 2026-10-30 | No route, API, query-key, or cache-policy changes; offline writes are blocked and never queued. | Added shared async notices and online status; migrated Archive, Diplomacy, Dashboard, Decisions, Notifications, Historical Sites, Today, Profile, Memories, Daily Annals, Sect Overview/Evolution, and Story Threads. Cached data and empty results remain distinct from read failures. Route/offline tests, typecheck, production build, and 390/768/1280 visual gates pass. |
| F15 | Add route-guard matrix and guest-safe behavior tests. | DONE 2026-10-30 | Middleware and tests share the route-access matrix; no API/auth contract changes. | Guest redirects cover the root and all authenticated route prefixes, including nested examples; Login, Register, Forgot Password, and Session Expired remain guest-accessible. Login return targets are restricted to same-origin paths. Route suite, typecheck, and production build pass. |
| F16 | Add 390/768/1280 screenshot, keyboard, and reduced-motion gates. | DONE 2026-10-30 | Existing responsive baselines retained; reduced motion is explicitly asserted and suppresses continuous animation/transitions. | 39 route screenshots pass at 390/768/1280; reduced-motion behavior passes; keyboard tests activate Archive tabs and the treaty dialog, trap/restore focus, and dismiss with Escape. Typecheck and production build pass. |
| F17 | Migrate one route at a time with screenshot/behavior parity and rollback. | IN PROGRESS 2026-10-30 | Pilot keeps the existing route, API, query, and mutation contracts unchanged; DashboardScreen remains the rollback boundary. | Today/Arrival founding recap derivation is isolated in a pure selector and its presentation is extracted to FoundingRecapPanel. Selector parity, Chapter 6 recap integration, typecheck, production build, and all 44 visual/keyboard/reduced-motion gates pass, including the recap-visible state at 390/768/1280. Continue route-by-route and retain each prior presentation until its parity gate passes. |
| F18 | Publish Figma handoff map: tokens, components, routes, API facts, unsupported states. | DONE 2026-10-30 | Documentation-only; no runtime or API contract changes. | Added a code-linked map for the 21 current routes, runtime token/font mapping, shared components, endpoint/mutation facts, route guards, and unsupported/future concepts. Linked from the Figma brief and docs index; route/source coverage reviewed. |
| F19 | Move shareable tabs/filters to URL state where useful. | DONE 2026-10-30 | Client-only URL state; existing routes, API contracts, and TanStack Query keys remain unchanged. | Archive tab/season/snapshot, Diplomacy tab/region/feed type, and Notifications page/dismissed state now restore from query parameters. Unrelated parameters and the notification event deep link are preserved; transient dialogs stay local. Focused route regressions, typecheck, and production build pass. |
| F20 | Remove only confirmed-unused legacy components/helpers. | DONE 2026-10-31 | One confirmed-unused presentation component removed; no route, API, or runtime contract changes. | Removed `components/section-page.tsx` after language-server and repository-wide source/test searches found no consumers. Unproven candidates remain untouched. |

## 11. Quick Wins

1. F02 remove invented ETA; 2. F03 remove unsupported prose; 3. F04 approve one design source; 4. raise theme-toggle target; 5. raise notification/filter targets; 6. add focus-visible states; 7. fix nested `<main>`; 8. add Historical Sites retry; 9. test route-guard coverage; 10. test milestone gates; 11. capture 390px Today baseline; 12. capture 768px baseline; 13. capture 1280px baseline; 14. ensure safe-area nav clearance; 15. label unavailable values instead of zero; 16. standardize empty/error copy; 17. centralize status color maps; 18. share event-type formatting; 19. URL-sync Archive/Diplomacy tabs; 20. add a Figma route/API handoff template.

## 12. 90-Day Roadmap

| Week | Objective / deliverable | Success criteria |
|---|---|---|
| 1 | Complete F01 and F02/F03 trust fixes. | Privacy and factual-state tests pass. |
| 2 | Reconcile design docs; approve token names/owners. | One canonical design source and semantic token spec. |
| 3 | Tailwind mapping and primitive starter set. | Two themes change without feature-file palette edits. |
| 4 | Responsive/accessibility test harness. | Core-route baselines at 390/768/1280. |
| 5 | Split AppShell policy/data/presentation. | Route/milestone tests pass; layout no longer fetches history. |
| 6 | Extract Arrival/Today view model. | Existing API/mutation behavior unchanged. |
| 7 | Pilot Arrival/Today presentation migration. | Mobile first-response and parity gates pass. |
| 8 | Migrate Chronicle presentation. | Prose/source semantics preserved in each layout. |
| 9 | Migrate People/Profile. | Memory, bond, and source links pass. |
| 10 | Migrate Identity/Archive. | Evidence/contested/unavailable states pass. |
| 11 | Migrate Diplomacy/Settings/Sites. | Mutation, blocker, auth, and mobile checks pass. |
| 12 | Full route/accessibility/performance/rollback gate. | No unresolved P0; release decision documented. |

## 13. F01 Detailed Implementation Plan: Session and Offline-Cache Isolation

### Goal and implementation status

Prevent stale TanStack Query data or service-worker responses from one signed-in account appearing after logout, session expiry, or account change, while preserving read-only offline reflection for the currently verified account. The service worker currently stores user-scoped reads in the shared `wuxia-data-cache-v2`; `getPlayer()` purges on a changed player ID; logout and 401 handling purge Cache Storage. The existing Playwright tests cover cache deletion on expiry, changed player, and sign-out. The app-level QueryClient has a 15-minute `gcTime` and no explicit clear/reset on those transitions.

**Implemented locally:** private API reads now carry the last server-verified player UUID as `x-wuxia-cache-owner`; the service worker caches only exact allowlisted read paths under an owner-specific `wuxia-data-cache-v3-{playerId}` cache. Requests without a valid owner bypass the offline cache. Logout, 401/session expiry, successful login/register, and verified account changes clear the QueryClient and purge old user caches. Other tabs clear private query data and reload when the owner changes. Historical-site/expedition endpoints and unknown API routes remain uncached. Legacy `wuxia-data-cache-v2` is removed on worker activation and purge.

The cache owner is an isolation hint, not an authorization credential. FastAPI/BFF authorization remains authoritative. Cache Storage is only used for read-only reflection; no bearer tokens or mutation responses are cached.

### Design decision

Use one session-data coordinator shared by the app provider, auth transitions, and service worker. Private reads are not enabled until the current player identity is confirmed. Cache keys are scoped to that confirmed player; logout/expiry/account change purges the prior account scope and clears the QueryClient. Keep static app-shell caching separate. Historical-site private data and all mutations remain network-only and uncached. If account-scoped offline caching cannot be proven safe in the first slice, temporarily disable caching of authenticated API responses while preserving static-shell offline access.

### Work sequence

| Step | Work | Effort | Acceptance |
|---|---|---:|---|
| F01.1 Inventory cacheable requests | Replace substring matching with an exact-path allowlist. Exclude site evidence, expedition records, auth/session routes, mutations, and unknown API paths. | DONE | Allowlisted GETs only; private site/expedition and unknown APIs bypass cache. |
| F01.2 Add session-data coordinator | Broadcast purge/reset transitions to the provider-owned QueryClient; ownership is set only after successful authenticated `/api/v1/player`. | DONE | Account changes clear prior private queries; absent owner disables offline API reads. |
| F01.3 Scope service-worker data cache | Use an owner-specific Cache Storage namespace and only match within that namespace. Keep owner IDs as isolation hints, never authorization. | DONE | Offline responses are isolated by UUID owner scope; legacy shared cache is purged. |
| F01.4 Reset state at transitions | Clear private QueryClient data and cached reads on login/register, sign-out, 401/session expiry, account switch, and cross-tab owner change. | DONE | Auth transition and multi-tab regressions pass. |
| F01.5 Preserve offline semantics | Same-owner read-only reflection remains available; mutations and private historical-site evidence remain online-only. | DONE | Same-owner offline read works; ownerless, other-owner, and private-site reads receive no cached response. |
| F01.6 Add regression matrix | Extend `smoke.spec.ts` for expiry, switch, logout, cross-tab query reset, owner-scoped offline data, and uncached endpoints. | DONE | Focused F01 tests: 5 passed; full isolated Chromium suite: 98 passed. |

### Implementation boundaries

- Likely owners: `frontend/app/providers.tsx`, `frontend/lib/purge-user-cache.ts`, `frontend/lib/api-client.ts`, `frontend/lib/api.ts`, `frontend/public/sw.js`, login/register/logout/session handlers, and `frontend/tests/e2e/smoke.spec.ts`.
- No backend contract or migration change is expected. Do not place bearer/refresh tokens in Cache Storage, localStorage, cache names, or service-worker messages.
- Keep `wuxia-data-cache-v2` migration safe: on activation, delete the old shared cache after the new behavior is active; do not leave the old origin-wide cache readable.
- Avoid introducing optimistic query data for session identity. Clear first, resolve identity, then enable private queries.

### Verification evidence (2026-10-28)

- `npm --prefix frontend run typecheck`: passed.
- `node --check frontend/public/sw.js`: passed.
- Focused `smoke.spec.ts` cache/session matrix: **5 passed**.
- F02: frontend typecheck passed; `routes.spec.ts` timing regression: **1 passed** for pre-submit, missing/future ETA, overdue pending action, and resolved action states.
- F03: frontend typecheck passed; focused Today/Chronicle/Diplomacy factual-state route group: **5 passed**, plus a blank-prose Chronicle record regression. Missing Chronicle prose and treaty narratives no longer receive authored fallback claims; the fixed dawn dispatch label and renewal advice are removed.
- F04: frontend typecheck passed; consolidated Playwright matrix: **8 passed**. Covers 44px theme/header, notification, mobile-nav, social-filter, Sect rename, Decision close, treaty proposal close, and expedition form targets; keyboard focus visibility on auth, Sect rename, Memorial Hall search, and Diplomacy fields; and one main landmark on Historical Sites. Removed local outline suppression where it defeated the shared focus ring.
- F05: documentation-only reconciliation. `frontend-alpha.md` now follows the approved parchment-primary/dark-alternate direction and defers exact token values to the Figma brief; `frontend-living-chronicle-implementation-plan.md` already matched. No CSS, component, route, or runtime theme behavior changed.
- F06: added `npm run test:e2e:visual`, an isolated Playwright config using the Docker-equivalent standalone server, deterministic API fixtures, fixed clock/locale/theme, and service-worker blocking. It captures 13 screen states across 390x844, 768x1024, and 1280x900. Archive readiness asserts the populated public dossier so a UUID-route mismatch cannot silently snapshot an empty fallback. The visual server refuses to reuse an existing process. All 39 baselines were generated and a rerun passed **39/39** without snapshot updates. CI runs the visual gate immediately after build and browser installation, before behavioral E2E starts the development server.
- F07: added `lib/utils.ts` (`cn` via clsx/tailwind-merge) and CVA Button, IconButton, and Badge primitives. Migrated ThemeToggle, Notifications controls, and StoryStatus as pilot consumers. Frontend typecheck, focused notification/auth regressions, production build, and the 39-case visual baseline suite passed; no API or route behavior changed.
- F08: extracted AppShell query reads to `app-shell-data.ts`, milestone/route derivation to `app-shell-policy.ts`, and navigation lists to `app-shell-navigation.ts`; the AppShell JSX remains the presentation layer. Added selector parity tests. Focused policy tests passed **2/2**, existing route-gate tests passed **2/2**, typecheck and production build passed, and visual baselines passed **39/39**; routes, API contracts, and query keys are unchanged.
- `CI=1 npm --prefix frontend run test:e2e:chromium -- --retries=0 --reporter=line`: **98 passed**.
- Local playtest frontend was restored at `http://localhost:3000` against the API on port 8000 after isolated Playwright execution.

The non-CI full-suite attempt reused the local playtest server and produced unrelated auth/fixture failures against its API; the isolated CI-mode run is the reported full-suite result.

### Rollout, rollback, and exit

The cache-policy version is `wuxia-data-cache-v3-{playerId}`. If owner scoping or cross-tab behavior fails, disable authenticated API caching and keep the app shell/offline notice only; do not restore the shared cache. F01 exits locally with the recorded tests; staging/shared-device verification remains a release follow-up, not evidence supplied by this local run.

## 14. Implementation Orders

- **Ideal:** F01 → F02/F03 → tokens → primitives → AppShell → Arrival/Today → Chronicle/People → remaining routes → full gates.
- **Fastest visible:** F02/F03 and touch targets → token-map common literals → Arrival/Today pilot → Chronicle; defer deep module splits until each screen migration.
- **Lowest risk:** add tests first → extract without visual changes → migrate one route per release → retain old presentation until parity. This is slower but maximizes rollback options.

## 15. Non-Goals and Avoid

- No full rewrite, router replacement, global store, or new API client framework.
- No copying Figma-generated markup wholesale or creating a second design system beside Tailwind/CSS variables.
- No generic abstraction without at least two real consumers.
- No caching private evidence or adding offline mutation queues.
- No deleting current routes, weakening auth, or moving domain/gameplay authority into React.
- No full migration of every route before the Arrival/Today pilot passes its behavior and responsive gates.
