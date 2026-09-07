# Relationship System v1 (Production)

This document defines the first production-ready relationship system for Chronicles of the Unknown.

## 1) Domain Model

- Relationship score range: -100 to 100
- Relationship types:
  - friend
  - rival
  - mentor
  - disciple
  - trusted_companion
  - enemy
- Directionality: relationships are directional (agent A -> agent B and B -> A are independent records).
- Mandatory story opportunity: every relationship mutation emits story opportunity payloads.

```mermaid
classDiagram
  class Agent {
    UUID id
    UUID sect_id
    string name
  }

  class Relationship {
    UUID id
    UUID sect_id
    UUID source_agent_id
    UUID target_agent_id
    relationship_type
    int score
    relationship_type previous_type
    UUID last_event_id
    datetime updated_at
  }

  class RelationshipChange {
    UUID id
    UUID relationship_event_id
    string interaction_kind
    int score_before
    int score_after
    int delta
    string old_type
    string new_type
    string story_hook
    datetime occurred_at
  }

  class Event {
    UUID id
    event_type
    float severity
    json context
    datetime occurred_at
  }

  Agent "1" --> "many" Relationship : source
  Agent "1" --> "many" Relationship : target
  Event "1" --> "many" RelationshipChange : produces
  Event "1" --> "many" Relationship : linked_by_last_event
```

## 2) SQLAlchemy Models

Implemented:
- Relationship model hardening in src/wuxia/infrastructure/database/orm/relationships.py
  - unique(source_agent_id, target_agent_id)
  - check(source_agent_id <> target_agent_id)
  - check(score between -100 and 100)
- New relationship change ledger model in src/wuxia/infrastructure/database/orm/relationship_changes.py

## 3) Database Schema

New table:

```sql
CREATE TABLE relationship_changes (
  id UUID PRIMARY KEY,
  sect_id UUID NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
  source_agent_id UUID NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
  target_agent_id UUID NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
  relationship_event_id UUID NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  interaction_kind VARCHAR(40) NOT NULL,
  score_before INTEGER NOT NULL CHECK (score_before BETWEEN -100 AND 100),
  score_after INTEGER NOT NULL CHECK (score_after BETWEEN -100 AND 100),
  delta INTEGER NOT NULL,
  old_type VARCHAR(40) NOT NULL,
  new_type VARCHAR(40) NOT NULL,
  story_hook VARCHAR(240) NOT NULL,
  occurred_at TIMESTAMPTZ NOT NULL,
  CHECK (source_agent_id <> target_agent_id)
);
```

Migration file:
- alembic/versions/2026_09_02_0004_relationship_story_opportunities.py

## 4) Relationship Update Rules

Interaction-driven score deltas:

| Interaction | Source Delta | Target Delta | Event Type |
|---|---:|---:|---|
| shared_training | +8 | +8 | training |
| sparring_duel | -4 | -4 | competition |
| shared_victory | +12 | +10 | alliance |
| public_praise | +6 | +9 | diplomacy |
| resource_dispute | -9 | -9 | conflict |
| broken_promise | -14 | -18 | betrayal |
| humiliation | -10 | -20 | conflict |
| life_debt | +18 | +22 | discovery |
| secret_betrayal | -12 | -28 | betrayal |

Type transitions are derived from score thresholds in src/wuxia/domain/agents/relationship_rules.py.

## 5) Relationship Event Generation

Each call to RelationshipService.apply_interaction:

1. Validates both agents belong to the sect.
2. Upserts directional relationship rows if missing.
3. Applies score deltas and type transitions for both directions.
4. Creates one event row with structured relationship context.
5. Creates event participants for source/target.
6. Writes two relationship_changes rows (one per direction).
7. Enqueues outbox kind story.opportunity.relationship with both story hooks.

```mermaid
flowchart TD
  A[Interaction request] --> B[Validate agents in sect]
  B --> C[Load or create directional relationships]
  C --> D[Apply score deltas and derive types]
  D --> E[Create Event + EventParticipants]
  E --> F[Write RelationshipChange x2]
  F --> G[Enqueue story.opportunity.relationship outbox]
  G --> H[Chronicle pipeline consumes opportunity context]
```

## 6) Example Daily Interactions

Morning:
- shared_training between two disciples (+8/+8)
- story hook: mutual growth under pressure

Noon:
- resource_dispute over spirit stones (-9/-9)
- story hook: scarcity pressure and competing priorities

Dusk:
- public_praise from elder to junior (+6/+9)
- story hook: status shift through public recognition

Midnight:
- secret_betrayal in a forbidden archive (-12/-28)
- story hook: hidden knife and delayed fallout

Every one of these changes emits a relationship event and an outbox story opportunity payload.

## 7) Authenticated API Surface

Endpoint:
- POST /api/v1/relationships/interactions

Rules:
- caller must own the sect
- caller must own both source and target agents
- service enforces source != target and sect membership

## 8) Chronicle Consumer for Relationship Beats

Consumer source:
- outbox kind: story.opportunity.relationship

Consumer behavior:
1. lock eligible pending/failed outbox rows
2. load referenced relationship event
3. materialize deterministic beat narrative from story hooks
4. persist one story row for the relationship event if absent
5. mark outbox row published, with retry/dead-letter policy on failures

Guarantee:
- relationship hooks are converted into stored narrative beats before daily chronicle finalization for the same sect/day window.

## 9) Memory Engine Hooks

The same relationship opportunity payloads now feed memory capture hooks during consumer processing:

- positive relational outcomes create friendship/promotion memories
- negative relational outcomes create defeat/betrayal memories
- memory rows persist `summary`, `source_event_id`, `importance`, `emotional_weight`, and `timestamp`

Detailed design: `docs/architecture/memory-engine.md`.

## 10) Story Chain Continuations

Relationship outcomes now feed Story Chain scheduling to ensure events influence future events across days.

- negative outcomes can schedule resentment/challenge/sabotage follow-ups
- due steps materialize into canonical `events` rows during daily run finalization

Detailed design: `docs/architecture/story-chain-engine.md`.
