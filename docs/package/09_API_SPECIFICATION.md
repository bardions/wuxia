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
  "sects": [
    {
      "id": "uuid",
      "name": "Iron Fist Sect",
      "tier": "mortal",
      "qi_current": 420.0,
      "qi_lifetime_total": 900.0,
      "momentum_current": 55.0,
      "momentum_cap": 100.0,
      "identity_summary": {
        "dominant_masteries": ["scholar", "diplomacy"],
        "composite_identity": "Imperial Advisors",
        "stage": "strong"
      },
      "identity_trend": {
        "direction": "emerging",
        "headline": "Composite identity forming around scholarly and diplomatic traditions.",
        "source": "summary",
        "stage": "strong",
        "latest_event_at": null
      }
    }
  ]
}
```

### PlayerNotificationRead

```json
{
  "notification_id": "uuid",
  "event_id": "uuid",
  "sect_id": "uuid",
  "sect_name": "Iron Fist Sect",
  "occurred_at": "2026-09-04T12:00:00Z",
  "stage": "discovered",
  "prior_stage": null,
  "notification_kind": "composite",
  "is_drift": false,
  "path_label": "Imperial Advisors",
  "headline": "Iron Fist Sect has evolved into the Imperial Advisors path.",
  "summary": "Sect identity recognized as Imperial Advisors.",
  "acknowledged_at": null,
  "dismissed_at": null,
  "unread": true
}
```

### SectEvolutionRead

```json
{
  "sect_id": "uuid",
  "mastery_states": [
    {
      "kind": "scholar",
      "score": 48.5,
      "stage": "strong",
      "evolution_tier": "school",
      "last_reinforced_at": "2026-09-04T12:00:00Z"
    },
    {
      "kind": "diplomacy",
      "score": 44.0,
      "stage": "strong",
      "evolution_tier": "lineage",
      "last_reinforced_at": "2026-09-04T12:00:00Z"
    }
  ],
  "identity_summary": {
    "dominant_masteries": ["scholar", "diplomacy"],
    "composite_identity": "Imperial Advisors",
    "stage": "strong",
    "identity_key": "composite:scholar:diplomacy",
    "identity_kind": "composite",
    "identity_name": null,
    "tradition_score": 58.0,
    "support_masteries": ["scholar", "diplomacy"],
    "tradition_scores": {"scholar": 49.5, "diplomacy": 45.0},
    "mastery_focus_tier": "school",
    "memory_interpretation": {
      "concept_key": "memory",
      "status": "contested",
      "selected_key": null,
      "candidates": [
        {
          "key": "living_legacy",
          "score": 7,
          "supporting_event_ids": ["uuid"],
          "contradicting_event_ids": [],
          "supporting_character_ids": ["uuid"],
          "evidence_kinds": ["loss", "memory"]
        },
        {
          "key": "open_knowledge",
          "score": 8,
          "supporting_event_ids": ["uuid"],
          "contradicting_event_ids": ["uuid"],
          "supporting_character_ids": ["uuid"],
          "evidence_kinds": ["knowledge", "memory"]
        }
      ],
      "evaluated_at": "2026-10-12T12:00:00Z",
      "schema_version": 1
    }
  },
  "identity_trend": {
    "direction": "revealed",
    "headline": "Sect identity recognized as Imperial Advisors.",
    "source": "event",
    "stage": "discovered",
    "latest_event_at": "2026-09-04T12:00:00Z"
  },
  "recent_discoveries": [
    {
      "event_id": "uuid",
      "occurred_at": "2026-09-04T12:00:00Z",
      "stage": "discovered",
      "prior_stage": null,
      "discovery_type": "composite",
      "is_drift": false,
      "mastery": null,
      "mastery_tier": "tradition",
      "prior_mastery_tier": null,
      "composite_identity": "Imperial Advisors",
      "identity_key": null,
      "identity_kind": null,
      "identity_name": null,
      "tradition_score": 0.0,
      "summary": "Sect identity recognized as Imperial Advisors."
    },
    {
      "event_id": "uuid",
      "occurred_at": "2026-09-05T12:00:00Z",
      "stage": "strong",
      "prior_stage": "discovered",
      "discovery_type": "mastery_drift",
      "is_drift": true,
      "mastery": "sword",
      "mastery_tier": "school",
      "prior_mastery_tier": "tradition",
      "composite_identity": null,
      "identity_key": null,
      "identity_kind": null,
      "identity_name": null,
      "tradition_score": 0.0,
      "summary": "Sect mastery in sword recedes from public recognition."
    }
  ],
  "recent_identity_events": [
    {
      "event_id": "uuid",
      "occurred_at": "2026-09-04T12:00:00Z",
      "stage": "discovered",
      "prior_stage": null,
      "discovery_type": "composite",
      "is_drift": false,
      "mastery": null,
      "composite_identity": "Imperial Advisors",
      "summary": "Sect identity recognized as Imperial Advisors."
    }
  ]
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

### RegisterRequest

```json
{
  "email": "player@example.com",
  "username": "wei_xiu",
  "password": "StrongPassword!123",
  "sect_name": "Azure Cloud Mist Sect"
}
```

### SectNameUpdateRequest

```json
{
  "name": "Celestial Phoenix Sect"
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
  "story_chain_throughput": 12,
  "story_chain_retries": 9,
  "story_chain_dead_letters": 2,
  "chronicle_open_rate": 0.38,
  "notification_interaction_rate": 0.32,
  "daily_return_rate": 0.67,
  "sect_evolution_discoveries": 5,
  "sect_evolution_drifts": 2,
  "sect_evolution_composite_reveals": 3,
  "ai_cost_per_chronicle_usd": 0.0042
}
```

### AuthAbuseCountersResponse

```json
{
  "metric_date": "2026-09-04",
  "login_failed": 7,
  "login_locked": 2,
  "refresh_reuse_detected": 1,
  "register_rate_limited": 3,
  "login_rate_limited": 5,
  "refresh_rate_limited": 4,
  "logout_rate_limited": 1,
  "total_rate_limited": 13,
  "total_abuse_events": 23,
  "unique_ip_hashes": 6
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
      "qi_lifetime_total": 900.0,
      "momentum_current": 55.0,
      "momentum_cap": 100.0,
      "identity_summary": {
        "dominant_masteries": ["scholar", "diplomacy"],
        "composite_identity": "Imperial Advisors",
        "stage": "strong"
      },
      "identity_trend": {
        "direction": "emerging",
        "headline": "Composite identity forming around scholarly and diplomatic traditions.",
        "source": "summary",
        "stage": "strong",
        "latest_event_at": null
      }
    }
  ]
}
```

`identity_summary.memory_interpretation` is optional for legacy or insufficient summaries. Candidate source references are bounded UUID lists inside the owner's authorized sect response. `selected_key` is set only for a single supported candidate and is always `null` when status is `contested`. The projection reports deterministic interpretation evidence; it does not assert gameplay, schism, or PvP outcomes.

Errors:

- `401` unauthenticated
- `404` player not found

### GET /notifications

Purpose:

- return a player-facing inbox of sect evolution discovery and drift notifications derived from canonical identity events

Query parameters:

- `limit: int | 1..100 | optional (legacy-compatible)`
- `offset: int | >=0 | optional (legacy-compatible)`
- `page: int | >=1 | default=1`
- `page_size: int | 1..100 | default=25`
- `include_dismissed: bool | optional`

Validation:

- endpoint is always scoped to the authenticated principal's owned sects

UI consumption guidance:

- prefer `page` + `page_size` for new clients
- treat `limit` + `offset` as legacy-compatible override inputs
- if both styles are supplied, server behavior follows existing endpoint implementation; clients should avoid mixing styles in one request
- default list excludes dismissed rows unless `include_dismissed=true`

Response `200`:

```json
[
  {
    "notification_id": "uuid",
    "event_id": "uuid",
    "sect_id": "uuid",
    "sect_name": "Iron Fist Sect",
    "occurred_at": "2026-09-04T12:00:00Z",
    "stage": "discovered",
    "prior_stage": null,
    "notification_kind": "composite",
    "is_drift": false,
    "path_label": "Imperial Advisors",
    "headline": "Iron Fist Sect has evolved into the Imperial Advisors path.",
    "summary": "Sect identity recognized as Imperial Advisors.",
    "acknowledged_at": null,
    "dismissed_at": null,
    "unread": true
  },
  {
    "notification_id": "uuid",
    "event_id": "uuid",
    "sect_id": "uuid",
    "sect_name": "Iron Fist Sect",
    "occurred_at": "2026-09-05T12:00:00Z",
    "stage": "strong",
    "prior_stage": "discovered",
    "notification_kind": "mastery_drift",
    "is_drift": true,
    "path_label": "sword",
    "headline": "Iron Fist Sect is drifting from sword.",
    "summary": "Sect mastery in sword recedes from public recognition.",
    "acknowledged_at": "2026-09-05T12:05:00Z",
    "dismissed_at": "2026-09-05T12:05:00Z",
    "unread": false
  }
]
```

Errors:

- `401` unauthenticated

### GET /notifications/summary

Purpose:

- return unread notification counts for the authenticated player's sect evolution inbox

Response `200`:

```json
{
  "unread_count": 3
}
```

### POST /notifications/{event_id}/acknowledge

Purpose:

- persist acknowledgement state for one player-owned sect evolution notification

Response `200`:

```json
{
  "event_id": "uuid",
  "acknowledged_at": "2026-09-05T12:05:00Z",
  "dismissed_at": null
}
```

### POST /notifications/{event_id}/dismiss

Purpose:

- dismiss one player-owned sect evolution notification and remove it from the default inbox listing

Response `200`:

```json
{
  "event_id": "uuid",
  "acknowledged_at": "2026-09-05T12:05:00Z",
  "dismissed_at": "2026-09-05T12:05:00Z"
}
```

### POST /notifications/acknowledge/batch

Purpose:

- acknowledge multiple player-owned sect evolution notifications in one request

Request `application/json`:

```json
{
  "event_ids": ["uuid", "uuid", "uuid"]
}
```

Response `200`:

```json
{
  "requested_count": 3,
  "updated_count": 2,
  "missing_count": 1,
  "updated": [
    {
      "event_id": "uuid",
      "acknowledged_at": "2026-09-05T12:05:00Z",
      "dismissed_at": null
    }
  ],
  "missing_event_ids": ["uuid"]
}
```

UI consumption guidance:

- use this endpoint for bulk read-state updates after inbox list actions (select all, mark visible, clear page)
- treat the request as idempotent from client perspective; already-acknowledged rows may be returned unchanged
- reconcile local cache from `updated` and `missing_event_ids` instead of assuming every requested id exists

### POST /notifications/dismiss/batch

Purpose:

- dismiss multiple player-owned sect evolution notifications in one request

Request `application/json`:

```json
{
  "event_ids": ["uuid", "uuid"]
}
```

Response `200`:

```json
{
  "requested_count": 2,
  "updated_count": 2,
  "missing_count": 0,
  "updated": [
    {
      "event_id": "uuid",
      "acknowledged_at": "2026-09-05T12:05:00Z",
      "dismissed_at": "2026-09-05T12:05:00Z"
    }
  ],
  "missing_event_ids": []
}
```

UI consumption guidance:

- use this endpoint for bulk hide/archive behavior in inbox surfaces
- default notification list omits dismissed rows, so UI should remove dismissed entries immediately on success
- keep `include_dismissed=true` views explicitly separate from the default inbox to avoid accidental resurfacing

### GET /sects/{sect_id}/historical-sites

Purpose:

- return the authenticated sect's private historical sites plus sites with regional/world visibility
- expose source event, source subject, location, lifecycle state, and visibility metadata for read-only presentation

Validation:

- enforce sect ownership before querying the site repository
- private sites are visible only to their `origin_sect_id`; regional/world site existence may be returned to any authenticated sect
- this endpoint is online-only and is not added to the service-worker cache allowlist
- this endpoint does not establish expedition eligibility and does not accept expedition mutations

Response `200`: array of site records with `id`, `source_event_id`, `site_kind`, `source_subject_id`, `region_id`, `origin_sect_id`, `visibility_scope`, `lifecycle_state`, `version`, `has_resolution_profile`, and `created_at`. `has_resolution_profile` only means the explicit site facts are present; it does not mean current agent/resolver inputs are complete or resolution can proceed.

Errors:

- `401` unauthenticated
- `403` authenticated player does not own the requested sect

### POST /sects/{sect_id}/historical-sites/{site_id}/expeditions

Purpose:

- persist the owner's explicit leader, roster, and strategy selection for a visible ruin site
- return a submission receipt only; deterministic outcome resolution is not currently invoked

Headers:

- `Idempotency-Key: string` (1-160 non-blank characters; scoped to authenticated player)

Request:

```json
{
  "leader_agent_id": "uuid",
  "member_agent_ids": ["uuid", "uuid"],
  "strategy": "grouped"
}
```

Validation:

- enforce sect ownership before reading the site
- site must be visible to the sect and have `lifecycle_state=ruin`
- roster must be non-empty, duplicate-free, owned by the sect, and contain its selected leader
- the same player/key and identical inputs replay the original receipt; reusing the key for different inputs returns `409`
- persist the request in `expedition_submissions` (migration `2026_10_13_0033`); this route does not invoke the resolver or apply gameplay effects
- online-only; not added to service-worker caching or an offline mutation queue

Response `202`: submission receipt including `status=submitted` and `resolution_status=pending`. This is not a claim that the expedition has started or completed.

Errors:

- `403` non-owner sect or any roster member outside the sect
- `404` site not found or not visible
- `409` site is not expedition-ready or idempotency key reused for changed inputs
- `422` invalid strategy, duplicate roster member, missing leader from roster, or blank idempotency key

### GET /sects/{sect_id}/evolution

Purpose:

- return the owned sect's current mastery scores and identity summary
- include recent canonical sect evolution discovery events for UI-facing reason trails and reveal timing
- include explicit identity-event history fields so clients can distinguish fresh discoveries from drift or regression
- include a deterministic, provenance-carrying partial sect profile derived from the bounded evidence ledger

Validation:

- endpoint is scoped to the authenticated principal's sect ownership
- profile values use only committed evidence records; unsupported fields are listed as unavailable, not zero
- `as_of`, source digest, and contributions are derived from ledger records; no wall-clock generation or client-side scoring is used
- v1 supports distinct initiated `KNOWLEDGE/research` events, reciprocal same-event sect-owned `MENTOR`/`DISCIPLE` pairs, up to 256 recent allowlisted `system=sect_evolution` transition events at discovered/established stage, and per-sect canonical `treaty_fulfilled` transitions. Discovery counts are transition events, not unique concepts. `diplomacy_profile.treaties_fulfilled` excludes proposals/breaches and includes treaty/event/counterpart provenance plus a treaty-kind breakdown.
- archive usage and rediscovery remain unavailable because no canonical archive-inspection/rediscovery producers currently establish them

Response `200`:

```json
{
  "sect_id": "uuid",
  "mastery_states": [
    {
      "kind": "scholar",
      "score": 48.5,
      "stage": "strong",
      "evolution_tier": "school",
      "last_reinforced_at": "2026-09-04T12:00:00Z"
    },
    {
      "kind": "diplomacy",
      "score": 44.0,
      "stage": "strong",
      "evolution_tier": "lineage",
      "last_reinforced_at": "2026-09-04T12:00:00Z"
    }
  ],
  "identity_summary": {
    "dominant_masteries": ["scholar", "diplomacy"],
    "composite_identity": "Imperial Advisors",
    "stage": "strong",
    "identity_key": "composite:scholar:diplomacy",
    "identity_kind": "composite",
    "identity_name": null,
    "tradition_score": 58.0,
    "support_masteries": ["scholar", "diplomacy"],
    "tradition_scores": {"scholar": 49.5, "diplomacy": 45.0},
    "mastery_focus_tier": "school",
    "memory_interpretation": {
      "concept_key": "memory",
      "status": "contested",
      "selected_key": null,
      "candidates": [
        {
          "key": "living_legacy",
          "score": 7,
          "supporting_event_ids": ["uuid"],
          "contradicting_event_ids": [],
          "supporting_character_ids": ["uuid"],
          "evidence_kinds": ["loss", "memory"]
        },
        {
          "key": "open_knowledge",
          "score": 8,
          "supporting_event_ids": ["uuid"],
          "contradicting_event_ids": ["uuid"],
          "supporting_character_ids": ["uuid"],
          "evidence_kinds": ["knowledge", "memory"]
        }
      ],
      "evaluated_at": "2026-10-12T12:00:00Z",
      "schema_version": 1
    }
  },
  "recent_discoveries": [
    {
      "event_id": "uuid",
      "occurred_at": "2026-09-04T12:00:00Z",
      "stage": "discovered",
      "prior_stage": null,
      "discovery_type": "composite",
      "is_drift": false,
      "mastery": null,
      "mastery_tier": "tradition",
      "prior_mastery_tier": null,
      "composite_identity": "Imperial Advisors",
      "identity_key": null,
      "identity_kind": null,
      "identity_name": null,
      "tradition_score": 0.0,
      "summary": "Sect identity recognized as Imperial Advisors."
    },
    {
      "event_id": "uuid",
      "occurred_at": "2026-09-05T12:00:00Z",
      "stage": "strong",
      "prior_stage": "discovered",
      "discovery_type": "mastery_drift",
      "is_drift": true,
      "mastery": "sword",
      "mastery_tier": "school",
      "prior_mastery_tier": "tradition",
      "composite_identity": null,
      "identity_key": null,
      "identity_kind": null,
      "identity_name": null,
      "tradition_score": 0.0,
      "summary": "Sect mastery in sword recedes from public recognition."
    }
  ],
  "recent_identity_events": [
    {
      "event_id": "uuid",
      "occurred_at": "2026-09-04T12:00:00Z",
      "stage": "discovered",
      "prior_stage": null,
      "discovery_type": "composite",
      "is_drift": false,
      "mastery": null,
      "composite_identity": "Imperial Advisors",
      "summary": "Sect identity recognized as Imperial Advisors."
    }
  ]
}
```

`identity_summary.memory_interpretation` is optional for legacy or insufficient summaries. Candidate source references are bounded UUID lists in the owner's authorized sect response. `selected_key` is set only for a single supported candidate and is always `null` when status is `contested`. This projection reports deterministic evidence; it does not assert gameplay, schism, or PvP outcomes.

Errors:

- `401` unauthenticated
- `403` sect ownership violation
- `404` sect not found

### GET /sects/{sect_id}/identity-history

Purpose:

- return the owned sect's canonical identity-event timeline

Query parameters:

- `limit: int | 1..100`

Validation:

- endpoint is scoped to the authenticated principal's sect ownership

Response `200`:

```json
[
  {
    "event_id": "uuid",
    "occurred_at": "2026-09-04T12:00:00Z",
    "stage": "discovered",
    "prior_stage": null,
    "discovery_type": "composite",
    "is_drift": false,
    "mastery": null,
    "mastery_tier": "tradition",
    "prior_mastery_tier": null,
    "composite_identity": "Imperial Advisors",
    "identity_key": null,
    "identity_kind": null,
    "identity_name": null,
    "tradition_score": 0.0,
    "summary": "Sect identity recognized as Imperial Advisors."
  },
  {
    "event_id": "uuid",
    "occurred_at": "2026-09-05T12:00:00Z",
    "stage": "strong",
    "prior_stage": "discovered",
    "discovery_type": "mastery_drift",
    "is_drift": true,
    "mastery": "sword",
    "mastery_tier": "school",
    "prior_mastery_tier": "tradition",
    "composite_identity": null,
    "identity_key": null,
    "identity_kind": null,
    "identity_name": null,
    "tradition_score": 0.0,
    "summary": "Sect mastery in sword recedes from public recognition."
  }
]
```

Errors:

- `401` unauthenticated
- `403` sect ownership violation
- `404` sect not found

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

### GET /events/{event_id}/consequences

Purpose:

- resolve an exact canonical event independently of recent-event pagination
- return only same-sect explicitly linked events and persisted relationship changes, memories, event Chronicles, personal journals, and daily Chronicle records
- include the canonical event IDs selected for each run/day Chronicle; day-level inclusion is not proof that every listed event caused every other event
- require ownership of the event's sect; missing and foreign-owned event IDs return the same `404`
- bound each collection and set `truncated=true` when linked history exceeds the response limit

Provenance rules:

- `Memory.source_event_id` is authoritative; legacy `event_id` is used only when no source ID was persisted
- relationship changes reference `relationship_event_id` and expose `interaction_kind`, before/after scores, delta, and the recorded explanation hook
- malformed, missing, or cross-sect source IDs are not followed; narrative text is never used to infer a cause
- UI consumers must distinguish read failure, no persisted consequence, and unavailable source provenance

Response `200` includes `event`, `linked_events`, `relationships`, `memories`, `chronicles`, `daily_chronicles` (`chronicle` plus `source_event_ids`), `journals`, and `truncated`.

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

- ingest walking progress and convert it to raw resource units

Note:

- the current response payload still uses legacy field names such as `raw_qi` and `sect_qi_current` for compatibility with the live contract
- this is the current simple ingestion path; future Health Connect and HealthKit sync should use separate session-based import endpoints rather than overloading this contract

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

Future activity-sync direction:

- planned mobile health ingestion is documented in `docs/architecture/mobile-health-platform-integration.md`
- additive future endpoints should cover source connection, sync sessions, raw sample upload, commit, history, and sync status
- the existing `POST /steps` route should remain available for manual or legacy submission until the mobile sync pipeline is proven in production-like validation

### POST /allocate-qi

Purpose:

- persist sect resource allocation

Note:

- the route name remains legacy-compatible while the product language should now be read as Momentum-first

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

### POST /sect-actions

Purpose:

- execute a Momentum-costed sect action with an idempotency key
- optionally assign a sect-owned agent to a scheduled research action

Request body fields include:

```json
{
  "sect_id": "uuid",
  "action": "research",
  "sect_size": 5,
  "efficiency_bonus": 0.0,
  "acting_agent_id": "uuid"
}
```

`acting_agent_id` is optional and currently supported only for `research`. The server verifies the agent belongs to the sect, includes the assignment in the idempotency fingerprint, and persists the agent as the canonical event `initiator` on completion. The action-lifecycle worker commits that event and its evidence projection atomically. Only an explicitly assigned actor allows the research event to carry structured knowledge evidence; legacy unassigned research remains valid and untagged. Do not use a `target_agent_id` as a substitute for the actor. Daily Decisions exposes a sect-scoped optional selector and retains the assignment across retries.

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
- total allocated resource must be greater than zero
- sect must have sufficient resource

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

Purpose:

- report operational daily metrics for replay, outbox, chronicles, simulation, and sect evolution identity events

Query:

- `metric_date: yyyy-mm-dd`

Response `200`: `DailyMetricsResponse`

### GET /admin/events/metrics/sect-evolution-trend

Purpose:

- return time-bucketed sect evolution trend points across a date range

Query:

- `start_date: yyyy-mm-dd`
- `end_date: yyyy-mm-dd`

Response `200`:

```json
[
  {
    "metric_date": "2026-09-02",
    "discoveries": 3,
    "drifts": 1,
    "composite_reveals": 2
  },
  {
    "metric_date": "2026-09-03",
    "discoveries": 1,
    "drifts": 0,
    "composite_reveals": 1
  },
  {
    "metric_date": "2026-09-04",
    "discoveries": 0,
    "drifts": 2,
    "composite_reveals": 0
  }
]
```

Errors:

- `400` invalid date range

### GET /admin/events/metrics/operational-dashboard

Purpose:

- expose queue-health, chronicle reliability, and retention telemetry in one admin dashboard payload
- emit threshold-aware alert rows so operators can wire the response directly into runbooks and alerting checks

Query:

- `metric_date: yyyy-mm-dd`
- `outbox_lag_seconds: int | optional`
- `outbox_failed_messages: int | optional`
- `outbox_dead_letter_messages: int | optional`
- `max_chronicle_failure_rate: float | optional | 0..1`
- `max_chronicle_latency_seconds: float | optional`
- `min_chronicle_open_rate: float | optional | 0..1`
- `min_notification_interaction_rate: float | optional | 0..1`
- `min_daily_return_rate: float | optional | 0..1`

Response `200`:

```json
{
  "metric_date": "2026-09-07",
  "queue_pending": 4,
  "queue_processing": 1,
  "queue_failed": 2,
  "queue_dead_letter": 0,
  "queue_published": 18,
  "queue_oldest_pending_age_seconds": 90,
  "chronicle_success_rate": 0.88,
  "simulation_failures": 2,
  "avg_chronicle_latency_seconds": 410.5,
  "p95_chronicle_latency_seconds": 903.1,
  "chronicle_open_rate": 0.42,
  "notification_interaction_rate": 0.35,
  "daily_return_rate": 0.27,
  "thresholds": {
    "outbox_lag_seconds": 60,
    "outbox_failed_messages": 3,
    "outbox_dead_letter_messages": 0,
    "max_chronicle_failure_rate": 0.15,
    "max_chronicle_latency_seconds": 1200.0,
    "min_chronicle_open_rate": 0.25,
    "min_notification_interaction_rate": 0.2,
    "min_daily_return_rate": 0.1
  },
  "alerts": [
    {
      "code": "OUTBOX_LAG",
      "severity": "critical",
      "triggered": true,
      "value": 90.0,
      "threshold": 60.0,
      "message": "Oldest pending outbox age exceeds threshold."
    }
  ]
}
```

### GET /admin/events/metrics/sect-evolution-by-sect

Purpose:

- compare sect evolution discovery and drift momentum across sects over a date range

Query:

- `start_date: yyyy-mm-dd`
- `end_date: yyyy-mm-dd`
- `limit: int | 1..100`

Response `200`:

```json
[
  {
    "sect_id": "11111111-1111-1111-1111-111111111111",
    "sect_name": "Azure Court",
    "discoveries": 3,
    "drifts": 1,
    "composite_reveals": 2,
    "latest_event_at": "2026-09-04T12:00:00Z",
    "trend_direction": "rising"
  },
  {
    "sect_id": "22222222-2222-2222-2222-222222222222",
    "sect_name": "Iron Gale Sect",
    "discoveries": 0,
    "drifts": 2,
    "composite_reveals": 0,
    "latest_event_at": "2026-09-04T10:00:00Z",
    "trend_direction": "drifting"
  }
]
```

Errors:

- `400` invalid date range

### GET /admin/events/metrics/sect-evolution-dashboard

Purpose:

- return a compact dashboard summary ranking rising sects and flagging drifting sects over a date range

Query:

- `start_date: yyyy-mm-dd`
- `end_date: yyyy-mm-dd`
- `limit: int | 1..25`

Response `200`:

```json
{
  "start_date": "2026-09-02",
  "end_date": "2026-09-04",
  "total_sects": 2,
  "total_discoveries": 3,
  "total_drifts": 1,
  "total_composite_reveals": 2,
  "auth_abuse_counters": {
    "metric_date": "2026-09-04",
    "login_failed": 7,
    "login_locked": 2,
    "refresh_reuse_detected": 1,
    "register_rate_limited": 3,
    "login_rate_limited": 5,
    "refresh_rate_limited": 4,
    "logout_rate_limited": 1,
    "total_rate_limited": 13,
    "total_abuse_events": 23,
    "unique_ip_hashes": 6
  },
  "top_rising_sects": [
    {
      "sect_id": "11111111-1111-1111-1111-111111111111",
      "sect_name": "Azure Court",
      "discoveries": 3,
      "drifts": 1,
      "composite_reveals": 2,
      "latest_event_at": null,
      "trend_direction": "rising"
    }
  ],
  "drifting_sects": [
    {
      "sect_id": "22222222-2222-2222-2222-222222222222",
      "sect_name": "Iron Gale Sect",
      "discoveries": 0,
      "drifts": 2,
      "composite_reveals": 0,
      "latest_event_at": null,
      "trend_direction": "drifting"
    }
  ]
}
```

Errors:

- `400` invalid date range

## Post-Alpha Shared World API Direction

These surfaces are planned for post-alpha and describe the intended public contract direction once player-to-player sect interaction becomes a first-class layer.

Design rules:

- player-to-player interaction must remain canonical-event driven
- PvP is expressed through sect, agent, rivalry, prestige, diplomacy, and espionage systems rather than a disconnected combat minigame
- culture packs may change display language only; route semantics and event payloads stay shared across locales

### GET /world/interactions

Purpose:

- list current player-to-player sect interactions visible to the authenticated player's sects

Response `200`:

```json
[
  {
    "interaction_id": "uuid",
    "source_sect_id": "uuid",
    "target_sect_id": "uuid",
    "interaction_type": "prestige_contest",
    "status": "active",
    "latest_event_at": "2026-09-04T12:00:00Z",
    "headline": "Azure Court challenges Iron Gale Sect in a public prestige contest."
  }
]
```

### POST /world/interactions/diplomacy

Purpose:

- initiate a diplomacy, trade, mediation, or envoy interaction with another player-owned sect

Validation:

- authenticated principal must own the source sect
- target sect must be eligible for world interaction rules

### POST /world/interactions/espionage

Purpose:

- initiate covert pressure against another player-owned sect through deterministic espionage rules

### POST /world/interactions/prestige-contests

Purpose:

- create a public prestige contest that may escalate into agent duels, political embarrassment, institutional rivalry, or sect-wide recognition shifts

### POST /world/interactions/pvp-conflicts

Purpose:

- initiate player-versus-player sect conflict within the canonical simulation model

PvP direction:

- resolve through agent actions, sect state, memories, relationships, and deterministic event generation
- produce chronicles, gossip, and follow-up story chains
- never bypass canonical event emission

### GET /world/rivalries

Purpose:

- list active rivalries involving the authenticated player's sects, including NPC and player-owned rivals

Response `200`:

```json
[
  {
    "rivalry_id": "uuid",
    "owning_sect_id": "uuid",
    "counterparty_sect_id": "uuid",
    "counterparty_kind": "player",
    "intensity": "high",
    "latest_event_headline": "Beast Pavilion members accuse Azure Court of humiliating their elders in a public contest.",
    "latest_event_at": "2026-09-05T08:00:00Z"
  }
]
```

## Post-Alpha Inter-Player Event Model Direction

Planned canonical event categories for shared-world interaction:

- `diplomacy`
- `trade`
- `espionage`
- `competition`
- `conflict`
- `discovery`

Representative PvP-flavored event payload:

```json
{
  "system": "world_interaction",
  "interaction_type": "pvp_conflict",
  "source_sect_id": "uuid",
  "target_sect_id": "uuid",
  "contest_kind": "public_duel",
  "stakes": ["prestige", "tradition_recognition"],
  "supporting_masteries": ["sword", "fire"],
  "source_culture_pack": "eastern_realm",
  "target_culture_pack": "western_kingdom"
}
```

Cultivation level naming rule for all future shared-world APIs:

- payloads use canonical progression ids
- clients and culture packs render localized aliases separately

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

- step ingestion and Momentum allocation change downstream agent opportunities

### Relationships

- API surfaces for future interventions may alter agent social structures

### Memories

- write endpoints should produce events that can later generate memories indirectly

### Events

- no state-changing endpoint should bypass event emission in the full architecture