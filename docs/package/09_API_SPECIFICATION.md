# API Specification

## Purpose

This document provides OpenAPI-style documentation for the initial Wuxia backend surface.

## Assumptions

- endpoints are async FastAPI handlers
- JWT auth and refresh token flows are implemented
- all IDs are UUIDs
- write endpoints should validate sect ownership against the authenticated player

## Base URL

Two route surfaces currently exist:

- `/`
- `/api/v1`

Canonical client target:

- `/api/v1`

## Data Contracts

### PlayerRead

```json
{
  "id": "uuid",
  "username": "wei_xiu",
  "email": "player@example.com",
  "created_at": "2026-09-01T12:00:00Z",
  "last_active_at": "2026-09-02T06:00:00Z",
  "sects": []
}
```

### StepSubmissionRequest

```json
{
  "sect_id": "uuid",
  "steps": 8500,
  "recorded_at": "2026-09-02T08:00:00Z"
}
```

### AuthTokenResponse

```json
{
  "access_token": "jwt",
  "refresh_token": "opaque_refresh_token",
  "token_type": "bearer"
}
```

### DailyMetricsResponse

```json
{
  "metric_date": "2026-09-02",
  "daily_active_sects": 42,
  "chronicle_success_rate": 0.97,
  "qi_generated": 5123.5,
  "qi_spent": 4010.0,
  "events_generated": 1290,
  "agent_actions": 2871,
  "simulation_failures": 3,
  "ai_cost_per_chronicle_usd": 0.0042
}
```

## Endpoints

### GET /player

Returns the authenticated player's profile.

Query parameters:

- `player_id: uuid | optional`
- `username: string | optional`

Validation:

- endpoint is always scoped to the authenticated principal
- foreign `player_id` or `username` selectors are ignored

Response `200`:

```json
{
  "id": "uuid",
  "username": "wei_xiu",
  "email": "player@example.com",
  "created_at": "2026-09-01T12:00:00Z",
  "last_active_at": "2026-09-02T06:00:00Z",
  "sects": [
    {
      "id": "uuid",
      "name": "Iron Fist Sect",
      "tier": "mortal",
      "qi_current": 420.0,
      "qi_lifetime_total": 900.0
    }
  ]
}
```

Errors:

- `401` unauthenticated
- `404` player not found

### GET /agents

Purpose:

- list agents, optionally filtered by `sect_id`

Query parameters:

- `sect_id: uuid | optional`
- `limit: int | 1..200`
- `offset: int | >=0`

Response `200`:

```json
[
  {
    "id": "uuid",
    "sect_id": "uuid",
    "name": "Lin Mei",
    "cultivation_stage": "foundation",
    "qi_affinity": 1.1,
    "loyalty": 0.8,
    "traits": [],
    "goals": [],
    "created_at": "2026-09-01T12:00:00Z"
  }
]
```

### GET /events

Purpose:

- list visible sect events in reverse chronological order

Query parameters:

- `sect_id: uuid | optional`
- `limit: int | 1..200`
- `offset: int | >=0`

Response `200`:

```json
[
  {
    "id": "uuid",
    "sect_id": "uuid",
    "event_type": "training",
    "severity": 0.45,
    "context": {"skill": "Iron Palm"},
    "occurred_at": "2026-09-02T08:00:00Z",
    "story_id": null,
    "participants": []
  }
]
```

### GET /chronicle

Purpose:

- list generated story entries for one sect or the current player scope

Query parameters:

- `sect_id: uuid | optional`
- `limit: int | 1..200`
- `offset: int | >=0`

Response `200`:

```json
[
  {
    "id": "uuid",
    "event_id": "uuid",
    "sect_id": "uuid",
    "narrative": "At dawn, the training yard rang with palm strikes...",
    "prompt_tokens": 120,
    "completion_tokens": 160,
    "model_deployment": "gpt-storyteller",
    "generated_at": "2026-09-02T08:10:00Z",
    "event": null
  }
]
```

### POST /steps

Purpose:

- ingest walking progress and convert it to raw Qi

Request body:

```json
{
  "sect_id": "uuid",
  "steps": 8500,
  "recorded_at": "2026-09-02T08:00:00Z"
}
```

Validation:

- `steps > 0`
- player identity comes from access token principal
- sect must exist
- sect must belong to player

Response `201`:

```json
{
  "activity_id": "uuid",
  "player_id": "uuid",
  "sect_id": "uuid",
  "steps": 8500,
  "raw_qi": 85.0,
  "sect_qi_current": 505.0,
  "recorded_at": "2026-09-02T08:00:00Z"
}
```

Errors:

- `400` invalid payload
- `401` unauthenticated
- `403` sect ownership violation
- `404` sect not found

### POST /allocate-qi

Purpose:

- persist sect Qi budget allocation

Request body:

```json
{
  "sect_id": "uuid",
  "reserve_qi": 50.0,
  "operations_qi": 20.0,
  "development_qi": 100.0,
  "agent_pool_qi": 40.0,
  "emergency_qi": 10.0,
  "note": "Prepare for rival envoy season"
}
```

### POST /relationships/interactions

Purpose:

- apply one authenticated gameplay social interaction between two player-owned agents
- mutate directional relationship scores/types
- emit one relationship event and outbox story opportunity payload
- emit memory hooks that materialize defeat/friendship/promotion/betrayal memories during outbox consumption

Request body:

```json
{
  "sect_id": "uuid",
  "source_agent_id": "uuid",
  "target_agent_id": "uuid",
  "interaction_kind": "shared_training",
  "occurred_at": "2026-09-02T09:00:00Z"
}
```

Valid `interaction_kind` values:

- `shared_training`
- `sparring_duel`
- `shared_victory`
- `public_praise`
- `resource_dispute`
- `broken_promise`
- `humiliation`
- `life_debt`
- `secret_betrayal`

Response `201`:

```json
{
  "event_id": "uuid",
  "opportunities": [
    {
      "source_agent_id": "uuid",
      "target_agent_id": "uuid",
      "old_type": "neutral",
      "new_type": "friend",
      "score_before": 18,
      "score_after": 26,
      "delta": 8,
      "hook": "bond shifted from neutral to friend"
    }
  ]
}
```

Validation:

- all bucket values must be non-negative
- total allocated Qi must be greater than zero
- sect must have sufficient Qi

Response `201`:

```json
{
  "id": "uuid",
  "sect_id": "uuid",
  "qi_before": 505.0,
  "qi_after": 285.0,
  "reserve_qi": 50.0,
  "operations_qi": 20.0,
  "development_qi": 100.0,
  "agent_pool_qi": 40.0,
  "emergency_qi": 10.0,
  "note": "Prepare for rival envoy season",
  "allocated_at": "2026-09-02T08:15:00Z"
}
```

### POST /auth/register

Purpose:

- create user-to-player auth identity and issue first token pair

Request body:

```json
{
  "username": "wei_xiu",
  "email": "player@example.com",
  "password": "long-secret-password"
}
```

Validation:

- `username` must be unique
- `email` must be unique
- player linkage is created server-side (client does not provide `player_id`)

Response `201`:

```json
{
  "access_token": "jwt",
  "refresh_token": "opaque_refresh_token",
  "token_type": "bearer"
}
```

### POST /auth/login

Response `200`: `AuthTokenResponse`

### POST /auth/refresh

Purpose:

- rotate refresh token and return a new access/refresh pair

Response `200`: `AuthTokenResponse`

### POST /auth/logout

Purpose:

- revoke current refresh token family/session

Response `204`

### POST /simulation/daily/enqueue

Purpose:

- idempotently enqueue one sect/day deterministic simulation run

Response `202`:

```json
{
  "run_id": "uuid",
  "sect_id": "uuid",
  "simulation_date": "2026-09-02",
  "status": "queued"
}
```

### POST /simulation/daily/runs/{run_id}/finalize

Purpose:

- post-commit finalize chronicle and journals for a run

Response `200`:

```json
{
  "run_id": "uuid",
  "status": "completed",
  "chronicle_id": "uuid",
  "journal_count": 5,
  "used_fallback": false
}
```

### POST /simulation/daily/completions/process

Purpose:

- process pending chronicle completion jobs and relationship story-opportunity jobs from outbox

Auth:

- requires authenticated principal and admin header key

Response `200`:

```json
{
  "processed": 8
}
```

### POST /admin/events/replay

Purpose:

- replay projections from global event position

Response `202`:

```json
{
  "replayed_events": 1220
}
```

### GET /admin/events/outbox/health

Response `200`:

```json
{
  "pending": 4,
  "processing": 0,
  "failed": 1,
  "dead_letter": 0,
  "published": 920
}
```

### POST /admin/events/outbox/dead-letter/{outbox_id}/requeue

Purpose:

- requeue one dead-letter outbox item

### GET /admin/events/metrics/daily

Query:

- `metric_date: yyyy-mm-dd`

Response `200`: `DailyMetricsResponse`

## Error Model

Current error contract:

```json
{
  "error": {
    "code": "AUTH_OWNERSHIP_VIOLATION",
    "message": "You do not own this sect.",
    "status": 403,
    "request_id": "7fcd1534-2b80-4d95-a968-4af6f5f2ec13",
    "details": {
      "sect_id": "uuid"
    },
    "timestamp": "2026-09-02T10:00:00+00:00"
  }
}
```

Recommended status codes:

- `400` validation and domain rule failures
- `401` unauthenticated
- `403` unauthorized sect access
- `404` entity not found
- `409` conflicting update or duplicate request
- `500` unexpected infrastructure failure
- `503` admin subsystem not configured

## Domain Impact Notes

### Agents

- step ingestion and Qi allocation change downstream agent opportunities

### Relationships

- API surfaces for future interventions may alter agent social structures

### Memories

- write endpoints should produce events that can later generate memories indirectly

### Events

- no state-changing endpoint should bypass event emission in the full architecture