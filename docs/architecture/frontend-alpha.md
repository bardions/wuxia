# Alpha Frontend Architecture and Design System

## Scope

The Alpha frontend lives in `frontend/` and is a Next.js 15 application for the Chronicles of the Unknown player experience. Its primary product question is **What happened today?** The daily chronicle is the first viewport; Momentum, sect identity, people, relationships, memories, notifications, and story chains provide context around canonical events.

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

The visual language is dark-first, mobile-first, and readability-led:

- ink surfaces: `#0d1113`, `#141a1c`, `#1a2224`
- primary text: `#e8ece9`
- jade: stable progress and trust
- cinnabar: conflict and danger
- gold: discovery, mastery, and tradition
- mist: information and history

Chronicle prose uses a readable serif with a 17px mobile minimum and approximately 1.7 line height. Interface text uses a practical sans-serif. Cards are restrained, use an 8px radius, and are reserved for repeated objects or focused tools; page sections remain open.

Mobile navigation is `Today`, `Chronicles`, `Sect`, `People`, and `More`. Desktop adds a persistent sidebar. Momentum is rendered as a horizontal accessible meter. Tradition indicators show evidence-backed trends and never behave like manually selected classes. Relationship badges combine icon, label, and direction so meaning is not carried by color alone.

Loading states preserve final layout with skeletons. Empty states describe the archive as waiting for events. Motion is limited to short reveals, sheet transitions, and meaningful status changes; reduced motion removes shimmer and transitions.

## AppShell and Mobile-First Architecture

The application layout is consolidated in `frontend/components/layout/app-shell.tsx`:
- **Desktop (>= lg / 1024px)**: Persistent left sidebar containing the Sect brand header, live Momentum gauge, full navigation links (`Today`, `Chronicles`, `Decisions`, `Sect & Traditions`, `Mastery Evolution`, `Disciples & Elders`, `Story Threads`, `Social & Gossip`, `Notifications`), settings, and operations gate.
- **Mobile (< 1024px)**: Sticky top header with brand icon, active sect name, Momentum badge, and notification alert bell; bottom fixed navigation bar with thumb-accessible 44px tap targets (`Today`, `Chronicle`, `Decisions`, `Sect`, `People`) and safe-area padding.

## New Player Orientation

A dismissible/restorable orientation guide lives in `frontend/components/onboarding/new-player-guide.tsx`. It introduces new players to the core 3-step daily cultivation loop:
1. **Read Today's Chronicle**: The living narrative of what happened while away.
2. **Discover Sect Mastery & Evolution**: Emergent mastery tracks deepening from Individual to Lineage, School, and Sect Traditions without manual class locks.
3. **Direct Today's Momentum**: The daily percentage-based sect energy budget allocated in Daily Decisions.

Players can dismiss the guide at any time (persisted via `localStorage`), or restore it via Settings.

## PWA and Manifest Policy

- Manifest file lives at `frontend/public/manifest.webmanifest` with icons, standalone display mode, theme colors, and PWA metadata.
- Never place a duplicate manifest file under `frontend/app/manifest.webmanifest` to avoid Next.js App Router routing conflicts.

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