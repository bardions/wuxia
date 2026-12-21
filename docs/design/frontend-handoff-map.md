# Frontend Handoff Map

**Verified against:** frontend routes, hooks, API client, schemas, and styles on 2026-10-31.
**Purpose:** Describe the current frontend feature coverage and connect each feature to the existing Next.js implementation and verified behavior. This is not a visual specification or permission to invent product behavior.

## Authority and Sources

| Concern | Source of truth | Use in the handoff |
| --- | --- | --- |
| Player-facing feature goals and behavior | [Figma AI Feature Brief](figma-ai-feature-brief.md), [Functional Prototype Brief](../architecture/frontend-functional-prototype-brief.md) | Feature coverage, user actions, state transitions, and non-goals. |
| Visual direction | Figma AI proposal, unless the owner explicitly supplies a visual constraint | This map makes no visual recommendation. |
| Runtime theme variables and fonts | [globals.css](../../frontend/app/globals.css), [layout.tsx](../../frontend/app/layout.tsx) | Factual implementation reference only; use when translating an approved design into the existing frontend, not as visual direction. |
| Product behavior and supported states | [Functional prototype brief](../architecture/frontend-functional-prototype-brief.md) | Player-facing intent, supported flows, and explicit non-goals. |
| Current route entrypoints and guest/auth policy | [App Router pages](../../frontend/app), [route-access.ts](../../frontend/lib/route-access.ts) | Actual URLs and route guard coverage. The middleware is a navigation gate, not API authorization. |
| Reads, mutations, request paths, validation | [hooks.ts](../../frontend/lib/hooks.ts), [api.ts](../../frontend/lib/api.ts), [api-schemas.ts](../../frontend/lib/api-schemas.ts), [types.ts](../../frontend/lib/types.ts) | Current frontend integration facts. Confirm backend contract changes against the API implementation/spec before updating designs. |
| Query identity and cache invalidation | [query-keys.ts](../../frontend/lib/query-keys.ts), [hooks.ts](../../frontend/lib/hooks.ts) | Keep query keys and invalidation behavior in code; Figma should not prescribe cache implementation. |
| Tailwind semantic aliases | [tailwind.config.ts](../../frontend/tailwind.config.ts) | Palette, spacing, type, shape, elevation, and motion utilities resolve through CSS custom properties. |

The browser data client calls the same-origin `/api/backend` BFF with cookies. Mutations use the BFF, CSRF headers, and idempotency keys where defined. Do not design direct browser-to-backend calls or imply that a preview, pending receipt, or local interaction is a committed result.

## Feature Coverage

This summarizes what each current route lets its user do. The [Figma AI Feature Brief](figma-ai-feature-brief.md) contains the detailed behavior and state requirements; the route/API table below records implementation facts.

| Route | Feature purpose |
| --- | --- |
| `/` | Complete Arrival, review Today, respond to a founding situation, inspect the server-confirmed consequence, and read the founding recap. |
| `/agents` | Browse the sect's persisted people roster. |
| `/agents/[agentId]` | Inspect a person's recorded profile, memories, events, and relationships. |
| `/archive` | Browse canonical history, seasonal and epoch records, and available public sect history. |
| `/chronicles` | Read persisted daily Chronicles and linked records. |
| `/decisions` | Preview and submit supported server-owned sect actions. |
| `/diplomacy` | Review realm information and submit supported treaty proposals. |
| `/forgot-password` | Show the recovery preview; a password-reset request is not implemented. |
| `/gossip` | Review lower-certainty interpretations linked to recorded events and relationships. |
| `/historical-sites` | Review existing eligible sites and submit an online expedition with an owned roster. |
| `/login` | Authenticate and continue to a validated same-origin return path. |
| `/notifications` | Review a paged notice inbox and acknowledge or dismiss supported items. |
| `/operations` | Let authorized operators inspect date-scoped operational metrics. |
| `/register` | Create the player account, sect, and server-provisioned founding roster. |
| `/relationships` | Review recorded relationships and relationship history between sect members. |
| `/sect` | Review sect information and rename it through the server. |
| `/sect/evolution` | Inspect bounded, server-declared identity interpretations and their evidence. |
| `/session-expired` | Re-authenticate after session expiry and return to a validated same-origin destination. |
| `/settings` | Restore the orientation guide or sign out. |
| `/story-chains` | Browse canonical events as story threads. |
| `/story-chains/[eventId]` | Inspect one event and its returned linked consequences and narrative evidence. |

## Tokens

This implementation inventory is not a visual specification. The following table records current runtime tokens and fonts; it is not a recommendation for Figma styling. Figma AI may propose a different visual direction. Use `globals.css` and `layout.tsx` only when mapping an approved design to the existing implementation.

| Figma role | Runtime variable | Runtime note |
| --- | --- | --- |
| background | `--background` | Light and dark. |
| surface | `--surface` | Light and dark. |
| surface-raised | `--surface-raised` | Light and dark. |
| surface-selected | `--surface-selected` | Light and dark. |
| text-primary | `--text-primary` | Light and dark. |
| text-secondary | `--text-secondary` | Light and dark. |
| text-muted | `--text-muted` | Light and dark. |
| border-subtle | `--border-subtle` | Light and dark. |
| border-strong | `--border-strong` | Light and dark. |
| jade | `--jade` | Light and dark. |
| jade-deep | `--jade-deep` | Light and dark. |
| cinnabar | `--cinnabar` | Light and dark. |
| gold | `--gold` | Light and dark. Reserve for discovery/identity semantics. |
| mist | `--mist` | Light and dark. |
| Interface type | `--font-interface` | IBM Plex Sans, loaded in `layout.tsx`. |
| Narrative type | `--font-narrative` | Noto Serif, loaded in `layout.tsx`. |
| Data/mono type | `--font-mono` | IBM Plex Mono, loaded in `layout.tsx`. |
| Ink-panel context | `--ink-panel-*` | `.ink-surface` keeps dark panels readable in both app themes. |
| Spacing | `--space-1` through `--space-16` | 4px base steps, exposed as Tailwind spacing aliases. |
| Type scale | `--font-size-*`, `--line-height-*` | Display, heading, body, narrative, label, and caption aliases. |
| Shape | `--radius-control`, `--radius-card`, `--radius-sheet`, `--radius-pill` | Tailwind radius aliases. |
| Elevation | `--shadow-raised`, `--shadow-dialog` | Theme-aware shadow aliases. |
| Motion and focus | `--motion-duration-*`, `--motion-easing-standard`, `--focus-ring-*` | Shared transition and focus values; reduced-motion override remains global. |

`--header-bg` is a runtime theme variable without a named Figma role. The semantic token bridge is now available, but F05/F06 remain in progress because legacy raw alpha colors and ad hoc palette values remain in feature components. These are implementation facts, not requirements for Figma; do not infer that a particular palette or light/dark treatment is required.

## Shared Components

| Figma concept | Current implementation | Handoff notes |
| --- | --- | --- |
| App shell, mobile bottom navigation, desktop sidebar | [AppShell](../../frontend/components/layout/app-shell.tsx) | Returning mobile navigation prioritizes Today, Chronicle, Decisions and People; More discloses eligible secondary destinations and Settings. Founding Decisions follows explicit milestone eligibility. Operations visibility requires the authenticated, private/no-store server navigation allowlist; it never grants admin access. Use Story Threads and Annals labels and segment-aware active matching, with Evolution distinct from Sect. Retain safe-area spacing, keyboard disclosure recovery and guest/auth route behavior. |
| Buttons, icon buttons, badges | [Button](../../frontend/components/ui/button.tsx), [IconButton](../../frontend/components/ui/icon-button.tsx), [Badge](../../frontend/components/ui/badge.tsx) | Reuse variants and accessible names; icon-only controls need labels/tooltips. |
| Loading, error, stale, offline notices | [AsyncStateNotice](../../frontend/components/ui/async-state-notice.tsx) | Keep loading, failed read, cached/stale, offline, and successfully empty distinct. |
| Story/status labels | [StoryStatus](../../frontend/components/chronicles/story-status.tsx) | Status is text plus semantic tone, not color alone. |
| Today and founding recap | [TodayContainer](../../frontend/components/dashboard/today-container.tsx), [FoundingRecapPanel](../../frontend/components/dashboard/founding-recap-panel.tsx) | Today is server-fact presentation; the recap is a state within `/`, not a separate route. |
| Chronicle narration and source-linked story | [InteractiveNarrative](../../frontend/components/chronicles/interactive-narrative.tsx), [StoryChain screens](../../frontend/components/story-chains/story-chain-screens.tsx) | Preserve canonical event/person links and persisted narration provenance. |
| People and profile | [PersonCard](../../frontend/components/agents/person-card.tsx), [AgentProfileScreen](../../frontend/components/agents/agent-profile-screen.tsx) | Lead with the latest returned participant-linked record (not lifetime history); preserve exact source IDs, role, sparse/error states and unsupported-field omission. Keep extra context and older chronology progressively disclosed, and summarize only owner-returned development values/deltas with their canonical sources. |
| Decisions, sites, diplomacy, archive, notices | [Decisions](../../frontend/components/decisions/daily-decisions-screen.tsx), [Historical Sites](../../frontend/components/sites/historical-sites-screen.tsx), [Diplomacy](../../frontend/components/diplomacy/diplomacy-screen.tsx), [Archive](../../frontend/components/archive/archive-screen.tsx), [Notifications](../../frontend/components/notifications/notifications-screen.tsx) | Preserve each feature's pending/error/offline and server-authority contracts below. |

Settings sign-out distinguishes private local cleanup from server-confirmed
logout. Failed revocation preserves retry cookies and displays an explicit
session-may-remain-active warning; no failure redirects as if sign-out succeeded.
Annals clipboard/download-start failures expose selectable recorded text and
retry, with copy success announced only after the clipboard write resolves.
Keep appearance guidance tied to the actual header theme toggle. Password
recovery remains unavailable; no email delivery is implied.

## Route and API Map

Endpoint paths below are backend-relative paths used by `frontend/lib/api.ts`; production browser requests go through `/api/backend`. Route components and hooks are the current implementation, not a promise that every prototype frame is already supported.

### Shared Read APIs

These reads are reused across routes. `sect_id` is optional on the client for chronicles, agents, canonical events, and relationship history; route-owned sect views pass the current sect ID. Daily chronicles require `sect_id`. The BFF prefix is omitted below.

| Data | Backend request | Contract note |
| --- | --- | --- |
| Player and owned sects | `GET /api/v1/player` | Runtime-validated; establishes the current player and sect context. |
| Chronicles | `GET /api/v1/chronicle?sect_id={sect_id}` | `sect_id` is omitted when no sect ID is supplied. |
| Daily chronicles | `GET /api/v1/daily-chronicles?sect_id={sect_id}` | Sect-scoped. |
| Agents | `GET /api/v1/agents?sect_id={sect_id}` | `sect_id` is omitted when no sect ID is supplied. |
| Canonical events | `GET /api/v1/events?sect_id={sect_id}` | Runtime-validated; `sect_id` is omitted when no sect ID is supplied. |
| Relationship history | `GET /api/v1/relationships/history?sect_id={sect_id}` | `sect_id` is omitted when no sect ID is supplied. |
| Event consequences | `GET /api/v1/events/{event_id}/consequences` | Runtime-validated; only returned, same-scope linked evidence is presented. |
| Agent memories | `GET /api/v1/agents/{agent_id}/memories?limit={limit}&offset={offset}` | Defaults to `limit=50`, `offset=0`. |
| Sect evolution | `GET /api/v1/sects/{sect_id}/evolution` | Sect-scoped, server-declared projection. |
| Public sect dossier | `GET /api/v1/sects/{sect_id}/public-dossier` | Identity, historical title, and stage may be absent; traditions include only explicitly discovered traditions. Mastery, halls, and schools are not substitutes for tradition lineage. |
| Sect culture | `GET /api/v1/sects/culture?sect_id={sect_id}` | Optional presentation data; failures fall back without changing simulation facts. |
| Sect terms | `GET /api/v1/sects/{sect_id}/terms` | Optional presentation wording; defaults are used if unavailable. |
| Notifications | `GET /api/v1/notifications` | Unpaged list used by Dashboard fallback. |
| Notification summary | `GET /api/v1/notifications/summary` | Unread-count summary; used by Dashboard and Notifications. |

| Route | Current page/component | Verified data and operations |
| --- | --- | --- |
| `/` | [DashboardScreen](../../frontend/components/dashboard/dashboard-screen.tsx) | Shared reads: player, chronicles, events, agents, relationships, notifications, notification summary, and milestone-gated evolution (see Shared Read APIs). Child flows read active actions from `/api/v1/sect-actions/active`. Arrival completion posts `/api/v1/player/onboarding/arrival-letter`; responses post `/api/v1/sect-actions`; action previews post `/api/v1/sects/{sect_id}/actions/preview`. Show only server-confirmed consequences. |
| `/agents` | [Agents page](../../frontend/app/agents/page.tsx) | Shared reads: player, agents, events, and relationship history; terms use the shared Sect terms read. |
| `/agents/[agentId]` | [AgentProfileScreen](../../frontend/components/agents/agent-profile-screen.tsx) | Shared reads: player, agents, events, and relationships; profile memories use the shared Agent memories read. Memory/source availability is explicit. |
| `/archive` | [ArchiveScreen](../../frontend/components/archive/archive-screen.tsx) | Shareable URL state: `tab`, `season`, and `snapshot`. Shared reads: player, events, and agents; archive-specific reads are `/api/v1/archive/snapshots`, `/api/v1/archive/epoch-summary`, and `/api/v1/sects/{sect_id}/public-dossier`. |
| `/chronicles` | [Chronicles page](../../frontend/app/chronicles/page.tsx) | Shared reads: player, chronicles, events, and agents; daily annals use the shared Daily chronicles read. |
| `/decisions` | [DailyDecisionsScreen](../../frontend/components/decisions/daily-decisions-screen.tsx) | Shared reads: player and agents; preview `/api/v1/sects/{sect_id}/actions/preview`; commit `/api/v1/sect-actions`; active lifecycle `/api/v1/sect-actions/active`. Cost, availability, ETA, and result come from server responses. |
| `/diplomacy` | [DiplomacyScreen](../../frontend/components/diplomacy/diplomacy-screen.tsx) | Shareable URL state: `tab`, `region`, and `feedType`. Shared reads: player context and sect events; also reads `/api/v1/diplomacy/treaties`, `/api/v1/diplomacy/landmarks`, `/api/v1/diplomacy/rivals`, and `/api/v1/realm/world-feed`. Treaty proposal posts `/api/v1/diplomacy/treaties/propose`; show the returned state. |
| `/forgot-password` | [ForgotPasswordPage](../../frontend/app/forgot-password/page.tsx) | Email validation and local submitted state only; no recovery request is sent. Recovery is not a supported backend flow. |
| `/gossip` | [GossipPage](../../frontend/components/social/social-pages.tsx) | Shared reads: player, agents, relationship history, and events. Gossip is an interpretation of recorded facts, not a new canonical event. |
| `/historical-sites` | [HistoricalSitesScreen](../../frontend/components/sites/historical-sites-screen.tsx) | Shared reads: player context and agents; reads `/api/v1/sects/{sect_id}/historical-sites` and `/api/v1/sects/{sect_id}/expeditions`; submission posts `/api/v1/sects/{sect_id}/historical-sites/{site_id}/expeditions`, and opening a result posts `/api/v1/sects/{sect_id}/expeditions/{submission_id}/viewed`. Online-only; show returned pending, blocker, or resolved state, never a client-predicted result. |
| `/login` | [LoginForm](../../frontend/components/auth/login-form.tsx) | Same-origin BFF `/api/auth/login`; cookies/session established by the BFF. Return paths are same-origin only. |
| `/notifications` | [NotificationsScreen](../../frontend/components/notifications/notifications-screen.tsx) | Shareable URL state: `page` and `includeDismissed`; preserve `event` for deep-linked notices. Paged `/api/v1/notifications`, `/api/v1/notifications/summary`; acknowledge/dismiss `/api/v1/notifications/{event_id}/{action}` and batch `/api/v1/notifications/{action}/batch`. Mutations are idempotent. |
| `/operations` | [OperationsScreen](../../frontend/components/operations/operations-screen-fixed.tsx) | Admin operational metrics via `/api/v1/admin/events/metrics/operational-dashboard`; retain admin authorization and date-scoped results. |
| `/register` | [RegisterForm](../../frontend/components/auth/register-form.tsx) | Same-origin BFF `/api/auth/register`; server creates the account/sect/roster. |
| `/relationships` | [RelationshipsPage](../../frontend/components/social/social-pages.tsx) | Shared reads: player, agents, and relationship history. No client-authored relationship changes. |
| `/sect` | [SectOverviewScreen](../../frontend/components/sect/sect-overview-screen.tsx) | Shared reads: player, agents, and sect evolution; public dossier uses `/api/v1/sects/{sect_id}/public-dossier`. Rename uses `PATCH /api/v1/sects/{sect_id}/name`. |
| `/sect/evolution` | [SectEvolutionScreen](../../frontend/components/sect-evolution/sect-evolution-screen.tsx) | Shared reads: player, evolution, events, and agents. Interpretations remain server-declared, evidence-linked, contested/absent where applicable, and read-only. |
| `/session-expired` | [SessionExpiredPanel](../../frontend/components/auth/session-expired-panel.tsx) | No data request; links back to login with a validated same-origin return path. |
| `/settings` | [Settings page](../../frontend/app/settings/page.tsx) | Guide restoration is local; sign-out uses same-origin BFF `/api/auth/logout` and purges user cache. |
| `/story-chains` | [StoryChainsIndexScreen](../../frontend/components/story-chains/story-chain-screens.tsx) | Shared reads: player, events, relationships, and chronicles. |
| `/story-chains/[eventId]` | [StoryChainDetailScreen](../../frontend/components/story-chains/story-chain-screens.tsx) | Shared reads: player context, event consequences, and agents; only returned event, relationship, memory, journal, and chronicle evidence is displayed. |

The authenticated path families and guest-accessible routes are maintained in [route-access.ts](../../frontend/lib/route-access.ts). The current app has 21 `page.tsx` route entries. Do not add a prototype destination to the live navigation map unless it has an actual route and supported behavior.

### Story Issue (Initial Implementation)

`GET /api/v1/sects/{sect_id}/story-issue` returns the bounded, owner-scoped materialized projection for the post-founding branch of `/`. The current frontend has a validated API client, sect-scoped query key/hook, and read-only Today panel. It does not change `TodayContainer`, founding responses, or the six-response recap. The read consumes at most 500 active thread projections and bounded participant/source links; it does not rank the cached `/events` page.

The initial producer opens issues from committed negative relationship opportunities that already create a canonical story chain. Its episode `thread_id` is deterministic from the owning sect, explicit participant pair, and opening event ID, linked to the root event and affected people. Later committed relationship events for that pair advance or reactivate its active/dormant episode; after explicit resolution or supersession, a later root opens a new episode. Only materialized canonical chain events advance or escalate it; pending scheduled rows are not issue state. The latest committed simulation date anchors the snapshot and dormancy count, while event links remain immediate and threads persist across dates. Dormancy uses three completed simulation dates by default.

Current source coverage is intentionally narrower than the full design: only committed relationship tensions and successful expedition outcomes with acquired artifacts open issues. Pending/failed/artifact-free expeditions, generic discoveries, and site-origin events do not. The internal owner-validated outcome command can explicitly resolve or supersede relationship episodes, but no player-facing closure control or automatic score-based resolution exists. All visible people/events link only to returned IDs; missing names do not fall back to roster order. Main and secondary counts remain capped at 1 and 5, with at most 8 person-linked updates; Background Life remains absent.

Story Issue presentation and API access default off through `NEXT_PUBLIC_STORY_ISSUES_ENABLED` (frontend build) and `STORY_ISSUES_ENABLED` (API runtime). Enable both only for approved validation. Disabled Today retains its prior presentation and does not request issues. Optional Clear/Unclear feedback is self-reported clarity, not proof of comprehension; views and source/person opens are usage signals only. Canonical transitions never consume this feedback. Rollback and staging gates are documented in implementation-plan Section 10.

## Unsupported or Bounded Concepts

| Concept | Current status | Figma handoff rule |
| --- | --- | --- |
| Password recovery | No backend request; current page only validates locally and shows a submitted message. | Label as unavailable/future; never imply an email was sent. |
| Memorial ancestors, tribute writes, and legacy bonuses | No canonical memorial API. Live Archive shows unavailable records and a path to seasonal annals; sample ancestors and local offerings are demo-only. | Never treat demo memorial records, tribute totals, or bonuses as player facts. |
| Promotion, mentorship, conflict-investigation, and other actions without deterministic preview/execute contracts | Not executable. Supported actions must be confirmed against current server contracts. | Use unavailable/review-only presentation; no fake submit controls or outcomes. Treaty proposals are supported separately. |
| Site names, readable region names, profile contents, artifacts, danger reasons, or expedition trade-off bonuses not returned by the site API | Not available from current site-list contract. | Show only returned fields (`site_kind`, `origin_family`, `lifecycle_state`, `visibility_scope`, `region_id`, `has_resolution_profile`) and returned expedition state/blockers. Never infer a name or result. |
| Private historical-site evidence in offline/shared cache | Not allowed. Site and expedition flows are online-only. | Do not design offline caching or queued submission. |
| Fragments, rediscovery, scars, contested/legendary discovery UI, world-history generation | Future concepts without an active player route/producer contract in this frontend. | Mark future/not available; do not present live controls or evidence. |
| Full Sect Evolution profile/radar or unsupported evidence domains | Only bounded server-declared evidence is shown; unsupported domains are unavailable, not zero. | Keep provenance/window visible and omit unsupported dimensions. Never imply a complete profile or choose a contested winner. |
| Pending action, preview, offline mutation, or failed read as success/empty | Not a committed result. Offline writes are blocked and not queued. | Preserve explicit pending/failed/offline/empty states; only a successful server response confirms a mutation. |
| PWA install prompt and other requested prototype-only affordances | No `beforeinstallprompt`/install-prompt UI is present in the current frontend. | Keep as design exploration until a supported browser flow and component are implemented. |

## Maintenance and Acceptance

Update this map when a route, owning component, endpoint, mutation, token mapping, or supported state changes. Keep facts linked to code; mark uncertain items `verify` rather than extrapolating from Figma. Re-check the 21 App Router entries against the route table and the auth matrix in `route-access.ts`. Figma-generated markup is reference material only; production composition must use existing components, hooks, schemas, and server contracts.
