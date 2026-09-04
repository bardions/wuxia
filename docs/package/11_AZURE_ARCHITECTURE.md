# Azure Architecture

## Purpose

This document defines the recommended Azure deployment architecture for Wuxia.

## Assumptions

- This package uses Azure Container Apps as the primary FastAPI hosting target.
- PostgreSQL runs on Azure Database for PostgreSQL Flexible Server.
- Container Apps Jobs own migration and scheduled asynchronous execution.
- Azure OpenAI is used only for chronicles, journals, dialogue, and story generation.
- GitHub Actions is the CI/CD control plane.

## Infrastructure Diagram

```mermaid
flowchart TD
    Client[Mobile Client / Web Admin]
    FrontDoor[Azure Front Door]
    ContainerApps[Azure Container Apps<br/>FastAPI]
    Jobs[Container Apps Jobs<br/>Migrations and Retries]
    Postgres[(Azure PostgreSQL<br/>Flexible Server)]
    OpenAI[Azure OpenAI]
    Insights[Application Insights]
    KV[Key Vault]
    GH[GitHub Actions]

    Client --> FrontDoor --> ContainerApps
    ContainerApps --> Postgres
    ContainerApps --> OpenAI
    ContainerApps --> KV
    ContainerApps --> Insights

    Jobs --> Postgres
    Jobs --> OpenAI
    Jobs --> KV
    Jobs --> Insights

    GH --> ContainerApps
    GH --> Jobs
```

## Deployment Model

Closed-alpha worker topology reference:

- `docs/architecture/worker-execution-plane-closed-alpha.md`

### Container Apps

Use Azure Container Apps for the FastAPI application.

Responsibilities:

- public API serving
- auth boundary
- lightweight orchestration and query APIs
- administrative operations

Closed alpha split:

- `wuxia-api` serves request/response traffic only
- `wuxia-worker` (separate Container App) runs simulation finalization, outbox processing, chronicle completion, and retry/dead-letter loops
- `wuxia-migrate` (Container Apps Job) runs Alembic before rollout

Why Container Apps:

- managed container runtime without AKS operational overhead
- revision-based rollout and rollback model
- straightforward ACR integration
- native fit with dedicated migration/scheduler jobs

### Azure PostgreSQL

Use Azure Database for PostgreSQL Flexible Server.

Responsibilities:

- system of record
- relational query surface
- event-sourcing storage
- story and simulation history

### Azure OpenAI

Used only for:

- chronicles
- storytelling
- journals
- dialogue

Not used for:

- agent decisions
- combat outcomes
- relationship calculations
- memory decay or skill progression

### Container Apps Jobs

Use Jobs for:

- Alembic migration execution before API rollout
- daily simulation trigger
- outbox and chronicle retry workflows
- maintenance jobs
- asynchronous cleanup and archival

Closed alpha recommendation:
- keep recurring worker execution in the always-on `wuxia-worker` app
- keep one-shot lifecycle tasks in Jobs (migrations and explicit maintenance runs)

### Story-chain and narrative guardrails

The simulation must keep causal continuity across days using the durable `story_event_chains` ledger. Each scheduled step must be replayable and linked back to its root event so day-to-day narrative arcs remain consistent.

Operational expectations:

- `pending` steps are processed in chronological order
- successful materialization stores `produced_event_id` and flips the row to `published`
- retryable failures remain `failed` until the retry budget is exhausted
- exhausted failures become `dead_letter` for admin review or replay
- Azure OpenAI only summarizes these committed facts; it never invents missing causes, mechanics, or outcomes
- the dead-letter transition requires a persisted `last_error`, incremented `retry_count`, and `dead_lettered_at` timestamp; silent retry loops are not allowed
- replay must be idempotent: repeated processing of the same story-chain step or outbox payload must not create duplicate world events or duplicate chain rows
- local Postgres validation is a deployment prerequisite before Azure rollout, because cloud drift can mask event-store or scheduling defects that only appear when the durable path is exercised

## Environment Model

- `dev`
- `staging`
- `production`

Each environment should have:

- isolated app settings
- isolated databases or clearly partitioned dev resources
- environment-specific OpenAI deployment settings

## CI/CD

### Pipeline Stages

1. lint and typecheck
2. unit tests
3. build artifact
4. deploy to staging
5. run smoke tests
6. manual approval for production
7. deploy production Container App revision
8. verify revision health and traffic

### GitHub Actions Plan

- `ci.yml`: Ruff, mypy, pytest, package validation
- `deploy-staging.yml`: build image, run migration job, deploy Container App revision, smoke test
- `deploy-production.yml`: same sequence with manual production dispatch and approvals

## Monitoring

### Application Insights

Track:

- request rate
- latency
- failure rate
- dependency calls to PostgreSQL and Azure OpenAI
- scheduler and Functions success rates
- outbox retry/dead-letter counts
- chronicle completion success rate
- daily simulation run failures

Expose via admin API:

- `GET /api/v1/admin/events/metrics/daily`

### Alerts

- 5xx spikes
- failed daily simulation
- growing chronicle backlog
- unexpected Azure OpenAI error bursts
- DB connection saturation

## Security

- Managed Identity for Container App and Container Apps Jobs
- Key Vault for secrets
- Front Door WAF in production
- private database access
- restricted CORS
- production auth boundary for all write endpoints

## Cost Estimates

These are rough monthly planning bands only.

### Development

- Container Apps: $20 to $60
- PostgreSQL: $30 to $80
- Jobs: $0 to $20
- Azure OpenAI: $10 to $60
- Application Insights and logs: $10 to $40

Estimated total:

- $75 to $270 per month

### Small Production

- Container Apps: $80 to $250
- PostgreSQL: $150 to $400
- Jobs: $10 to $60
- Azure OpenAI: $50 to $300
- Application Insights and logs: $40 to $150
- Front Door: $35 to $120

Estimated total:

- $365 to $1,250 per month

## Domain Impact Notes

### Agents

- daily simulation must be schedulable and observable

### Relationships

- background processing must preserve deterministic social transitions

### Memories

- memory-heavy sects increase event volume and narrative generation pressure

### Events

- event sourcing and outbox reliability directly affect correctness and story integrity