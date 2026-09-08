# Worker Execution Plane (Closed Alpha)

## Scope

This document defines the smallest production-safe worker architecture for a 20-50 player closed alpha.

Constraints:
- reuse existing simulation, event store, outbox, and chronicle code paths
- PostgreSQL remains the source of truth
- Azure Container Apps only
- no Kubernetes, Service Bus, RabbitMQ, or extra broker infrastructure

## 1) Architecture Diagram

```mermaid
flowchart LR
    API[Container App: wuxia-api] -->|enqueue run| DB[(PostgreSQL)]

    subgraph WorkerPlane[Container App: wuxia-worker]
        W1[Simulation Claimer]
        W2[Run Finalizer]
        W3[Outbox Processor]
        W4[Chronicle Completer]
        W5[Retry and DLQ Handler]
    end

    W1 --> DB
    W2 --> DB
    W3 --> DB
    W4 --> DB
    W5 --> DB

    W4 --> AOAI[Azure OpenAI]

    API --> INS[Application Insights]
    W1 --> INS
    W2 --> INS
    W3 --> INS
    W4 --> INS
    W5 --> INS
```

Design note:
- keep one worker codebase and one worker container image
- responsibilities are modular loops inside the same process for minimal operational complexity

## 2) Container Apps Topology

Closed alpha topology:
- `wuxia-api` (Container App)
- `wuxia-worker` (Container App, always-on, min replicas: 1)
- `wuxia-migrate` (Container Apps Job, run on deploy)

Deployment contract:
- set `SIMULATION_SCHEDULER_MODE=job` on both `wuxia-api` and `wuxia-worker`
- keep `WORKER_SHADOW_MODE=true` in staging burn-in and `false` in production active mode

`wuxia-worker` runtime loops:
- loop A: claim and finalize simulation runs
- loop B: process outbox rows
- loop C: process chronicle completions and retries
- loop D: stale lease recovery and dead-letter sweeps

Scaling guidance (alpha):
- start with single replica worker for strict ordering simplicity
- optional scale-out to 2 replicas only after lock/lease metrics are stable
- cap worker concurrency via env vars, not by adding infrastructure

## 3) Database Leasing Strategy

Use row-level lease columns on work tables (`daily_simulation_runs`, `event_outbox`, and any completion queue table):
- `status` (`pending|processing|failed|published|dead_letter`)
- `leased_by` (worker instance id)
- `lease_expires_at` (UTC)
- `retry_count`, `max_retries`
- `last_error`, `dead_lettered_at`

Claim pattern:
1. `SELECT ... FOR UPDATE SKIP LOCKED` for eligible rows (`pending` or retryable `failed`)
2. set `status=processing`, `leased_by`, `lease_expires_at=now()+lease_ttl`
3. commit quickly
4. process outside the claim transaction where possible

Recovery pattern:
- periodic sweep moves expired `processing` leases back to `failed` with `last_error='processing lease expired'`
- retries use exponential backoff based on `retry_count`

Outbox lease implementation details:
- claim writes `status=processing`, `leased_by`, `processing_started_at=now()`, and `lease_expires_at=now()+lease_ttl`
- reclaim is based on `lease_expires_at <= now()`, not `created_at`
- compatibility fallback for older rows: if `lease_expires_at` is null, reclaim only when `processing_started_at` is older than the stale cutoff

## 4) PostgreSQL Advisory Lock Strategy

Use advisory locks only for coarse singleton guards, not per-row work dispatch.

Recommended keys:
- `worker:run-finalization`
- `worker:outbox-drain`
- `worker:chronicle-completion`
- `worker:lease-recovery`

Rules:
- each loop attempts `pg_try_advisory_lock(hashtext(lock_name))`
- if lock not acquired, skip this tick (another replica is active)
- release lock on loop completion or process exit

Why both leases and advisory locks:
- leases prevent duplicate row work
- advisory locks prevent two replicas from running expensive global sweeps simultaneously

## 5) Job Lifecycle

Lifecycle for each work item:
1. `pending`
2. `processing` (leased)
3. `published` (success terminal)
4. `failed` (retryable)
5. `dead_letter` (terminal after retry budget)

State transitions:
- success: `processing -> published`
- retryable failure: `processing -> failed` with incremented `retry_count`
- exhausted retries: `failed -> dead_letter` and set `dead_lettered_at`
- crash recovery: expired `processing -> failed`

## 6) Failure Recovery Design

Crash-safe behavior:
- all state transitions persisted before acknowledging completion
- on startup, worker immediately runs stale lease recovery pass
- replay-safe processors can re-handle the same logical item without duplicate effects
- `mark_published` and `mark_failed` clear `leased_by`, `lease_expires_at`, and `processing_started_at` so completed/failed rows are not falsely reclaimed later

Operational recovery:
- admin endpoint requeue from dead-letter already exists and remains canonical recovery path
- requeue sets item to `pending` and clears terminal failure fields except audit history fields

## 7) Idempotency Rules

Mandatory idempotency boundaries:
- simulation finalization idempotent by `run_id`
- event-store append idempotent by deterministic event id + stream/version checks
- outbox dispatch idempotent by `event_outbox.event_id` uniqueness
- story-chain materialization idempotent by deterministic step identity and duplicate suppression
- chronicle completion idempotent by unique `(sect_id, simulation_day)` or run-bound key

Implementation guidance:
- keep current deterministic id generation paths
- treat unique-constraint conflicts as success-equivalent when payload identity matches
- never emit a second canonical world event for the same deterministic identity

## 8) Telemetry Requirements

Minimum telemetry for alpha:
- queue depth by status for runs/outbox/chronicle completions
- lease age and expired lease count
- retries per item type and dead-letter rate
- run finalization latency (p50/p95)
- chronicle generation latency and fallback rate
- outbox end-to-end lag (created to published)
- worker loop heartbeat timestamp

Alerts:
- dead-letter count > 0 for critical item classes
- queue lag above threshold for more than N minutes
- no successful run finalization in expected daily window
- chronicle fallback spikes indicating AI dependency degradation

## 9) Alpha Implementation Plan

Phase 1 (2-3 days): worker entrypoint and loop wiring
- add worker process entrypoint reusing existing `SimulationService` and outbox components
- add loop scheduler with bounded concurrency and graceful shutdown

Phase 2 (2-3 days): leasing and advisory lock hardening
- ensure claim queries use `FOR UPDATE SKIP LOCKED`
- add advisory lock guards for singleton sweeps
- add stale lease recovery pass

Phase 3 (2-3 days): retry/dead-letter correctness
- standardize retry increment, backoff, `last_error`, `dead_lettered_at`
- validate admin requeue flow and idempotent replay behavior

Phase 4 (2 days): telemetry and alert baselines
- emit required metrics and structured logs
- define closed-alpha alert thresholds and runbook steps

Phase 5 (1-2 days): verification gate
- run focused unit + Postgres integration tests
- run 7-day replay simulation without duplicate canonical event side effects

## 10) Rollout Strategy

Step 1: Staging shadow mode
- deploy worker with processing disabled except telemetry and lease scans
- validate lock behavior and queue observation

Step 2: Staging active mode
- enable run finalization and outbox processing
- execute replay/idempotency test suite and observe 48 hours

Step 3: Production canary
- enable worker at single replica for one tenant/sect subset if supported, else low traffic window
- monitor lag, retries, dead-letters, and chronicle latency

Step 4: Closed alpha go-live
- open to 20-50 players
- freeze new gameplay features until reliability SLOs are stable for 7 consecutive days

Rollback plan:
- scale worker to zero replicas
- retain API availability
- use admin requeue after issue fix
- redeploy worker with same deterministic idempotency keys to resume safely
