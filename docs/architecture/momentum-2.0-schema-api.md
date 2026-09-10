# Momentum 2.0 Schema and API Design

## Purpose

This document defines the schema and API deltas required to move from a single-resource daily budget to the Momentum 2.0 model: baseline grant, active/reserve slices, optional activity leverage, and overflow conversion into soft-value flexibility tokens.

The design keeps the canonical simulation model intact and layers a player-facing resource contract over it. It must remain deterministic, replay-safe, and compatible with the current outbox and worker-plane architecture.

## 1. Design goals

- baseline Momentum must always exist so players can complete a daily loop without walking
- activity-derived Momentum remains optional leverage rather than a hard gate
- reserve and active pools protect the daily loop from streak variance and bad days
- overflow conversion produces flexibility value instead of permanent raw power
- all state transitions must be auditable through canonical events and outbox-driven projections
- all API surfaces must keep the same player trust model: server-authoritative, deterministic, and explainable

## 2. Canonical data model

### Sect momentum fields

Add or expand the canonical sect record with the following fields:

```sql
ALTER TABLE sects ADD COLUMN IF NOT EXISTS momentum_active DOUBLE PRECISION NOT NULL DEFAULT 0.0;
ALTER TABLE sects ADD COLUMN IF NOT EXISTS momentum_reserve DOUBLE PRECISION NOT NULL DEFAULT 0.0;
ALTER TABLE sects ADD COLUMN IF NOT EXISTS momentum_overflow DOUBLE PRECISION NOT NULL DEFAULT 0.0;
ALTER TABLE sects ADD COLUMN IF NOT EXISTS momentum_soft_cap DOUBLE PRECISION NOT NULL DEFAULT 100.0;
ALTER TABLE sects ADD COLUMN IF NOT EXISTS momentum_daily_grant DOUBLE PRECISION NOT NULL DEFAULT 25.0;
ALTER TABLE sects ADD COLUMN IF NOT EXISTS momentum_last_updated TIMESTAMPTZ NOT NULL DEFAULT NOW();
ALTER TABLE sects ADD COLUMN IF NOT EXISTS momentum_trust_score DOUBLE PRECISION NOT NULL DEFAULT 1.0;
ALTER TABLE sects ADD COLUMN IF NOT EXISTS momentum_session_state VARCHAR(32) NOT NULL DEFAULT 'idle';
```

### Derived tables

Add a ledger table for momentum causality and auditability:

```sql
CREATE TABLE IF NOT EXISTS sect_momentum_events (
  id UUID PRIMARY KEY,
  sect_id UUID NOT NULL,
  source_type VARCHAR(32) NOT NULL,
  source_id UUID NULL,
  event_type VARCHAR(64) NOT NULL,
  amount DOUBLE PRECISION NOT NULL,
  active_before DOUBLE PRECISION NOT NULL,
  reserve_before DOUBLE PRECISION NOT NULL,
  overflow_before DOUBLE PRECISION NOT NULL,
  active_after DOUBLE PRECISION NOT NULL,
  reserve_after DOUBLE PRECISION NOT NULL,
  overflow_after DOUBLE PRECISION NOT NULL,
  trust_score DOUBLE PRECISION NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

This table serves as the authoritative ledger for:

- daily baseline grants
- activity-derived Momentum contributions
- reserve refill events
- overflow conversion to flexibility tokens
- anti-cheat quarantine or settlement events

### Session and trust state

Add a small session summary table for no-wait experience and retention analytics:

```sql
CREATE TABLE IF NOT EXISTS sect_session_summary (
  sect_id UUID PRIMARY KEY,
  last_session_kind VARCHAR(32) NOT NULL DEFAULT 'casual',
  last_session_minutes INTEGER NOT NULL DEFAULT 0,
  meaningful_actions_available INTEGER NOT NULL DEFAULT 0,
  last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

This is a read-model table; it is not the canonical gameplay source of truth. The canonical state remains in the sect and event ledger.

## 3. Runtime rules

### Baseline grant

The `momentum_daily_grant` value should be server-authoritative and granted each day even when no activity is tracked.

Pseudo-rule:

```text
baseline_grant = max(25.0, configured_daily_grant)
active = active + baseline_grant
reserve = reserve + floor(baseline_grant * 0.25)
```

The key rule is that players can complete the loop without a step-based dependency.

### Activity yield and soft cap

Activity increases `momentum_active` only up to a soft cap:

```text
activity_gain = clamp(raw_activity_force, 0.0, momentum_soft_cap)
active_gain = min(activity_gain, momentum_soft_cap - active)
```

If the gain exceeds direct room, the surplus becomes overflow value:

```text
overflow_gain = max(0.0, activity_gain - direct_capacity)
```

The design keeps extra activity meaningful through flexibility credits rather than direct power inflation.

### Reserve and active separation

Store at least two distinct pools:

- `momentum_active`: directly spendable in daily decisions and operations
- `momentum_reserve`: protected bucket used for recovery and weekly or strategic actions

Depletion rules:

```text
if active < spend_cost:
    if reserve > 0:
        reserve -= deficit * reserve_recovery_factor
        active = 0
    else:
        deny action
```

This ensures a bad day does not obliterate the loop entirely, while still preventing unlimited spend.

## 4. Event emissions

Every momentum mutation should emit a canonical event on the domain event stream or outbox so that analytics, chronicle rendering, and replay all remain aligned.

Recommended event names:

- `momentum.daily_grant_applied`
- `momentum.activity_earned`
- `momentum.reserve_protected`
- `momentum.overflow_converted`
- `momentum.quarantine_applied`
- `momentum.settled_to_active`

Example event payload:

```json
{
  "sect_id": "uuid",
  "source": "activity-import",
  "source_id": "uuid",
  "type": "momentum.activity_earned",
  "details": {
    "raw_gain": 18.4,
    "active_before": 24.0,
    "active_after": 42.4,
    "reserve_before": 15.0,
    "reserve_after": 15.0,
    "overflow_before": 0.0,
    "overflow_after": 2.2,
    "soft_cap": 100.0,
    "trust_score": 0.98
  }
}
```

This keeps product, analytics, and story rendering data from drifting out of sync.

## 5. API deltas

The API should expose the same read model as the current sect APIs but with explicit momentum composition.

### Read model additions

```json
{
  "sect_id": "uuid",
  "momentum": {
    "active": 42.0,
    "reserve": 18.0,
    "overflow": 6.0,
    "soft_cap": 100.0,
    "daily_grant": 25.0,
    "last_updated": "2026-09-10T12:00:00Z",
    "trust_score": 0.98,
    "session_state": "standard"
  },
  "activity_summary": {
    "activity_today": 54.0,
    "activity_soft_cap_used": 46.0,
    "overflow_tokens": 6.0,
    "provisional_imports": 1
  }
}
```

### API endpoints

1. GET /api/v1/sects/{sect_id}/momentum
   - returns the current active/reserve/overflow breakdown and trust status
2. GET /api/v1/sects/{sect_id}/momentum/history
   - returns ledger entries with event type, amount, and timestamp
3. POST /api/v1/sects/{sect_id}/momentum/settle
   - for quarantined or provisional activity: marks imported activity as settled and applies final adjustments
4. POST /api/v1/sects/{sect_id}/momentum/overflow-convert
   - converts accumulated overflow value into flexibility credits, not direct spendable power
5. GET /api/v1/players/{player_id}/session-summary
   - returns short/standard/deep session guidance based on last meaningful actions and available choices

### Backward-compatibility contract

The legacy `qi_current` and `qi_cap` fields remain available as compatibility fields only where the existing schema still depends on them. The canonical server contract must be Momentum-first, with Qi treated as a deprecated read alias during migration.

## 6. Frontend contract changes

The dashboard should show a three-part summary:

- baseline grant and daily loop completion
- activity-derived leverage and soft cap usage
- reserve and overflow flexibility status

Example UI labels:

- Baseline Momentum: 25.0
- Active today: 42.0
- Reserve buffer: 18.0
- Overflow tokens: 6.0
- Soft cap usage: 42% / 100%

This makes fairness visible and reduces the perception that steps are required to “unlock” the daily loop.

## 7. Operational rules

- all momentum mutations must be emitted to the outbox as part of the canonical event flow
- suspicious imports must be quarantined before settlement, not applied immediately
- duplicate imports must be deduplicated by stable source and timestamp keys
- overflow conversion must never increase permanent action power; it only increases flexibility and information depth
- low-activity days must still reveal meaningful world discoveries, diplomacy opportunities, and social context through narrative summaries and gossip

## 8. Delivery risks

- overloading the UI with too much raw numerical detail
- treating overflow conversion as direct power instead of flexible leverage
- letting activity-derived gains become a mandatory power gate
- failing to track causality in the momentum ledger, which would make later tuning untrustworthy

Mitigation:

- keep all player-facing language in “day loop / reserve / leverage” terms, not “energy points” or “vitality” terminology
- use soft caps and conversion rules to maintain parity across session length
- enforce ledger-based auditability and replay checks before release
