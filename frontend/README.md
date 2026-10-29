# Chronicles of the Unknown Frontend

Next.js 15 Alpha frontend for Chronicles of the Unknown. The first screen is the daily chronicle: canonical story output is primary, while Momentum, identity, people, and notifications provide context.

## Product positioning

Wuxia is a story-first sect simulation where players return to understand what changed in their world. The product is about living history, not resource optimization: rivalries sharpen, disciples rise or fall, traditions emerge, and sect identity is built from meaningful events. Momentum supports the world; the daily chronicle is the product.

## Alpha UX priorities

Alpha UX should lead with the question, "What happened today?" and answer it immediately. The primary surfaces should be the chronicle summary, major gossip and discovery moments, agent-level conflict and growth, and visible sect identity shifts. Numbers and management controls remain supporting context, not the first impression. Every screen should make it obvious what changed, why it matters, and who was affected.

## Local development

Requires Node.js 22+ and npm.

```bash
cp .env.example .env.local
npm install
npm run dev
```

Set `NEXT_PUBLIC_DEMO_MODE=true` to render deterministic preview data. For live integration, leave demo mode false and configure `FASTAPI_INTERNAL_URL`; browser reads and mutations go through the same-origin Next.js BFF.

From the repository root, the local alpha readiness gate runs the backend suite, deployment
hardening checks, production build, and Chromium browser suite:

```bash
scripts/local_alpha_readiness_gate.sh
```

Staging/Azure rehearsal and real retention cohort evidence remain external release gates.

Live API paths are mounted under `/api/v1`; see `docs/architecture/frontend-backend-integration-handoff.md` for endpoint mapping, authentication risks, Daily Decisions contracts, and verification steps.

## Verification

```bash
npm run typecheck
npm run build
npm run test:e2e:notifications
```

The targeted notifications command covers both:

- the paged notifications inbox batch-action flow
- the dashboard entry path into the notifications inbox

If Node is installed through `nvm`, load it before running frontend commands:

```bash
export NVM_DIR="$HOME/.nvm"
. "$NVM_DIR/nvm.sh"
nvm use
```

## Deployment

The included `Dockerfile` uses Next.js standalone output and is suitable for Azure Container Apps. Configure the server-only `FASTAPI_INTERNAL_URL` at runtime; browser requests go through the same-origin Next.js BFF. The frontend does not own simulation state, event materialization, chronicle generation, or authorization; those remain in FastAPI and PostgreSQL.

## Alpha boundaries

- Read surfaces are implemented first: player, chronicle, events, agents, and notifications.
- Authentication UX is implemented at `/login`, `/register`, and `/session-expired`; `/forgot-password` is a future-contract preview only.
- Preview data is used only when `NEXT_PUBLIC_DEMO_MODE=true`; live API failures surface through route error states.
- Gameplay mutations must be added only through authenticated FastAPI contracts; they must not be implemented as client-side state transitions.
- Daily Decisions presents training, expedition, split/grouped expedition, prestige contest, and research action families. The server preview owns availability and Momentum cost; unsupported families are not presented as executable.
- Preview timing is an estimate from the server; committed `expected_return_at` is authoritative. Sect-action mutations use durable PostgreSQL idempotency and retries reuse the same request key.
- The PWA manifest and mobile shell are present. Current service-worker caching is limited to the app shell; authenticated read caching should be expanded only after the authenticated read path is stable.
