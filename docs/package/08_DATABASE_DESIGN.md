# Database Design

## Purpose

This document describes the canonical data model for Wuxia, using PostgreSQL and UUID-based identities.

## Assumptions

- PostgreSQL is the source of truth.
- UUIDs are used for all business entities.
- Event sourcing coexists with relational read models.
- JSONB is allowed for controlled flexible payloads and evolving sub-documents.

## Core Entities

- Player
- Sect
- Agent
- Skill
- AgentSkill
- Relationship
- Memory
- Building
- Territory
- Event

Additional supporting entities:

- Story
- Activity
- User
- PlayerAccount
- RefreshTokenFamily
- RefreshToken
- AuthAuditEvent
- PlayerNotification
- DailySimulationRun
- DailyChronicle
- AgentJournal
- WorldEvent
- EventOutbox
- RivalSect
- InterSectRelation
- RivalSectDailyEvent

## ER Diagram

```mermaid
erDiagram
    PLAYER ||--o{ SECT : owns
    SECT ||--o{ AGENT : contains
    SECT ||--o{ BUILDING : contains
    SECT ||--o{ EVENT : records
    SECT ||--o{ ACTIVITY : receives
    AGENT ||--o{ AGENT_SKILL : learns
    SKILL ||--o{ AGENT_SKILL : referenced_by
    AGENT ||--o{ RELATIONSHIP : source
    AGENT ||--o{ MEMORY : owns
    EVENT ||--o{ MEMORY : source_for
    EVENT ||--o{ STORY : narrated_as
    SECT ||--o{ TERRITORY : controls
```

## Complete Schema Overview

### Player

- identity
- account metadata
- ownership of one or more sects

### Sect

- current Qi
- total Qi lifetime
- tier
- creation and update timestamps
- evolution mastery scores
- evolution identity summary

### Agent

- sect membership
- cultivation stage
- traits
- goals

### Skill and AgentSkill

- static catalog
- learned progression rows
- XP and level
- modifier and mutation support

### Relationship

- source agent
- target agent
- type
- score
- previous type
- last event that changed it

### Memory

- type
- summary
- importance
- emotional weight
- source event
- replay metadata

### Building

- building type
- level
- upgrade cost
- active state

### Territory

Assumption for this package:

- territory exists as a future-ready entity even if not yet fully implemented in the current repo

Suggested columns:

- id
- sect_id
- name
- territory_type
- danger_rating
- resource_profile JSONB
- discovered_at

### Event

- sect-local visible event
- event type
- severity
- context payload
- optional story link

### Auth and Session Tables

- `users`: login credentials and account lifecycle fields
- `player_accounts`: one-to-one mapping of user identity to gameplay player
- `refresh_token_families`: session family and revocation scope
- `refresh_tokens`: rotating refresh token records with reuse detection state
- `auth_audit_events`: immutable security and auth operation trail
- `player_notifications`: per-player read-state for canonical sect evolution notifications

### Simulation and Narrative Ops Tables

- `daily_simulation_runs`: idempotent run ledger per `(sect_id, simulation_date)`
- `daily_chronicles`: one chronicle artifact per completed run
- `agent_journals`: per-agent narrative entries linked to run and optional event

## SQL DDL Examples

```sql
CREATE TABLE players (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username VARCHAR(80) NOT NULL UNIQUE,
    email VARCHAR(255) NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_active_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE sects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    player_id UUID NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    name VARCHAR(120) NOT NULL UNIQUE,
    tier sect_tier NOT NULL DEFAULT 'mortal',
    qi_current DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    qi_lifetime_total DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    qi_last_updated TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    evolution_mastery_states JSONB NOT NULL DEFAULT '{}',
    evolution_identity_summary JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    sect_id UUID NOT NULL REFERENCES sects(id) ON DELETE CASCADE,
    event_type event_type NOT NULL,
    severity DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    context JSONB NOT NULL DEFAULT '{}',
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    story_id UUID
);
```

## Index Strategy

### High-Value Indexes

- `sects(player_id)`
- `agents(sect_id)`
- `events(sect_id, occurred_at DESC)`
- `relationships(source_agent_id, target_agent_id)`
- `memories(agent_id, importance DESC)`
- `agent_skills(agent_id, level DESC, xp DESC)`
- `stories(sect_id, generated_at DESC)`
- `daily_simulation_runs(status, next_retry_at)`
- `daily_chronicles(simulation_date)`
- `agent_journals(run_id, agent_id)`
- `world_events(stream_id, stream_version ASC)`
- `event_outbox(status, next_retry_at)`
- `refresh_tokens(token_hash)`

### JSONB Usage Guidance

Use JSONB only when:

- fields evolve frequently
- query patterns are limited
- the structured alternative would cause excessive migration churn

Avoid JSONB for:

- primary join surfaces
- frequently filtered numeric hot paths

## Migration Strategy

### Principles

- all schema changes require Alembic revisions
- every migration must be forward safe
- rollback should be documented even if operationally avoided in production
- canonical SQL schema should mirror applied migrations, not replace them

### Recommended Flow

1. update ORM models
2. generate Alembic revision
3. review SQL manually
4. apply to local database
5. run tests and smoke checks
6. deploy migration before traffic cutover

Current forward-only revision chain includes:

- `2026_09_02_0001_auth_and_simulation_pipeline.py`
- `2026_09_02_0002_event_store_hardening.py`
- `2026_09_02_0003_daily_chronicles_and_journals.py`

## Relationship To Core Domains

### Agents

- agents own memory and relationship child rows

### Relationships

- directional rows enable asymmetric sentiment and role structures

### Memories

- memory rows preserve historical context tied to Events

### Events

- visible `events` support game-facing reporting
- `world_events` support append-only canonical history
- `event_outbox` supports replay-safe retry and dead-letter handling

## ORM Relationship Hygiene

- define bidirectional relationships with explicit `back_populates` when two ORM models share a direct foreign key relationship
- avoid leaving one side implicit when both sides are mapped, because mapper overlap warnings can mask real relationship bugs
- the sect and qi allocation mapping now uses explicit bidirectional links (`SectORM.qi_allocations <-> QiAllocationORM.sect`) to prevent relationship-overlap warnings and keep mapper intent unambiguous

## Scalability Notes

- shard operational work by sect_id when needed
- use projections to avoid expensive multi-join report queries
- treat `world_events` as append-heavy and plan archival by time window