# Player Mutation Replay Retention and Observability

## Scope

This policy covers rows in `player_mutation_idempotency`. It does not change simulation authority, gameplay outcomes, or the canonical event stream.

## Retention

- Keep replay rows for 7 days after `created_at`.
- Seven days covers the supported client retry window for transient outages and delayed response recovery.
- Cleanup must be a bounded, idempotent maintenance job. It must delete only rows older than the retention cutoff and may run in batches.
- Do not delete a row while its mutation transaction is active; the cleanup query must use a committed cutoff captured at job start.
- A future retention change requires an explicit migration/runbook update and a client retry-horizon review.

## Replay behavior

- Same player, operation, key, and request hash returns the stored response.
- Same player, operation, and key with a different request hash returns `409 IDEMPOTENCY_KEY_CONFLICT`.
- The raw key and request payload are never written to logs or metrics.
- Stored response payloads remain in PostgreSQL for the retention window and are not copied into telemetry.

## Observability

Record bounded counters and latency histograms only:

- `player_mutation_replay_hit_total` by operation.
- `player_mutation_key_conflict_total` by operation.
- `player_mutation_first_commit_total` by operation.
- `player_mutation_replay_lookup_latency_ms` by operation.
- `player_mutation_replay_rows_expired_total` for cleanup activity.

The first four counters are exposed through the admin replay-metrics endpoint; cleanup returns the expired-row count and emits no player-facing event. Operation values are the existing fixed mutation operation names, not caller-controlled labels.

Allowed dimensions are operation and outcome. Do not include player IDs, idempotency keys, request hashes, event IDs, payloads, access tokens, or response bodies.

Replay hits and conflicts are operational signals, not gameplay events and must not enter engagement or retention metrics.

## Acceptance checks before cleanup/metrics

- PostgreSQL tests prove same-key replay, concurrent same-key replay, and changed-payload conflict.
- Cleanup is dry-run tested against rows inside and outside the retention window.
- Metrics cardinality is bounded to the fixed operation vocabulary.
- The staging rehearsal confirms replay hits and conflicts do not change canonical event counts.

The cleanup entry point is `POST /api/v1/admin/events/player-mutation-replay/cleanup`; its default retention is 7 days and its batch size is bounded. Metrics are available from `GET /api/v1/admin/events/metrics/player-mutation-replay`.
