# Event Engine

## Purpose

This document defines the event-sourcing model and the event hierarchy that turns simulation activity into durable world history.

## Assumptions

- Events are the source of truth for what happened.
- Game state changes should be explainable through Events.
- Story generation consumes Events but never authoritatively creates them.
- Event infrastructure must support replay, projection, and auditability.

## Why Event Sourcing

Event sourcing is used because Wuxia is a history-sensitive simulation.

Benefits:

- replayability
- debuggability
- chronological storytelling
- projection flexibility
- analytics friendliness

## Core Event Hierarchy

Base event categories:

- training
- exploration
- breakthrough
- conflict
- promotion
- investigation
- alliance
- betrayal
- discovery
- diplomacy
- trade
- espionage
- competition

Discovery events are especially important to long-term retention because they expose changes in people, schools, traditions, and sect identity that the player will later read through chronicles and gossip.

## Event Model

Each event contains:

- event id
- stream id
- actor id
- sect id
- occurred timestamp
- kind
- payload
- correlation id
- causation id
- version

## Event Flow

```mermaid
flowchart LR
    Action[Agent or System Action] --> DomainEvent[World Event]
    DomainEvent --> EventStore[Append-Only Event Store]
    EventStore --> Outbox[Outbox Queue]
    EventStore --> Projections[Read Models and Domain Projections]
    Projections --> Reports[Daily Reports and Dashboards]
    Projections --> Story[Chronicles and Journals]
```

## Write Path

1. agent or system decides on an action
2. application layer converts action to one or more world events
3. world events are appended durably
4. same transaction emits outbox records
5. projections update read models
6. storytelling consumes already-persisted facts later

Outbox lifecycle notes:

- statuses move across `pending`, `processing`, `published`, and `dead_letter`
- retries use `retry_count`, `max_retries`, and `next_retry_at`
- dead-letter rows are operator-requeueable via admin endpoints

## Replay Path

1. choose stream or global position window
2. read events in order
3. reapply handlers deterministically
4. rebuild projections or validate invariants

## Example Event Types

### Training Event

Payload example:

```json
{
  "skill_id": "uuid",
  "xp": 25,
  "location": "training_hall"
}
```

### Exploration Event

Payload example:

```json
{
  "zone": "jade-forest",
  "findings": ["herbs", "ruins"]
}
```

### Breakthrough Event

Payload example:

```json
{
  "agent_id": "uuid",
  "from_stage": "qi_condensation",
  "to_stage": "foundation"
}
```

### Conflict Event

Payload example:

```json
{
  "initiator_id": "uuid",
  "target_id": "uuid",
  "reason": "rivalry"
}
```

### Promotion Event

Payload example:

```json
{
  "agent_id": "uuid",
  "new_role": "elder",
  "reason": "merit"
}
```

## Event Flow Diagram

```mermaid
sequenceDiagram
    autonumber
    participant Simulator
    participant AppService
    participant EventStore
    participant Outbox
    participant Projector
    participant StoryService

    Simulator->>AppService: action result
    AppService->>EventStore: append event(s)
    AppService->>Outbox: enqueue publish record(s)
    EventStore-->>Projector: durable history available
    Projector->>Projector: update read models
    StoryService->>EventStore: fetch event slice
    StoryService->>StoryService: generate chronicle from facts
```

## Event Design Principles

- store facts, not interpretation
- keep payloads small and structured
- use correlation and causation ids for chain tracing
- prefer additive evolution over in-place mutation
- ensure long-term knowledge propagation can be reconstructed from event history rather than hidden flags alone

## Relationship To Core Systems

### Agents

- every autonomous action should produce or contribute to Events

### Relationships

- relationship transitions should be evented when materially visible

### Memories

- memories should reference source events where possible

## Operational Guidance

- append-only storage for canonical history
- projections for query efficiency
- schema versioning for payload evolution
- outbox for reliable downstream side effects