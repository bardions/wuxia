# Alpha Frontend Architecture and Design System

## Scope

The Alpha frontend lives in `frontend/` and is a Next.js 15 application for the Chronicles of the Unknown player experience. Its primary product question is **What happened today?** The daily chronicle and the people involved are the first viewport; Momentum, sect identity, memories, notifications, and story chains provide secondary context around canonical events.

The relationship-first redesign is specified in
`docs/architecture/frontend-living-chronicle-implementation-plan.md`. Alpha success is measured by
whether players understand people and consequences, not whether they discover or optimize every
system surface.

The `/notifications` route is the return surface for “what changed while you were away”; `/chronicles` remains the deeper reading surface and primary retention feature.

The internal `/operations` route consumes the admin operational dashboard through a server-side BFF and is intended for release/runbook visibility, not player navigation. It requires `ADMIN_API_KEY` on the server and never exposes that credential to browser code.

Operations data uses centralized query-key ownership. High-risk screens should follow the same pattern: domain-specific hooks/query keys, explicit error states, and no admin credentials in client code.

The frontend is presentation and interaction infrastructure only. FastAPI and PostgreSQL remain authoritative for authentication, ownership, simulation, event materialization, relationship and memory state, story-chain transitions, Momentum, and chronicle generation.

## Runtime Architecture

```text
Browser -> Next.js App Router -> FastAPI /api and /api/v1 -> PostgreSQL
                                      |
                                      +-> event store, story chains, memories,
                                          relationships, chronicles
```

The initial shell uses `NEXT_PUBLIC_API_URL` for read-only development and includes the first Next.js authentication BFF route handlers for HttpOnly cookie storage, bearer forwarding, refresh rotation, and logout. CSRF protection and full authenticated query hydration remain required before production auth rollout. Do not expose JWTs to client JavaScript or implement gameplay transitions in TanStack Query state.

## Frontend Structure

- `frontend/app`: App Router pages, layout, providers, metadata, and route boundaries.
- `frontend/components`: domain presentation components and future shadcn/ui primitives.
- `frontend/lib`: API adapters, query keys, typed projections, demo fallback data, and offline policies.
- `frontend/public`: installable-app assets.
- `frontend/Dockerfile`: Next standalone image for Azure Container Apps.
- `frontend/components/auth`: shared mobile-first login, registration, recovery, and session-expired UX.

The first implementation is intentionally small: the Today page consumes the existing `/api/player`, `/api/chronicle`, `/api/events`, `/api/agents`, and `/api/notifications` read surfaces. Missing API configuration renders deterministic preview data so visual development does not require a live database.

## State and Data Rules

- TanStack Query owns server state.
- React state owns transient UI state such as open sheets, filters, and selected events.
- No client store may become a source of truth for simulation state.
- Query defaults use short stale windows for Today, notifications, and active simulation status; historical data can use longer windows.
- Mutations must call FastAPI, invalidate affected queries, and render the server response.
- Chronicle prose must be displayed as persisted narrative output and paired with source event metadata where available.

## Authentication Boundary

The existing FastAPI JWT family model remains authoritative. Production authentication should use:

1. Next.js auth route handler receives credentials.
2. FastAPI validates credentials and returns the token family response.
3. Next.js stores access and refresh tokens in Secure, HttpOnly, SameSite cookies.
4. A CSRF token protects cookie-authenticated mutations.
5. FastAPI continues to enforce active-user, player-linkage, sect-ownership, and agent-ownership checks.

The current preview shell does not claim to be authenticated and must not be used as an authorization boundary.

## Authentication UX

Authentication routes are intentionally short and chronicle-oriented:

- `/login`: email and password, one primary action, preserved `next` route.
- `/register`: keeper name, email, password, optional custom sect name, and terms consent. The sect name can be chosen at registration or renamed anytime in the Sect Overview screen.
- `/forgot-password`: validation and privacy-safe confirmation UI only. It does not call a backend reset endpoint until FastAPI exposes one.
- `/session-expired`: explicit recovery route that preserves the requested destination.

Shared components live in `frontend/components/auth/`. Client validation covers email, username, sect name length, password length, and terms consent. Server errors are mapped to readable states for invalid credentials, conflicts, rate limits, unavailable services, and network failures. Password and access tokens never enter client state beyond the form submission request; the BFF stores returned tokens in HttpOnly cookies.

The current Alpha production gate for auth is CSRF protection on cookie-authenticated mutations plus one-refresh-only retry behavior for expired access tokens. Until that work is complete, the session-expired page is a supported UI destination but not a complete refresh interceptor.

## Design System

The approved V2 visual direction is **parchment-primary with the existing dark theme as a complete alternate**. This is presentation guidance; it does not change route behavior, data truth, reveal timing, or server authority. The Figma V2 brief is the canonical source for semantic token names and exact theme values: [`docs/design/figma-ai-brief.md`](../design/figma-ai-brief.md). This architecture document describes how the system is used and should not maintain a second palette table.

- parchment is the primary V2 canvas; ink-green surfaces and restrained cinnabar accents carry the approved literary direction.
- semantic color roles communicate stable progress/trust, conflict/danger, discovery/mastery/tradition, and information/history. Use the Figma brief's role values rather than adding page-specific hex colors.
- both themes use the same semantic roles; components must not infer behavior or game state from theme or color.
- the current implementation's CSS variables live in `frontend/app/globals.css`; token migration and parity are tracked separately in the frontend evolution roadmap.

Chronicle prose uses a readable serif with a 17px mobile minimum and approximately 1.7 line height. Interface text uses a practical sans-serif. Cards are restrained, use an 8px radius, and are reserved for repeated objects or focused tools; page sections remain open.

Mobile navigation is era-gated. Day 1-2 exposes `Today` and `People`; Day 10 adds `Annals`; Day 20 adds `Sect`, with evolution nested under Sect. Desktop adds a persistent sidebar only for revealed destinations. Momentum is contextual rather than a Founding Era primary signal. Tradition indicators show evidence-backed trends and never behave like manually selected classes. Relationship badges combine icon, label, and direction so meaning is not carried by color alone.

Loading states preserve final layout with skeletons. Empty states describe the archive as waiting for events. Motion is limited to short reveals, sheet transitions, and meaningful status changes; reduced motion removes shimmer and transitions.

## AppShell and Mobile-First Architecture

The application layout is consolidated in `frontend/components/layout/app-shell.tsx`:
- **Desktop (>= lg / 1024px)**: Persistent left sidebar containing the Sect brand header, live Momentum gauge, full navigation links (`Today`, `Chronicles`, `Decisions`, `Sect & Traditions`, `Mastery Evolution`, `Disciples & Elders`, `Story Threads`, `Social & Gossip`, `Notifications`), settings, and operations gate.
- **Mobile (< 1024px)**: Sticky top header with brand icon, active sect name, Momentum badge, and notification alert bell; bottom fixed navigation bar with thumb-accessible 44px tap targets (`Today`, `Chronicle`, `Decisions`, `Sect`, `People`) and safe-area padding.

## New Player Orientation

A dismissible/restorable orientation guide lives in `frontend/components/onboarding/new-player-guide.tsx`. It is being replaced as the primary Day 1 orientation by the Arrival Letter and first witnessed human scene. The intended loop is:
1. **Read Today's Chronicle**: The living narrative of what happened while away.
2. **Meet the people involved**: names, behavior, desire, and tension.
3. **Respond to one person**: a single immediate choice grounded in the event.
4. **Follow the consequence**: a canonical event, a person profile, and an unanswered question.

Players can dismiss the guide at any time (persisted via `localStorage`), or restore it via Settings.

### Founding Era onboarding and timing

Registration enters an Arrival Letter before the first Today view. The letter introduces the
server-seeded founding cast: one Sect Master, one Founding Elder, and three named disciples.
Completion is persisted on the player as `arrival_letter_completed_at`; local storage is only a
fallback for demo/offline presentation.

The first meaningful choice is person-first, not a decision catalog. The client sends
`target_agent_id` with the action request. FastAPI validates that the person belongs to the
player-owned sect, records the Momentum mutation, and emits a participant-backed training event
in the same transaction. The response includes the event ID and the server-authored immediate
consequence.

Early timing is intentionally short to establish attachment:

| Era | Training | Missions | Discoveries | Chronicle |
| --- | --- | --- | --- | --- |
| Founding Era, first 60 minutes | Immediate | 1-3 minutes | Immediate | Immediate |
| Early Sect, days 1-7 | 10-30 minutes | 30-60 minutes | Short return window | Same-day or next short cycle |
| Developing Sect, week 2+ | Hours | Several hours | Longer world window | Resolution follows the event window |

The UI describes these windows as living-world expectations, never as simulation internals. The
first action does not require a dawn wait.

The server persists these expectations in the sect-action lifecycle projection. Each committed
action has a status, timing era, submitted timestamp, expected return timestamp, and optional
completion timestamp. `GET /api/v1/sect-actions/active?sect_id=...` is the read surface for active
work. The client never derives an ETA from local clock math or hidden progression values.

Delayed actions also receive a stable `resolution_event_id` at submission. The worker materializes
that exact event ID when the return window arrives, attaches any selected person as an event
participant, and only then marks the action resolved. A delayed action is therefore a scheduled
canonical event, not merely a timer that flips a UI status.

When a person-targeted Founding Era action succeeds, the event and participant are immediately
visible through the canonical events read. Today and Chronicles refetch those reads; Chronicles
may show the persisted consequence while storyteller prose is still being prepared.

## PWA and Manifest Policy

- Manifest file lives at `frontend/public/manifest.webmanifest` with icons, standalone display mode, theme colors, and PWA metadata.
- Never place a duplicate manifest file under `frontend/app/manifest.webmanifest` to avoid Next.js App Router routing conflicts.
- The service worker provides read-only offline reflection; it does not queue or replay gameplay mutations.
- Historical-site offline support must default to no API caching. A deliberately public, sanitized site summary may be considered separately; sect-private evidence, fragments, actor provenance, artifact details, and interpretation candidates must not enter the shared cache.
- The current service worker caches some user-scoped GET routes (`/api/v1/player`, `/api/v1/agents`, and relationship history) in an origin-wide cache. Treat account-partitioning and logout/account-switch purge as a prerequisite before adding any additional private site/evidence cache or claiming private offline isolation.
- Expedition selection and resolution require an online server request with fresh site, ownership, and roster validation. Offline UI may show safe cached public summaries or drafts, but a local draft is never a committed action.
- Mobile history/site screens must work at narrow widths with 44px touch targets, safe-area-aware navigation/sheets, and no wide-table or graph dependency for core evidence reading.
- Before enabling any site-summary cache, test cache version upgrades, logout/account-switch isolation, stale-summary labeling, and absence of private evidence in cached responses.

## Verification and Deployment

From `frontend/`:

```bash
npm install
npm run typecheck
npm run build
npm run test:e2e:notifications
```

The Dockerfile uses Next standalone output and is suitable for Azure Container Apps. Configure `NEXT_PUBLIC_API_URL` for the target API origin. The current repository environment does not expose Node/npm through PowerShell, so JavaScript verification must run in a Node-enabled local or CI environment.

The targeted notifications suite validates the highest-risk authenticated read/mutation path now implemented in Alpha:

- default `page` / `page_size` notifications inbox reads
- batch acknowledge semantics
- unread summary consumption on the dashboard
- dashboard route entry into `/notifications`

## Alpha Roadmap

1. Stabilize the read-only Today experience against live FastAPI responses.
2. Complete CSRF protection, authenticated query hydration, and one-refresh-only retry behavior around the BFF.
3. Replace route-level placeholder views with live chronicle archive, sect identity history, agents, relationships, and story-chain detail queries.
4. Notification acknowledgement, batch inbox mutations, and paged inbox consumption are implemented through server contracts; broaden route-level authenticated mutation coverage from here.
5. Add cache invalidation and reconnect behavior after authenticated reads are stable.
6. Add Azure Application Insights instrumentation and mobile performance checks.

The stop-building boundary for Alpha is a fast, reliable daily chronicle with enough context to understand the sect's people and history. Real-time transport, broad social features, and offline mutation queues remain post-Alpha unless validated by product evidence.

## Dashboard and Chronicle Retention Loop

The `/` route is the glanceable sect dashboard. It is designed to answer the player's state question in under ten seconds: sect name, Momentum, current identity signal, recent events, notifications, and the route into the daily chronicle. The `/chronicles` route is the deeper reading surface and remains the primary retention feature.

The engagement loop is narrative rather than streak-based:

1. A notification or return visit surfaces that something changed.
2. The dashboard explains the current state in a few quiet signals.
3. The player opens the daily chronicle to understand what happened.
4. Character, discovery, tradition, and source-event context explain why it matters.
5. The next unresolved event or story thread gives the player a reason to return.

The frontend must not invent Reputation, active Story Chain state, Weekly Chronicle prose, or engagement rewards. Until canonical read projections exist, those surfaces explicitly say they are not yet surfaced. This preserves deterministic state and avoids turning the product into a resource-optimization or artificial streak system.

The full dashboard and chronicle design is described in `docs/architecture/frontend-dashboard-chronicle-ux.md`.