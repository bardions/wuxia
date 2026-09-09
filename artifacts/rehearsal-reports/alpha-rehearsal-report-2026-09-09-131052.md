# Alpha Rehearsal Threshold Report (staging)

- Overall result: FAIL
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
| Chronicle failure rate | 100.00% | <= 10.00% | FAIL |
| Average chronicle latency | 0.00s | <= 900.00s | PASS |
| P95 chronicle latency | 0.00s | <= 1200.00s | PASS |
| Simulation failures | 0 | <= 0 | PASS |

## Observed Peaks

- Max queue pending: 0
- Max queue failed: 0
- Max queue dead-letter: 0
- Max oldest pending age: 0s
- Min chronicle success rate: 0.00%
- Max average chronicle latency: 0.00s
- Max p95 chronicle latency: 0.00s
- Max simulation failures: 0

## Triggered Alerts

- CHRONICLE_FAILURE_RATE: 30 sample(s)

## Recommendation

- Rehearsal gate failed. Tune worker cadence, queue thresholds, or chronicle throughput before widening alpha exposure.
