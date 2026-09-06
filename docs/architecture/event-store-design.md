# Event Store Design

## Goals

- replayable world history
- per-stream versioning
- optimistic concurrency
- idempotent writes
- transactional outbox
- dead-letter support
- support post-alpha inter-player sect interaction without changing event-sourcing fundamentals

## Aggregate Strategy

- stream identity: `stream_id` (UUID), usually sect scoped for day-to-day simulation
- optional finer streams for high-churn entities (agent-level streams)
- each stream is append-only with monotonic `stream_version`
- `event_id` is globally unique for idempotency

Post-alpha expansion rule:

- inter-player interaction should still be represented as canonical events attached to stable streams
- player-owned and NPC-owned counterparties differ in source data, not in event-store guarantees

## PostgreSQL Tables

### world_events

- append-only immutable events
- `global_position BIGSERIAL` provides total ordering
- `UNIQUE(stream_id, stream_version)` enforces optimistic concurrency outcome
- `UNIQUE(event_id)` enforces idempotent write key

### event_outbox

- post-commit dispatch queue
- `idempotency_key` prevents duplicate downstream side effects
- status lifecycle: `pending -> processing -> published` and retry/dead-letter flows
- retry fields: `retry_count`, `max_retries`, `next_retry_at`, `last_error`, `dead_lettered_at`

## Replay Architecture

1. write path appends to `world_events` and inserts `event_outbox` in one transaction
2. projection workers consume from outbox and update read models
3. replay workers rebuild projections from `world_events.global_position`
4. checkpoint table records last applied position per projection

Replay modes:

- stream replay: rebuild one aggregate timeline
- global replay: rebuild full read model state
- bounded replay: from known checkpoint to head

Post-alpha replay note:

- player-to-player diplomacy, espionage, prestige contests, and PvP-flavored conflict must replay with the same guarantees as current sect-evolution and story-chain events
- culture-pack differences must never alter replay semantics because localization is presentation-only

## FastAPI Integration Approach

- `EventSourcingEngine` wraps store + publisher
- command handlers call append with `expected_version`
- API returns `409` on optimistic concurrency mismatch
- replay/admin endpoints are protected and asynchronous

Suggested endpoints:

- `POST /api/v1/simulation/daily/enqueue`
- `POST /api/v1/simulation/daily/completions/process`
- `POST /api/v1/admin/events/replay?after_global_position=N`
- `GET /api/v1/admin/events/outbox/health`
- `POST /api/v1/admin/events/outbox/dead-letter/{outbox_id}/requeue`
- `GET /api/v1/admin/events/metrics/daily?metric_date=YYYY-MM-DD`

## Failure Recovery

- optimistic conflict: caller reloads aggregate and retries command
- outbox publish failure: exponential backoff until `max_retries`
- dead-letter rows retained for operator replay
- idempotent keys ensure retries do not duplicate side effects

Retry scheduling note:

- rows are scanned by status plus `next_retry_at` to avoid hot-loop retries

## Domain Impact

- Agents: deterministic actions persisted as immutable facts
- Relationships: social transitions become replay-safe timeline events
- Memories: source-event links remain stable across rebuilds
- Events: stories generated from committed facts, never speculative writes

## Shared-World Event Direction

After alpha, the event store must support interactions between player-owned sects as explicitly as it already supports NPC pressure.

Planned event families remain canonical:

- `diplomacy`
- `trade`
- `espionage`
- `competition`
- `conflict`
- `discovery`

Planned event-context additions for inter-player use:

- `counterparty_kind`: `npc` or `player`
- `source_sect_id`
- `target_sect_id`
- `interaction_type`
- `stakes`
- `supporting_masteries`

Cultivation level naming rule:

- canonical event payloads use stable culture-neutral progression ids
- culture packs render localized aliases later
