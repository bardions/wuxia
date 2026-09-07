# ADR-0006: Daily Simulation Uses an External Scheduler and a Dedicated Worker

**Status:** Accepted  
**Date:** 2026-09-02  
**Deciders:** Lead Architect

## Context

Chronicles of the Unknown needs a once-per-day simulation pipeline:

- settle player activity
- generate and allocate Qi
- execute deterministic agent decisions
- persist events
- generate chronicle prose

The stack is async-first and will eventually run with multiple web replicas. Running a scheduler inside FastAPI workers would create duplicate daily runs and unclear ownership of long-running jobs.

## Decision

The daily simulation pipeline runs in a dedicated worker process triggered by an external scheduler.

- Production scheduler: Azure Container Apps Job, Kubernetes CronJob, or host cron
- Worker entrypoint: `python -m wuxia.application.simulation.scheduler --date YYYY-MM-DD`
- Exclusivity: PostgreSQL advisory lock keyed by simulation date
- Event durability: persist events before downstream chronicle generation
- Chronicle generation: retryable and non-blocking for gameplay completion

## Rationale

- Prevents duplicate execution across web replicas
- Keeps API latency isolated from daily batch workload
- Matches the existing async-first architecture
- Preserves the rule that LLM failures never block deterministic gameplay state changes
- Simplifies ops: one job, one run record, one lock owner

## Consequences

- A new application-layer scheduler entrypoint is required
- A `simulation_runs` table should be added to track started/completed/failed runs
- Chronicle generation becomes a warning-capable post-event phase rather than a transactional requirement
- Local development can still invoke the worker manually for a given date

## Rejected Alternatives

### In-process APScheduler inside FastAPI

Rejected because:

- every replica may start its own scheduler
- graceful restart semantics are weak
- long-running jobs compete with request-serving capacity

### Inline chronicle generation during event writes

Rejected because:

- it couples gameplay completion to network-bound LLM calls
- it violates the desired outbox and retry model
- it expands the failure surface of the deterministic path