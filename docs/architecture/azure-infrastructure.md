# Azure Infrastructure

## Goal

Deploy Chronicles of the Unknown on Azure with four managed service pillars:

- FastAPI application tier
- PostgreSQL data tier
- Azure OpenAI storytelling tier
- Container Apps Jobs background integration tier

The design must preserve current project constraints:

- FastAPI is async-first
- PostgreSQL is the system of record
- Azure OpenAI is used only for storytelling
- deterministic gameplay and daily simulation remain pure application logic

## Cost-First Deployment Posture (Until Beta)

Before retention and engagement are proven, Azure is a validation target, not the default runtime.

Default posture:
- run frontend, API, worker, and PostgreSQL locally for daily development
- use Azure only for short-lived rehearsal windows, migration checks, and deployment contract verification
- avoid always-on staging and nonessential telemetry ingestion

Defer these until measured demand justifies them:
- multi-region topology
- Redis/distributed cache tiers
- high-retention observability stacks
- permanent production-like staging

Reference:
- `docs/architecture/cost-minimization-roadmap.md`

## Architecture Diagram

```mermaid
flowchart TD
    Client[Mobile App / Web Client]
    FrontDoor[Azure Front Door or Application Gateway]
    ACA[Azure Container Apps<br/>FastAPI API]
    Jobs[Azure Container Apps Jobs<br/>Background Jobs]
    PG[(Azure Database for PostgreSQL<br/>Flexible Server)]
    AOAI[Azure OpenAI<br/>Storytelling Only]
    KV[Azure Key Vault]
    Monitor[Azure Monitor + Log Analytics + App Insights]
    ACR[Azure Container Registry]
    GitHub[GitHub Actions]

    Client --> FrontDoor
    FrontDoor --> ACA
    ACA --> PG
    ACA --> AOAI
    ACA --> KV
    ACA --> Monitor

    Jobs --> PG
    Jobs --> AOAI
    Jobs --> KV
    Jobs --> Monitor

    GitHub --> ACR
    GitHub --> ACA
    GitHub --> Jobs

    ACA -. emits events / invokes jobs .-> Jobs
```

## Service Roles

### FastAPI on Azure Container Apps

Use Azure Container Apps for the main API.

Responsibilities:

- serve `/player`, `/agents`, `/events`, `/chronicle`, `/steps`, `/allocate-qi`
- serve `/api/v1/auth/*`, `/api/v1/simulation/daily/*`, and `/api/v1/admin/events/*`
- own request/response lifecycle and transaction boundaries
- call PostgreSQL for authoritative state
- call Azure OpenAI only for chronicle generation paths

Why Container Apps:

- managed container runtime without AKS operational overhead
- autoscaling on HTTP concurrency
- revisions and zero-downtime rollout support
- easy GitHub Actions deployment path

Recommended initial shape:

- 1 environment shared by API and Jobs-related support components
- 1 production API app
- min replicas: 1
- max replicas: 3 to 5 initially
- CPU / memory: start at 0.5 to 1 vCPU and 1 to 2 GiB

### Azure Database for PostgreSQL Flexible Server

Use PostgreSQL Flexible Server as the primary state store.

Responsibilities:

- store sects, agents, events, stories, activities, rival sects, and simulation data
- support async SQLAlchemy access through private networking
- provide PITR backups and high-availability options when needed

Recommended initial shape:

- burstable or small general-purpose tier for development/staging
- general-purpose in production once concurrency becomes steady
- automated backups enabled
- private access only

### Azure OpenAI

Use Azure OpenAI only for storyteller and chronicle generation.

Responsibilities:

- generate daily sect chronicles
- generate rival-sect chronicles
- never make decisions for gameplay, economy, skill progression, or combat

Cost controls:

- one chronicle call per sect-day instead of one call per event
- use compact prompts with ranked event lists
- strict token budgets by story type
- async retry outside the request-critical path when possible

### Container Apps Jobs

Use Container Apps Jobs for time-driven and event-driven background workloads.

Responsibilities:

- trigger daily simulation pipeline
- dispatch chronicle generation retries
- process outbox or post-event integrations if needed
- run periodic cleanup, retention, and ops jobs

Why Jobs:

- keeps deployment/runtime model aligned with API hosting stack
- natural fit for batch and retry workflows
- supports manual, schedule, and event-trigger job patterns
- isolates long-running or schedule-driven tasks from the API tier

Recommended split:

- one schedule-triggered job for daily simulation kickoff
- one schedule or event-triggered job for chronicle retries and post-processing

## Network and Security

### Network

- deploy ACA, Jobs, and PostgreSQL in one Azure region first
- use VNet integration for ACA and Jobs where supported by the chosen plan
- keep PostgreSQL private; no public DB access in production
- put Front Door or Application Gateway in front only when you need WAF, custom domains, or multi-region routing

### Secrets

- store DB credentials, OpenAI keys, and app secrets in Azure Key Vault
- inject secrets into ACA and Jobs through managed identity where possible
- do not store production secrets in GitHub Actions secrets except where bootstrap is unavoidable

### Identity

- enable managed identity for ACA and Jobs
- grant least-privilege Key Vault access
- separate staging and production identities

## Deployment Plan

### Environments

- `dev`: cheapest shared environment, no HA, permissive diagnostics
- `staging`: production-like topology, smoke tests, realistic OpenAI toggles
- `prod`: isolated environment, guarded rollout, alerts enabled

### Provisioning Order

1. Resource group
2. Log Analytics workspace and Application Insights
3. Container Registry
4. Key Vault
5. PostgreSQL Flexible Server
6. Container Apps environment
7. FastAPI Container App
8. Container Apps Jobs
9. Front Door or Application Gateway if required

### Application Deployment Steps

1. Build FastAPI container image
2. Push image to ACR
3. Apply database migrations before traffic shift
4. Deploy new ACA revision
5. Run post-deploy smoke checks
6. Route full traffic to the new revision
7. Deploy Container Apps Jobs revisions

### Rollback Plan

- API: shift traffic back to the previous ACA revision
- Jobs: redeploy last known good job image
- Database: avoid rollback-by-schema when possible; use forward fixes or controlled restore only for severe incidents

## CI/CD

### Source Control Model

- GitHub as source of truth
- pull requests required for `main`
- branch protection with required status checks

### Pipeline Stages

```mermaid
flowchart LR
    PR[Pull Request]
    Lint[Lint / Typecheck / Unit Tests]
    Build[Build API Image and Job Image]
    Scan[Dependency and Container Scan]
    StageDeploy[Deploy to Staging]
    Smoke[Smoke Tests]
    Approve[Manual Approval]
    ProdDeploy[Deploy to Production]
    Verify[Post-Deploy Verification]

    PR --> Lint --> Build --> Scan --> StageDeploy --> Smoke --> Approve --> ProdDeploy --> Verify
```

### Recommended GitHub Actions Workflows

- `ci.yml`
  - install dependencies
  - run Ruff, mypy, and targeted pytest suites
  - build FastAPI container
  - build or validate job image commands

- `deploy-staging.yml`
  - trigger on merge to `main`
  - publish image to ACR
  - deploy ACA revision to staging
  - update migration/scheduler jobs in staging
  - run smoke tests against staging URLs

- `deploy-prod.yml`
  - trigger on GitHub release or manual dispatch
  - reuse vetted image digest from staging
  - run Alembic migrations
  - deploy ACA and Jobs to production
  - run post-deploy verification

### CI/CD Guardrails

- fail build if `openai` imports appear outside `infrastructure/ai/`
- run schema drift checks where possible
- require image vulnerability scan pass for production deploy
- prefer immutable image digests over mutable tags

## Monitoring

### Telemetry Stack

- Azure Monitor
- Log Analytics
- Application Insights

### Key API Metrics

- request rate
- p50, p95, p99 latency
- 4xx and 5xx rates
- DB query latency
- connection pool saturation
- chronicle generation latency
- chronicle success rate
- daily active sects
- simulation failure count
- qi generated and qi spent per day
- agent actions and events generated per day
- AI cost per chronicle

### Key Function Metrics

- timer trigger success rate
- job duration
- retry counts
- dead-letter or failed invocation count

### Key Data Metrics

- PostgreSQL CPU, memory, storage growth
- slow query count
- active connections
- replication or backup health where enabled

### Key OpenAI Metrics

- requests per day
- tokens per chronicle type
- cost per day
- error rate and timeout rate

### Alerts

- API 5xx above threshold for 5 to 10 minutes
- PostgreSQL CPU above sustained threshold
- failed daily simulation job
- chronicle backlog older than threshold
- sudden OpenAI token or spend spike

## Cost Estimates

These are rough monthly planning bands, not quote-accurate pricing.
Use Azure Pricing Calculator before commitment.

### Development

- Azure Container Apps: $20 to $60
- PostgreSQL Flexible Server: $30 to $80
- Container Apps Jobs: $0 to $15
- Azure OpenAI: $10 to $50
- Monitoring / logs: $10 to $40

Estimated total:

- $70 to $245 per month

### Small Production

- Azure Container Apps: $80 to $250
- PostgreSQL Flexible Server: $150 to $400
- Container Apps Jobs: $10 to $50
- Azure OpenAI: $50 to $300
- Monitoring / logs: $40 to $150
- Front Door or App Gateway if used: $35 to $120

Estimated total:

- $365 to $1,270 per month

### Main Cost Drivers

- PostgreSQL compute and storage
- Azure OpenAI token volume
- log retention and high-cardinality telemetry
- always-on API replica count

### Cost Reduction Levers

- batch chronicle generation aggressively
- keep min replicas low outside peak hours
- prune noisy logs and shorten retention in non-prod
- use dev/staging schedules to shut down nonessential environments
- move expensive chronicle retries off the synchronous request path

## Recommended Production Baseline

- Azure Container Apps for FastAPI
- Azure Database for PostgreSQL Flexible Server with private access
- Container Apps Jobs for daily simulation and retry jobs
- Azure OpenAI for chronicle generation only
- Azure Key Vault for secrets
- Azure Monitor + App Insights + Log Analytics for observability

This is the smallest production-ready Azure shape that matches the current codebase and architectural rules without introducing Kubernetes-level operational complexity.