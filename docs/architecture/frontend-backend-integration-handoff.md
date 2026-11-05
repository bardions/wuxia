# Frontend-Backend Integration Handoff

This document is the starting point for connecting the Next.js Alpha frontend to the FastAPI backend. It records the current contract, implemented frontend behavior, missing backend work, and release risks.

## Runtime topology

```text
Browser -> Next.js frontend -> FastAPI -> PostgreSQL
```

The FastAPI application mounts the public router and v1 router at `/api/v1`. The frontend adapter must therefore use `/api/v1/...` for authenticated player, chronicle, event, agent, notification, relationship, and action requests.

Set this in `frontend/.env.local`:

```env
NEXT_PUBLIC_DEMO_MODE=false
FASTAPI_INTERNAL_URL=http://localhost:8000
```

Set `NEXT_PUBLIC_DEMO_MODE=true` only for deterministic UI preview data. Production browser traffic always uses the same-origin BFF.

## Existing frontend adapters

The adapter is `frontend/lib/api.ts`.

Current live paths:

| Frontend function | Backend request |
|---|---|
| `getPlayer()` | `GET /api/v1/player` |
| `getChronicles(sectId)` | `GET /api/v1/chronicle?sect_id={id}` |
| `getEvents(sectId)` | `GET /api/v1/events?sect_id={id}` |
| `getStoryIssue(sectId)` | `GET /api/v1/sects/{id}/story-issue` |
| `getAgents(sectId)` | `GET /api/v1/agents?sect_id={id}` |
| `getNotifications()` | `GET /api/v1/notifications` |
| `getRelationshipHistory(sectId)` | `GET /api/v1/relationships/history?sect_id={id}` |
| `getSectEvolution(sectId)` | `GET /api/v1/sects/{id}/evolution` |
| `previewSectAction(...)` | `POST /api/v1/sects/{id}/actions/preview` |
| `executeSectAction(...)` | `POST /api/v1/sect-actions` |

The route prefix is important. `/api/...` is not the current FastAPI mount.

## Daily Decisions contract

The frontend route is `/decisions`, implemented in `frontend/components/decisions/daily-decisions-screen.tsx`.

The current backend request is:

```json
{
  "sect_id": "uuid",
  "action": "train_disciple",
  "acting_agent_id": "optional uuid"
}
```

Legacy `sect_size`, `efficiency_bonus`, and `occurred_at` request fields remain accepted for compatibility but are ignored by the public action route. The server currently uses the canonical baseline values `sect_size=1` and `efficiency_bonus=0`; it stamps action time itself.

The current response is:

```json
{
  "sect_id": "uuid",
  "player_id": "uuid",
  "action": "train_disciple",
  "cost": 10.0,
  "momentum_before": 72.0,
  "momentum_after": 62.0,
  "qi_current": 0.0,
  "momentum_current": 62.0,
  "occurred_at": "ISO timestamp",
  "status": "committed",
  "timing_era": "early_sect",
  "expected_return_at": "ISO timestamp"
}
```

The Decisions screen presents these canonical action families:

| UI decision | Action key |
|---|---|
| Fund Sword Hall | `train_disciple` |
| Fund Beast Pavilion | `expedition` |
| Split Expedition Teams | `split_expedition` |
| Grouped Cohort | `grouped_expedition` |
| Host Prestige Contest | `prestige_contest` |
| Support Archive Research | `research` |

The action key and descriptive label are presentation metadata only. The server preview supplies the cost and executable state; the committed action response supplies the final cost, Momentum values, and actual return timestamp.

## Preview contract

The existing deterministic, read-only endpoint is:

```text
POST /api/v1/sects/{sect_id}/actions/preview
```

Request:

```json
{ "action": "train_disciple" }
```

Response:

```json
{
  "sect_id": "uuid",
  "action": "train_disciple",
  "cost": 10.0,
  "momentum_before": 72.0,
  "momentum_after": 62.0,
  "can_execute": true,
  "blocking_reason": null,
  "timing_era": "early_sect",
  "estimated_return_at": "ISO timestamp",
  "expected_outcomes": ["A canonical sect action will be recorded."],
  "risks": ["Other sect priorities receive less relative attention today."],
  "impacted_factions": []
}
```

Preview and execution share the server Momentum cost and timing rules. Preview timestamps are estimates; `expected_return_at` from the committed response is authoritative. The frontend must not derive costs, availability, or ETA locally. Unsupported action families are not presented as executable until the backend supplies their selection inputs and deterministic validation.

The backend now includes durable idempotency support for sect-action mutations. Client retries should continue sending a stable idempotency key so replays return the original result without duplicate Momentum spend or duplicate canonical events.

## Historical Sites and Mobile PWA Boundary

The canonical design is `docs/architecture/historical-sites-discoveries-and-expeditions.md`. Historical site existence comes from qualifying canonical world-history events; expedition actions only consume existing sites and never create them. Site/expedition APIs and persistence are still future work.

The installable mobile PWA remains read-only offline:

- Do not queue ruin/expedition selection, roster, investigation, outcome, or evidence mutations while offline.
- Do not add sect-private site/evidence/artifact/interpretation endpoints to the service-worker cache allowlist.
- The current service worker already caches user-scoped player, agent, and relationship-history GETs in an origin-wide cache. Account partitioning and logout/account-switch purge need hardening before claiming private-data offline isolation or caching additional user-scoped site data.
- A future public site-summary cache requires a sanitized public API shape, explicit staleness/version behavior, and cross-account cache-isolation tests. It must omit private evidence and participant details.
- Expedition submission always requires a live backend round trip that validates site state, sect ownership, selected members, and idempotency.

## Authentication integration

FastAPI auth endpoints are under `/api/v1/auth`.

Browser API traffic uses the same-origin Next.js BFF at `/api/backend/[...path]`. The BFF reads HttpOnly cookies, forwards the access token, refreshes once on a `401`, retries the original request once, and clears the session if refresh fails. `NEXT_PUBLIC_DEMO_MODE=true` is the explicit local preview mode; production must leave it false and configure `FASTAPI_INTERNAL_URL` for the server-side BFF.

Recommended production path:

```text
Browser -> same-origin Next.js BFF -> FastAPI
```

Route authenticated reads and mutations through server-side BFF handlers, forward the access token as `Authorization: Bearer`, rotate refresh tokens server-side, and add CSRF protection for cookie-authenticated mutations.

The session route is `GET /api/auth/session` and validates against `/api/v1/player`. The logout action is exposed in Settings and calls `POST /api/auth/logout`.

## Error behavior

The frontend should preserve these distinctions:

- `401`: refresh once, then send the player to session-expired
- `403`: ownership or permission boundary
- `409`: duplicate or conflicting mutation
- `422`: invalid action payload
- `429`: rate limit
- `5xx`: backend unavailable; preserve cached read state
- network failure: offline/retry state

Do not map live errors to demo data. Do not show raw backend exception payloads.

## Data refresh after an action

After a successful action, invalidate and refetch:

- player/sect summary for Momentum
- events for the committed action event
- Chronicles for narrative materialization
- sect evolution for reinforcement/discovery changes
- notifications if the action creates a player notification

The current frontend invalidates player, events, and Chronicles. Add sect evolution and notifications when the action pipeline materializes those projections.

## Notifications

The frontend route is `/notifications`. Reads use `GET /api/v1/notifications` through the BFF. Acknowledge and dismiss mutations use:

```text
POST /api/v1/notifications/{event_id}/acknowledge
POST /api/v1/notifications/{event_id}/dismiss
```

The page invalidates the notifications query after each successful mutation.

## Error and loading boundaries

Root boundaries are implemented at `frontend/app/error.tsx` and `frontend/app/loading.tsx`. Notifications and Daily Decisions also provide route-local `error.tsx` and `loading.tsx`. Add the same pair when introducing a new high-value route.

## Verification checklist

From a Node-enabled environment:

```bash
cd frontend
npm install
npm run typecheck
npm run build
```

CI runs the same commands in the `Frontend Production Gate` job with `NEXT_PUBLIC_DEMO_MODE=false` and a non-empty build-time `FASTAPI_INTERNAL_URL`. The frontend now has a committed lockfile (`frontend/package-lock.json`) and should keep lockfile-based installs in CI/container paths for reproducible dependency resolution.

The `Frontend Quality Gate` also runs Playwright route-confidence checks through `npm run test:e2e:notifications` and `npm run test:e2e`. These tests use explicit demo mode and cover protected routing, Today, Daily Decisions availability states, Notifications entry, and labelled login controls. They do not replace live Postgres/API verification.

For admin/internal route hardening, run `npm run test:e2e:admin-auth` or `scripts/frontend_admin_authorization_e2e.sh` to prove the BFF denies missing-session access and forwards both bearer token and admin key only for approved-principal flows.

The internal `/operations` route consumes the admin-only `GET /api/v1/admin/events/metrics/operational-dashboard` contract through a server-side BFF route. It is not a player-facing route and requires the BFF `ADMIN_API_KEY` plus an authenticated principal. It surfaces queue health, Chronicle delivery, retention signals, and threshold alerts for release/runbook review.

The BFF must reject this route locally before backend fetch when either requirement is missing:

- no authenticated session cookie -> `401 AUTH_MISSING_TOKEN`
- no configured `ADMIN_API_KEY` -> `503 ADMIN_NOT_CONFIGURED`

Do not proxy anonymous requests to the backend admin surface.

The Operations route uses the centralized `queryKeys.operations(metricDate)` key and a production-shaped replacement component. The former malformed duplicate source is excluded from TypeScript until it can be removed safely; it must not be re-imported.

Against a configured backend:

1. Authenticate through the BFF.
2. Confirm `GET /api/v1/player` returns the owned sect.
3. Confirm Today reads real data rather than preview data.
4. Open `/decisions` and verify the current Momentum matches the API.
5. Execute one supported action with a disposable sect.
6. Confirm exactly one action event and one Momentum deduction.
7. Retry the same request and verify idempotent behavior before enabling retries.
8. Confirm event, Chronicle, evolution, and notification projections converge.
9. Verify cross-tenant sect IDs return `403` or the project’s defined ownership error.

## Risks and no-go triggers

- **Wrong API prefix:** frontend shows preview data or action requests return 404. Fixed in the current adapter by using `/api/v1`.
- **Silent demo fallback:** hides backend/auth/CORS failures. Fixed for configured API mode; keep preview mode explicit.
- **Cross-origin JWT mismatch:** reads fail after login. Use the BFF path before production.
- **Hardcoded sect size and efficiency:** displayed costs can diverge from server costs. Resolve canonical configuration or use server preview.
- **Missing or unstable idempotency key usage:** retries can still duplicate intent if clients do not reuse the same key correctly. No-go for production mutations.
- **Missing action preview:** player cannot understand risks or faction impacts. Keep unsupported decisions disabled.
- **Partial projection refresh:** action succeeds but UI tells an incomplete story. Add event, Chronicle, evolution, and notification convergence checks.
- **Client-generated outcomes:** violates deterministic simulation and narrative safety. Keep outcome text server-backed or clearly directional.

## Ownership map

- Frontend screen: `frontend/components/decisions/daily-decisions-screen.tsx`
- Frontend adapter: `frontend/lib/api.ts`
- Frontend projections: `frontend/lib/types.ts`
- Backend route: `src/wuxia/api/public.py`
- Backend request/response schemas: `src/wuxia/api/schemas.py`
- Momentum cost model: `src/wuxia/domain/momentum/models.py`
- Integration architecture: this document

The preview contract is implemented at `POST /api/v1/sects/{sect_id}/actions/preview` and exposed through `previewSectAction()` and `useSectActionPreview()` in the frontend. The Decisions sheet requires an executable preview before enabling confirmation, and labels preview timing as an estimate.

Durable mutation idempotency is implemented for the sect-action path. Before enabling additional Daily Decisions families or automatic mutation retries on new endpoints, apply the same PostgreSQL-backed request-record pattern, require `Idempotency-Key`, and return the original response on replay without duplicate side effects.