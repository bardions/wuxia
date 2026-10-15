---
name: worker-plane-alpha
description: "Use for minimal production-safe worker execution design and implementation in Wuxia using FastAPI, PostgreSQL, outbox, and Azure Container Apps only."
---

# Worker Plane Alpha Skill

Use this skill when the task is to operationalize simulation execution, run finalization, outbox processing, and chronicle completion for closed alpha.

## Use this skill when
- worker execution is missing or partially wired
- duplicate processing risks exist under retries or crashes
- leasing, advisory locks, and stale lease recovery need review
- rollout must stay inside Azure Container Apps without extra brokers
- idempotency and replay safety must be proven before launch
- Archive-fire site projection runs in the normal outbox cycle with row locks, per-row savepoints, retry/dead-letter transitions, and PostgreSQL rollback/replay coverage. Keep only the producer command explicit and unscheduled; preserve the same-session transaction between projection writes and outbox publication.
- Historical sites may carry an optional source-supplied `resolution_profile`; null profiles and missing canonical agent power inputs must block resolver execution. A profile-presence flag is not proof that all resolver inputs are ready.

## Hard constraints
- Reuse existing application services and pipelines.
- PostgreSQL is the source of truth.
- Azure Container Apps only.
- No Kubernetes, Service Bus, RabbitMQ, or new distributed queue infrastructure.
- Keep AI in chronicle rendering only.

## Required architecture pattern
1. Single worker image, one process with modular loops.
2. `SELECT ... FOR UPDATE SKIP LOCKED` leasing for row claims.
3. Advisory locks only for singleton sweeps and global loops.
4. Explicit retry and dead-letter states with persisted diagnostics.
5. Idempotent success semantics for deterministic duplicate attempts.

## Required verification evidence
- focused tests for run finalization, outbox processing, and chronicle completion
- Postgres-backed replay run proving no duplicate canonical world events
- lease expiry recovery verification
- dead-letter requeue verification
- telemetry snapshot with queue depth, lag, retries, and dead-letter counts
- explicit deploy/runtime contract proof that API and worker revisions declare `SIMULATION_SCHEDULER_MODE=job`, with `WORKER_SHADOW_MODE=true` only for staging burn-in and `false` for active production worker mode
- staging 50-100 user rehearsal report showing PASS/FAIL against lag, failed-message, dead-letter, chronicle failure-rate, average latency, p95 latency, and simulation-failure thresholds

## Token usage defaults
- search first, then open only files that directly affect claim/lease/retry paths
- expand context in small rounds (max 3 files) unless replay evidence is insufficient
- keep reports concise: changed behavior, verification result, residual risk, next action
- use `docs/ai/token-usage-playbook.md` for escalation and output-compression rules

## Deliverable checklist
- architecture diagram
- topology and scaling notes
- leasing and lock strategy
- lifecycle and failure recovery rules
- idempotency matrix
- telemetry and alerts
- phased rollout with rollback
- docs updates in package, architecture, and AI context references
