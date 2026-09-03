# Story Chain Engine v1 (Production)

The Story Chain Engine ensures that events influence later events instead of remaining isolated. It converts a single outcome into a deterministic causal arc: root event -> relationship pressure -> memory recall -> future consequence -> materialized event -> chronicle summary.

This is not an AI improvisation engine. It is a deterministic state machine that creates narrative continuity for gameplay and then gives the AI storyteller only fact-based inputs to render as prose.

## Goal

Given a seed event, automatically schedule follow-up beats that influence later gameplay, relationship state, memory recall, and narrative outcomes without giving AI authority over mechanics.

Example chain:

- Day 1: Li Shen defeats Chen Yu in a public duel.
- Day 2: Chen Yu remembers the humiliation and becomes resentful.
- Day 5: Chen Yu challenges Li Shen publicly.
- Day 15: Chen Yu attempts sabotage through covert interference.
- Day 30: the feud becomes a long-running narrative pillar visible in the chronicle, memory system, and future relationship pressure.

## Architecture

```mermaid
flowchart TD
  A[Root Event] --> B[Relationship Pressure]
  B --> C[Memory Recall + Goal Pressure]
  C --> D[Story Chain Rule Engine]
  D --> E[story_event_chains ledger]
  E --> F[Daily simulation finalization]
  F --> G[Due-step materialization]
  G --> H[World event + participants]
  H --> I[Chronicle + journal generation]
  I --> J[AI narration only]
```

### Components

- `src/wuxia/domain/events/story_chain_rules.py`: deterministic step generation rules
- `src/wuxia/infrastructure/database/orm/story_event_chains.py`: durable ledger and state model
- `src/wuxia/application/simulation_service.py`: materialization and retry behavior
- `src/wuxia/domain/agents/memory_hooks.py`: memory categories derived from events and relationship outcomes
- `src/wuxia/domain/agents/decision.py` and goal engine: future goal/decision pressure pulls from memory and relationship context
- `src/wuxia/infrastructure/ai/storyteller.py`: narrative summarizer; no gameplay authority

## Schema

### `story_event_chains`

| Field | Type | Purpose |
|---|---|---|
| id | UUID | Stable row identity |
| chain_id | UUID | One causal thread across all steps |
| root_event_id | UUID | Original trigger event |
| sect_id | UUID | Owning sect |
| initiator_agent_id | UUID | Actor whose grievance or intent escalates |
| target_agent_id | UUID | Counterpart being targeted |
| step_kind | string | resentment, challenge, sabotage, or future custom step |
| event_type | enum | Canonical event type on materialization |
| scheduled_for | timestamp | When the step becomes due |
| status | string | pending, published, failed, dead_letter |
| produced_event_id | UUID nullable | Event row created from this scheduled beat |
| payload | JSONB | Summary, severity, delta, interaction kind, causal metadata |
| retry_count | int | Processing retries |
| max_retries | int | Retry budget before dead-letter |
| created_at | timestamp | row creation |
| processed_at | timestamp | materialization completion |
| last_error | string | failure reason |

### Important uniqueness and integrity rules

- unique `(root_event_id, initiator_agent_id, target_agent_id, step_kind)`
- `root_event_id` must reference a real event row
- `produced_event_id` must be a canonical event row when present
- `payload` must include enough structured data for replay and narration

## Services

### 1. StoryChainRuleEngine

Purpose: transform a root event and influencing context into scheduled follow-ups.

Inputs:
- root event
- event type
- interaction kind
- relationship opportunities or directional delta
- memory recall summary
- active goal pressure
- simulation timestamp

Output:
- ordered set of `StoryChainStep` records

Deterministic rule: any given input tuple yields the same ordered steps.

### 2. StoryChainPersistenceService

Purpose: save step rows durably and prevent duplicates.

Responsibilities:
- idempotent insertion by stable step identity
- status transitions: pending -> published / failed / dead_letter
- retry tracking and backoff handling
- durable linkage to root event and produced events

### 3. StoryChainMaterializationService

Purpose: execute due steps at scheduled times.

Responsibilities:
- fetch due pending steps
- create canonical `events` rows and `event_participants`
- link `produced_event_id` back to the chain row
- mark rows as published
- record last_error and retry state on failures

### 4. StoryChainInfluenceScorer

Purpose: combine direct causality with non-event drivers.

Influence score:

score = relationship_pressure + memory_impact + goal_pressure + event_severity + context_weight

Where:
- relationship_pressure is derived from relationship delta and interaction polarity
- memory_impact is derived from recall strength of prior emotionally salient events
- goal_pressure is derived from active goal conflict or pursuit urgency
- event_severity is the root event severity or follow-up event severity
- context_weight adds deterministic modifiers based on shared history or repeated conflict

This allows a chain to become stronger after repeated cycles, while still remaining deterministic.

## Deterministic Generation Rules

### Rule 1: Root event triggers follow-up possibility

If an event has meaningful negative outcome or strong emotional signal, it can seed a chain.

Example:
- public defeat
- betrayal
- humiliation
- romantic rejection
- public praise that creates rivalry

### Rule 2: Relationship pressure is the primary accelerator

A relationship opportunity with substantial negative delta increases the probability and intensity of follow-up beats.

Example trigger:
- delta <= -8
- negative social outcome
- direct public humiliation

Generated follow-up cadence:
- +1 day: resentment
- +5 days: challenge
- +15 days: sabotage

### Rule 3: Memory recall amplifies outcome intensity

If the root event matches a prior memory class such as betrayal, defeat, mentor bond, or training rivalry, the follow-up score is increased.

Examples:
- repeated defeat against same rival increases challenge severity
- betrayal memory intensifies retaliation timing
- mentor-bond memory escalates protection or loyalty-driven retaliation

### Rule 4: Goal pressure affects timing and tone

If an agent has an active goal that conflicts with the new causal thread, the chain can be shortened or redirected.

Examples:
- goal = to reclaim honor -> challenge occurs earlier
- goal = to maintain sect stability -> sabotage is delayed or softened
- goal = to protect mentor -> a defensive retaliation is scheduled instead of reckless revenge

### Rule 5: Chain identity is stable

The same `(root_event_id, initiator_agent_id, target_agent_id, step_kind)` must always resolve to the same step identity. That prevents duplicate arcs and supports replay safety.

### Rule 6: Story beats are real events, not fantasy fragments

Every scheduled step becomes a canonical event row before narration. AI can only interpret these factual outputs.

### Rule 7: Retry and dead-letter safety

If processing fails:
- increment retry_count
- use backoff
- if retries are exhausted, mark `dead_letter`
- preserve root cause in `last_error`
- allow controlled replay by admin or repair workflow

## Operational Safety Invariants

The runtime contract for story-chain and outbox processing must be explicit and replay-safe:

- no silent retry loop: every retryable failure must leave an auditable record in `last_error` and `retry_count`
- dead-letter transitions happen only after `max_retries` is reached, and must stamp `dead_lettered_at`
- dead-letter rows are never auto-reprocessed without an explicit repair or replay action
- a repeated due step or duplicate outbox message must not create a second chain row or second event row for the same logical identity
- queue observability must track backlog, retry failure rate, and dead-letter volume so operators can detect drift early

## Idempotent Replay Contract

The event stream and story-chain ledger must be replay-safe under Postgres:

- stable step identity is derived from the causal tuple (`root_event_id`, `initiator_agent_id`, `target_agent_id`, `step_kind`)
- unique database constraints prevent duplicate chain rows for the same logical step
- the same outbox payload must be materialized once and then treated as a no-op on retry
- when a replay occurs, `produced_event_id` remains stable and the unit of work is not duplicated
- the final chronicle must only summarize committed facts already present in the event store

This contract is the difference between a believable narrative engine and a nondeterministic state machine.

## Example: 30-day narrative arc

### Seed event

Root event: `Li Shen defeats Chen Yu in a public training duel`.

### Day 1
- Relationship delta: severe negative for Chen Yu
- Memory hook: defeat memory
- Goal pressure: Chen Yu’s goal = reclaim honor
- Generated step: `resentment` scheduled for day +1

### Day 2
- Materialized event: public resentment and private vows
- Story chain row published with `produced_event_id`
- Memory record created: `defeat memory`

### Day 5
- Relationship pressure remains high
- Goal conflict amplifies challenge timing
- Generated step: `challenge` scheduled for day +5
- Materialized event: a formal challenge or public contest

### Day 15
- Prior memory of humiliation plus broken trust increases sabotage intensity
- Generated step: `sabotage` scheduled for day +15
- Materialized event: covert interference in logistics, resources, or sect operations

### Day 30
- Chronicle includes the chain as a coherent arc: humiliation -> resentful challenge -> sabotage -> lasting enmity
- The event stream contains the entire traceable cause path
- The memory system can now recall the earlier betrayal or defeat and influence future decisions

This produces a compelling multi-day narrative without unrestricted AI generation.

## Example Rule Logic

```python
score = (
    relationship_pressure
    + memory_impact
    + goal_pressure
    + event_severity
    + context_weight
)

if event_is_negative and score >= threshold:
    schedule_resentment(day=+1)
    schedule_challenge(day=+5)
    schedule_sabotage(day=+15)
```

### Example scoring inputs

- relationship_pressure: -18 from public defeat
- memory_impact: +6 from previous humiliation memory
- goal_pressure: +8 because goal is honor restoration
- event_severity: 0.8
- context_weight: +2 because same rival has been targeted before

Result: chain is strong, scheduled, and deterministic.

## Service Interaction Flow

1. root event enters world event stream
2. relationship service emits opportunities
3. memory service extracts hooks from the same event
4. goal engine computes pressure against active goals
5. story chain engine scores influence and schedules follow-ups
6. due-step worker materializes future world events
7. chronicle generator summarizes the factual sequence

## Testing Strategy

### Unit tests

- chain generation creates deterministic step ordering
- only negative or high-pressure triggers create follow-ups
- duplicate steps are not re-created
- memory hook type mapping matches event categories
- goal pressure alters timing or severity deterministically

### Integration tests

- root event inserts chain rows in PostgreSQL
- due-step processing writes canonical event rows and participants
- produced_event_id is persisted and linked to the chain step
- retries and dead-letter transitions work under failure injection

### Narrative tests

- chronicle output only mentions supplied real events
- no invented mechanics, hidden outcomes, or fabricated rival motives
- chain summary preserves causal ordering

### Example test cases

```python
def test_story_chain_step_identity_is_stable():
    chain_a = build_story_chain_steps(...)
    chain_b = build_story_chain_steps(...)
    assert chain_a[0].chain_id == chain_b[0].chain_id


def test_relationship_and_goal_pressure_shortens_or_strengthens_arc():
    score = compute_story_chain_influence(...)
    assert score >= threshold_for_challenge_escalation


def test_story_chain_does_not_create_fictional_events():
    chronicle = summarize_chain(events=[...])
    assert "secret coup" not in chronicle if no event supplied
```

## Operational Notes

- Validate idempotency before deployment and after every migration.
- Keep chain processing in a replay-safe state machine.
- Monitor throughput, retry counts, and dead-letter volume.
- Prefer admin replay over ad hoc reprocessing.
- Treat AI as downstream reporting, not source-of-truth simulation logic.

## Summary

The Story Chain Engine is the project’s causal narrative backbone. It turns single events into long-running, replayable arcs that respect the deterministic simulation boundary while allowing the game world to feel alive. The core invariant is simple:

Every story beat must be produced from an actual event, linked to a root cause, and explainable in the event stream.

That makes the engine both compelling to players and safe for a simulation-first product.
