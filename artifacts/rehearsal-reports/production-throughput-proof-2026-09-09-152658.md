# Production Throughput Proof Summary

- Environment: production
- Metric date: 2026-09-09
- Deploy image: `wuxiaplatformacr.azurecr.io/wuxia-api:ops-20260909151235`
- API app: `wuxia-api-prod`
- Worker app: `wuxia-worker-prod`
- Cohort size: 4

## Deployment Verification

- `/healthz`: 200
- `/readyz`: 200 immediately after deploy
- `POST /api/v1/admin/events/rehearsal/seed-sects`: 200
- `GET /api/v1/admin/events/metrics/operational-dashboard`: 200 with bearer + `X-Admin-Key`

## First Throughput Proof Result

- Registered users: 4
- Seed response: `created_count=4`, `existing_count=0`, `missing_players=[]`
- Enqueue status counts: `202=2`, `500=2`
- Enqueued runs: 2
- Poll where attempts first observed: 2
- Process completions total: 0

Dashboard snapshot:

- `chronicle_attempts=2`
- `chronicle_success_rate=0.0`
- `avg_chronicle_latency_seconds=0.0`
- `p95_chronicle_latency_seconds=0.0`
- `simulation_failures=2`
- `queue_dead_letter=0`
- `alerts_count=8`

## Artifact Set

- Threshold report: `artifacts/rehearsal-reports/alpha-rehearsal-report-2026-09-09-152658.md`
- Raw samples: `artifacts/rehearsal-reports/alpha-rehearsal-samples.FNr9H6.ndjson`

## Gate Outcome

- Core proof target achieved: `chronicle_attempts > 0`
- Rehearsal gate outcome: FAIL

Primary observed failures:

- Chronicle failure rate remained 100%
- Simulation failures reached 2
- `/readyz` returned 503 in 3 of 4 sampled intervals due to outbox lag exceeding the 120s threshold
