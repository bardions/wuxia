# Cost-Minimization Roadmap (Alpha to 1.0)

This roadmap keeps infrastructure cost near zero until retention and engagement justify spend.

Scope:
- Chronicles of the Unknown
- solo developer and limited budget
- deterministic simulation backend
- AI for storytelling only

Principles:
- Local First
- Cloud Last
- Measure Before Scaling
- Generate Once, Read Many
- Archive Before Recompute
- Avoid Always-On Infrastructure

## 1) Phase Plan and Budget Bands

### Solo Development
- user scale: builder-only
- budget target: EUR 0-20/month
- deployment model: local-first with optional cloud smoke checks
- hard rule: no always-on staging/prod unless an explicit rehearsal window is active

### Closed Alpha
- user scale: 20-50
- budget target: EUR 20-50/month
- deployment model: mostly local + short-lived cloud windows
- hard rule: no new infra tier until retention and error budgets are measured for 2+ weeks

### Closed Beta
- user scale: 50-200
- budget target: EUR 50-150/month
- deployment model: minimum viable cloud baseline
- hard rule: pay only for proven bottlenecks (database pressure, API latency, queue lag)

### Open Beta
- user scale: 200-1000
- budget target: EUR 150-500/month
- deployment model: right-sized managed services with strict cost alerts
- hard rule: add resilience before scale (idempotency, replay, alert fidelity)

### Version 1.0
- user scale: 1000+
- budget target: justified by retention, conversion, and growth
- deployment model: evolve from open beta baseline
- hard rule: each new service requires an explicit business metric it improves

## 2) Alpha Architecture: Fully Local First

Target monthly spend: EUR 0-20.

Run local by default:
- frontend: Next.js local dev server
- backend: FastAPI local process
- database: PostgreSQL local container
- worker plane: local worker process
- migrations: local Alembic
- outbox and story chains: local deterministic execution
- AI storytelling: local fallback mode by default, cloud AI only during explicit test windows

Avoid during Alpha:
- always-on Container Apps
- always-on managed PostgreSQL
- Application Insights / high-volume diagnostics
- multi-region resources
- Redis cache tier
- CDN and edge stack
- dedicated analytics warehouses

Minimal Docker Compose shape:
- services: postgres, api, worker, frontend
- optional service: mock-ai (local narrative stub)
- persistent volume: postgres_data

Local environment strategy:
- `.env.local` for developer defaults
- `.env.azure` only for short-lived cloud rehearsals
- never keep cloud keys enabled in daily local loops

Backup strategy:
- nightly `pg_dump` to local encrypted folder
- weekly compressed archive copy to low-cost object storage only if needed
- migration replay drill monthly on local restore

Local testing strategy:
- run unit tests and deterministic integration tests locally first
- run Postgres-backed integration gate before any cloud run
- run replay/idempotency checks before enabling worker job loops in cloud

## 3) AI Cost Optimization (Storytelling Only)

Non-negotiable boundary:
- AI may generate chronicles, summaries, journals, and historical reports
- AI must not decide simulation outcomes, progression, relationships, or event validity

Cost controls:
- generate chronicle once per sect-day
- store canonical chronicle text and reuse forever
- only regenerate on explicit invalidation events
- batch generation in worker windows
- strict token ceilings by narrative type
- compact prompts from canonical events only
- deduplicate retries by idempotency keys

Caching rules:
- cache key: `(sect_id, simulation_date, chronicle_type, locale, model_version)`
- cache TTL: infinite for immutable daily chronicles
- regenerate only when canonical source events for that key changed

Offline generation opportunities:
- pre-generate low-priority narrative surfaces during off-peak windows
- delay non-critical summaries until queue and budget allow

AI budget targets (planning bands):
- 20 users: EUR 5-15/month
- 50 users: EUR 10-25/month
- 100 users: EUR 20-45/month
- 500 users: EUR 80-220/month
- 1000 users: EUR 150-450/month

These are guardrails, not commitments. Use observed token usage and chronicle open rates to tune.

## 4) Chronicle Cost Strategy

Good policy:
- generate once, store forever, read many times

Avoid:
- generation on page load
- per-open regeneration
- non-idempotent retries

Storage policy:
- canonical chronicle row persisted with deterministic keys
- append-only history for revisions only when source facts changed

Regeneration rules:
- only when event stream materially changes for same day/sect
- never regenerate for cosmetic UI changes
- locale rendering can vary from same canonical payload without re-running expensive simulation logic

Narrative reuse:
- derive journals and summaries from existing chronicle/event payloads
- avoid additional model calls when transform-only text is enough

## 5) Minimum Cloud for Closed Beta (50-200)

Keep cloud baseline minimal:
- 1 region
- 1 API app
- 1 worker app (or job-first worker loops)
- 1 small PostgreSQL flexible server
- 1 ACR
- 1 Key Vault

Container strategy:
- start with min replicas 0-1 where possible
- schedule-intensive jobs run on demand, not always-on
- keep worker throughput small and measurable

PostgreSQL sizing:
- smallest tier that keeps p95 query latency in budget
- increase only when sustained CPU > 70% and active connections trend upward

Monitoring strategy:
- minimal logs
- short retention
- strict ingestion caps
- readiness and error-rate focused alerts only

Storage requirements:
- relational DB for canonical state
- optional low-cost blob only for exported artifacts/backups

Closed Beta planning estimate:
- EUR 50-150/month when kept single-region and low-ingestion observability

## 6) Azure Service Categorization

Use During Alpha:
- Azure OpenAI only for controlled narrative tests
- optional ACR for image parity checks
- optional Key Vault for secret contract rehearsal

Delay Until Beta:
- always-on Container Apps
- PostgreSQL Flexible Server always-on usage
- Application Insights at scale
- multiple environments running continuously

Delay Until Release:
- Redis cache tier
- CDN optimization stack
- multi-region failover
- advanced analytics platforms

Notes:
- local-first means Azure should be a test target, not default runtime, before beta

## 7) Inexpensive Staging Strategy (Ephemeral)

Pattern:
- Create -> Validate -> Destroy

Rules:
- no permanent staging uptime
- spin up staging only for rehearsals, migrations, or release candidates
- destroy staging after validation window closes

Suggested flow:
1. provision staging via script
2. run migration job and smoke checks
3. run rehearsal proof window
4. capture artifacts (reports and key logs)
5. tear down compute resources
6. keep only minimal artifacts and backups

Cost advantage:
- avoids paying for idle replicas and constant log ingestion

## 8) Explicitly Avoided Costs Before Beta

Do not introduce before measured need:
- Redis
- Kubernetes/AKS
- multi-region replication
- dedicated observability suites with long retention
- large logging retention defaults
- enterprise analytics pipelines

Why:
- each adds fixed monthly burn and operational overhead without proving user value

## 9) Mobile Strategy (Health Connect / HealthKit)

Develop mostly local first:
- local ingestion adapters and payload validators
- local sync simulation fixtures
- local duplicate-detection and normalization tests

Cloud becomes necessary when:
- real device sync cohorts need shared account state
- background sync reliability and webhook-like processing are required
- retention evidence justifies persistent mobile backend workloads

Keep boundary:
- health data ingestion provides inputs only
- deterministic server logic computes Momentum and simulation outcomes

## 10) NPC-Heavy World Cost Advantage

Current world ratio:
- 80% NPC sects
- 20% player sects

Cost benefits:
- fewer synchronous player-vs-player interactions
- less real-time matchmaking pressure
- lower peak concurrency requirements
- more simulation can run in controlled batch windows
- reduced need for always-on low-latency infrastructure

Operational implication:
- prioritize deterministic batch pipelines over real-time distributed systems

## 11) Strict Scaling Gates

Do not add Redis until all are true for 14 consecutive days:
- p95 API latency > 400 ms on read-heavy endpoints
- database CPU > 70% sustained during peak windows
- cacheable read ratio > 60% on hotspot endpoints

Do not add dedicated cache layer until all are true for 14 days:
- repeated identical read payloads dominate top endpoints
- query optimization/indexing no longer fixes p95 latency
- cost of DB scale-up exceeds projected cache cost

Do not add dedicated observability suite until all are true:
- incident MTTR exceeds 45 minutes for 3+ incidents/month
- minimal logs cannot isolate root cause in production
- retention/debug value is demonstrated by postmortems

Do not add additional permanent environments until all are true:
- release frequency >= 3 production deployments/week
- deployment risk requires isolated pre-prod validation
- ephemeral staging cannot support required QA cadence

Do not add multi-region until all are true:
- active users in second region justify latency/SLA target
- measured revenue/retention risk from single-region incidents
- runbooks and data consistency strategy are validated

## 12) FinOps Operating Model

Monthly budget envelopes:
- Solo Development: EUR 0-20
- Closed Alpha (20-50): EUR 20-50
- Closed Beta (50-200): EUR 50-150
- Open Beta (200-1000): EUR 150-500
- Version 1.0: metric-justified

Guardrails:
- set Azure budget alerts at 50%, 80%, 100% of monthly cap
- enforce diagnostic ingestion caps on every workspace
- default short log retention and minimum quotas
- disable Log Analytics ingestion and server-side engagement telemetry storage (`ENABLE_SERVER_TELEMETRY=false`, `ENABLE_LOG_ANALYTICS=false`) by default until live release to minimize database write volume and cloud ingestion spend
- review top cost drivers weekly
- require a written "metric gained" note for every new paid service

Emergency brake protocol:
1. disable diagnostic settings on high-volume resources
2. set Log Analytics ingestion/query access to disabled when incident-level spend appears
3. cap workspace daily quota to minimum allowed
4. pause non-critical jobs
5. keep only readiness-critical telemetry until spend stabilizes

## 13) Recommended Philosophy

- Build simulations before servers
- Keep cloud optional until retention is proven
- Use deterministic event pipelines for reliability and low ops burden
- Treat AI as presentation cost, not gameplay engine
- Prefer reversible architecture moves over irreversible platform commitments

## 14) Success Criteria

This plan is successful when it enables:
- full alpha development locally
- minimal Azure spending while validating core engagement metrics
- meaningful closed alpha and beta rehearsals without always-on burn
- scaling decisions tied to retention and measurable bottlenecks

Proof target before major spend:
- players return because they care about stories, sect identity, and social progression
- not because infrastructure was overbuilt early
