# Alpha Rehearsal Threshold Report (production)

- Overall result: PASS
- Target user range: 50-100
- Resource group: wuxia-prod-northeurope-rg
- API app: wuxia-api-prod
- Worker app: wuxia-worker-prod
- Metric date: 2026-09-09
- Rehearsal duration: 15 minutes
- Samples collected: 30

## Gate Results

| Check | Observed | Threshold | Result |
|---|---:|---:|---|
| Readiness responses | 0 non-200 samples | 0 non-200 samples | PASS |
| Outbox lag | 0s | <= 120s | PASS |
| Failed outbox messages | 0 | <= 10 | PASS |
| Dead-letter messages | 0 | <= 0 | PASS |
| Chronicle failure rate | n/a (0 attempts) | <= 10.00% | PASS |
| Average chronicle latency | 0.00s | <= 900.00s | PASS |
| P95 chronicle latency | 0.00s | <= 1200.00s | PASS |
| Simulation failures | 0 | <= 0 | PASS |

## Observed Peaks

- Max queue pending: 0
- Max queue failed: 0
- Max queue dead-letter: 0
- Max oldest pending age: 0s
- Min chronicle success rate: n/a (0 attempts)
- Max average chronicle latency: 0.00s
- Max p95 chronicle latency: 0.00s
- Max simulation failures: 0

## Triggered Alerts

- None

## Recommendation

- Rehearsal gate passed. Continue with threshold review, live alert tuning, and alpha go/no-go evidence capture.
