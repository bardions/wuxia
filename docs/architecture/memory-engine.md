# Memory Engine v1 (Production)

This document defines the first production-ready Memory Engine for Chronicles of the Unknown.

## 1) Goals

- Agents keep subjective memory records from gameplay events.
- Core memory fields are explicit and queryable:
  - summary
  - source_event_id
  - importance
  - emotional_weight
  - timestamp
- Agents remember defeats, friendships, promotions, and betrayals.
- Low-importance memories are forgotten automatically.
- Memory strength influences future decision scoring.

## 2) Data Model

Canonical table: memories

```sql
CREATE TABLE memories (
  id UUID PRIMARY KEY,
  agent_id UUID NOT NULL,
  source_event_id UUID,
  summary TEXT NOT NULL,
  importance DOUBLE PRECISION NOT NULL,
  emotional_weight DOUBLE PRECISION NOT NULL,
  timestamp TIMESTAMPTZ NOT NULL
);
```

Current implementation keeps backward-compatible columns (`event_id`, `created_at`) while introducing `source_event_id` and `timestamp` as first-class fields.

## 3) Retention Algorithm

The engine uses a forgetting curve with a low-importance fast-drop rule.

- Base strength:

$$
strength(t) = importance \times e^{-t / stability}
$$

- Stability scales with importance and replay count.
- Memories with `importance < 0.20` and no replay are dropped after 2 days.
- Otherwise memory is forgotten when `strength < 0.05`.

## 4) Event Hooks

Relationship opportunity outbox rows are consumed to materialize memories.

```mermaid
flowchart TD
  A[story.opportunity.relationship outbox] --> B[Load event and hooks]
  B --> C[Classify memory category]
  C --> D[Build MemoryHook]
  D --> E[Upsert Memory rows]
  E --> F[Mark outbox row published]
```

Category mapping rules:

- betrayal interactions (`broken_promise`, `secret_betrayal`) -> betrayal memory
- `public_praise` -> promotion memory
- positive deltas (>= 8) -> friendship memory
- negative deltas (<= -8) -> defeat memory

Each captured hook is converted into one memory record per source agent.

## 5) Decision Influence

Decision scoring now uses active, decay-weighted memories instead of static top-importance memories.

- only non-forgotten memories are considered
- each memory contributes by
  - action affinity
  - emotional weight
  - live strength (importance + decay + replay effects)

This ensures old or weak memories naturally stop affecting behavior.

## 6) Examples

Example relationship interactions and resulting memories:

- public_praise (+9)
  - category: promotion
  - summary: Promotion memory from public praise: status shift through public recognition
  - emotional_weight: positive
- shared_training (+8)
  - category: friendship
  - summary: Friendship memory from shared training: mutual growth under pressure
- humiliation (-10)
  - category: defeat
  - summary: Defeat memory from humiliation: face lost before peers
- secret_betrayal (-28)
  - category: betrayal
  - summary: Betrayal memory from secret betrayal: hidden knife and delayed fallout

## 7) Verification

Coverage includes:

- unit tests for memory hook classification
- unit tests for low-importance forgetting behavior
- unit tests for consumer memory materialization
- Postgres integration checks for memory fields and real writes/reads
