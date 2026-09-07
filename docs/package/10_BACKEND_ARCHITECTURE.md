# Backend Architecture

## Purpose

This document describes how the Wuxia backend is structured and how engineers should extend it without breaking core architectural rules.

## Architectural Principles

- Domain Driven Design
- Clean Architecture
- Event Sourcing
- Testable Services
- Separation of Concerns

## Layer Model

```mermaid
flowchart TD
    API[API Layer] --> APP[Application Layer]
    APP --> DOMAIN[Domain Layer]
    APP --> INFRA[Infrastructure Layer]
    INFRA --> DB[(PostgreSQL)]
    INFRA --> AOAI[Azure OpenAI]
```

## Layers

### API Layer

Responsibilities:

- request validation
- response shaping
- dependency injection wiring
- auth and authorization boundary
- request_id propagation and uniform API error envelopes
- tenant-safe read scoping to authenticated principal ownership

Current examples:

- public endpoint handlers
- auth endpoints and principal extraction
- admin event operations endpoints
- API schemas
- shared dependency providers

### Application Layer

Responsibilities:

- use-case orchestration
- transaction flow
- batching
- scheduler and background job coordination
- conversion between domain outputs and persisted resources

Current modules:

- backend query services
- chronicle pipeline and service
- simulation service
- auth service
- metrics service
- relationship service

### Domain Layer

Responsibilities:

- pure game rules
- aggregates and value objects
- deterministic decision-making
- relationship, memory, skill, and sect logic

No I/O should live here.

### Infrastructure Layer

Responsibilities:

- ORM models
- repository implementations
- DB sessions
- Azure OpenAI client
- event-store persistence
- outbox retry and dead-letter processing

## Repository Pattern

Repositories isolate persistence from use-case logic.

Examples:

- `PlayerRepository`
- `AgentRepository`
- `EventRepository`
- `SectRepository`
- `QiAllocationRepository`

Guidelines:

- repository interfaces belong near application boundaries
- SQLAlchemy implementations belong in infrastructure
- repositories return stable shapes appropriate to the use case

## Dependency Injection

FastAPI dependencies should construct request-scoped services.

Recommended pattern:

1. yield `AsyncSession`
2. build repository implementations
3. build application service from repositories
4. inject service into endpoint handler

## Background Jobs

Background jobs own:

- daily simulation kickoff
- chronicle completion retries
- outbox dispatch
- cleanup and archival

The recommended design keeps them outside the request-serving FastAPI process.

Closed-alpha execution reference:

- `docs/architecture/worker-execution-plane-closed-alpha.md`

For closed alpha, use one dedicated worker process (separate Container App) that reuses existing services for:
- simulation run claim and finalization
- outbox processing
- chronicle completion
- retry/dead-letter and stale lease recovery

Implementation rules:
- row claiming uses `FOR UPDATE SKIP LOCKED`
- PostgreSQL is the only source of truth for work state
- advisory locks are used only for singleton loop guards, not as a queue
- all work paths must remain idempotent under retries and crashes

## Folder Structure

Recommended target structure:

```text
src/wuxia/
  api/
    dependencies.py
    public.py
    schemas.py
    v1/
  application/
    auth_service.py
    backend_services.py
    chronicle_pipeline.py
    metrics_service.py
    simulation_service.py
  domain/
    activity/
    agents/
    event_sourcing/
    events/
    sect/
    stories/
  infrastructure/
    ai/
    database/
    event_sourcing/
```

## Cross-Cutting Rules

### Agents

- new features must define how agents perceive and act

### Relationships

- social state changes should be explicit and testable

### Memories

- historical effects should not be hidden in arbitrary flags

### Events

- event emission should be the canonical explanation path for meaningful change

## Service Examples

### StepsService

- validates player and sect ownership
- converts accepted step input into server-authoritative Momentum using the current compatibility path
- updates sect resource state through the existing backend authority boundary
- records activity row

Future extension:

- Health Connect and HealthKit should not replace `StepsService`; they should feed an additive activity-sync pipeline that imports raw sample windows, normalizes canonical activity server-side, deduplicates overlaps, and then calls the same authoritative Momentum grant path
- reference design: `docs/architecture/mobile-health-platform-integration.md`

### QiAllocationService

- validates allocation buckets
- debits sect Qi
- writes allocation record

### AuthService

- register/login/refresh/logout flow
- refresh token family rotation and reuse detection
- ownership checks for sect and agent mutations
- server-side access-token validation against active user and non-revoked session family
- closed-alpha abuse controls: DB-backed rate limiting, login lockout, and exponential backoff
- audit enrichment for auth events with `request_id`, `ip_hash`, and `user_agent_hash`

Reference:
- `docs/architecture/auth-abuse-protection-closed-alpha.md`

### SimulationService

- commits deterministic results first
- enqueues chronicle completion via outbox
- finalizes run outputs with chronicle and journals
- consumes `story.opportunity.relationship` outbox rows to materialize deterministic relationship beat stories
- materializes event-hooked agent memories for defeats, friendships, promotions, and betrayals
- materializes due story-chain steps into follow-up events, keeping cross-day causality

### RelationshipService

- validates sect and agent ownership boundaries (through API auth checks)
- applies directional relationship deltas with score clamp `[-100, 100]`
- creates canonical relationship event plus participants
- writes immutable `relationship_changes` ledger rows with story hooks
- enqueues `story.opportunity.relationship` for chronicle beat materialization

### Memory Engine

- memory records carry `summary`, `source_event_id`, `importance`, `emotional_weight`, and `timestamp`
- retention applies an Ebbinghaus curve plus low-importance fast-drop rule
- decision scoring uses active decayed memories rather than static top importance only
- relationship opportunity hooks generate memory records during outbox consumption

### Story Chain Engine

- converts negative relationship outcomes into scheduled causal beats
- schedules deterministic follow-up steps (resentment day+1, challenge day+5, sabotage day+15)
- persists chain steps in `story_event_chains`
- materializes due steps into canonical `events` rows with participants during run finalization

### MetricsService

- aggregates daily active sects
- computes chronicle success rate
- reports qi generated/spent and event/action counts
- derives AI cost per chronicle from token pricing config

## Testing Strategy

- domain unit tests for deterministic rules
- repository integration tests for SQLAlchemy behavior
- API tests for contracts and error handling
- smoke tests for startup, migrations, and config wiring

## Maintainability Guidance

- keep domain pure
- keep application services thin but decisive
- treat infrastructure failures as recoverable boundaries
- avoid leaking ORM objects into pure domain logic long term
