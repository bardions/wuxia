# Memory System

## Purpose

This document defines how Memories are created, retained, decayed, and used by Agents in decision-making.

## Assumptions

- Memory is an owned child entity of Agent.
- Memory is not only narrative flavor; it must affect behavior.
- Important memories persist longer and exert more influence.
- Memory influence must be explainable and deterministic.

## Core Model

Each Memory contains:

- summary
- memory_type
- importance
- emotional_weight
- source_event_id / timestamp
- created_at compatibility fields
- optional expiry
- replay_count
- last_recalled_at

The first production memory categories are:

- training
- defeat
- friendship
- betrayal
- promotion
- plus legacy support for triumph, trauma, bond, grudge, revelation, oath

## Memory Creation

Memories are created when a relationship or event crosses significance thresholds.

Common triggers:

- shared_training
- public_praise
- humiliation / defeat
- broken_promise / secret_betrayal
- alliance / victory
- breakthrough
- revelation
- oath

Creation rules consider:

- event severity
- relationship delta magnitude
- emotional weight
- replay history
- whether the recollection is tied to a future narrative opportunity

## Memory Importance

Importance is a stable creation-time measure between 0.0 and 1.0.

Suggested model:

$$
importance = clamp(0.0, 1.0, base\_type\_weight + 0.4 \times event\_severity + 0.2 \times |emotional\_weight|)
$$

Interpretation:

- 0.0 to 0.2: trivial
- 0.21 to 0.5: meaningful
- 0.51 to 0.8: strong
- 0.81 to 1.0: life-defining

## Memory Retention

Retention strength is dynamic and decays over time.

Suggested formula:

$$
strength(now) = importance \times retention(now)
$$

Where retention follows a decay curve based on time since creation or recall.

## Memory Decay

Recommended forgetting model:

$$
retention = e^{-elapsed\_days / stability}
$$

Where stability grows with importance and replay count.

Suggested stability:

$$
stability = 1 + 9 \times importance + 2 \times replay\_count
$$

Result:

- low-importance memories decay quickly
- repeatedly recalled memories become persistent
- highly emotional events can remain relevant for long periods

## Decision Influence

Memories influence decision-making in three ways:

1. salience amplification of related stimuli
2. emotional bias toward or away from certain targets
3. persistence of social interpretations over time

Examples:

- a betrayal Memory increases rival salience and decreases trust-driven cooperation
- a triumph Memory increases willingness to risk advancement
- a bond Memory increases protection behavior toward the linked agent

## Memory Recall

Memory recall should be selective, not exhaustive.

Recommended process:

1. derive context-relevant memory types
2. rank live memories by strength
3. take top N memories only
4. apply influence to the evaluation phase
5. increment replay count and update recall timestamp

## Schema

```sql
CREATE TABLE memories (
    id UUID PRIMARY KEY,
    agent_id UUID NOT NULL,
    memory_type memory_type NOT NULL,
    summary TEXT NOT NULL,
    importance DOUBLE PRECISION NOT NULL,
    emotional_weight DOUBLE PRECISION NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    event_id UUID,
    expires_at TIMESTAMPTZ,
    replay_count INT NOT NULL DEFAULT 0,
    last_recalled_at TIMESTAMPTZ
);
```

## Indexes

- `agent_id`
- `(agent_id, importance DESC)`
- `event_id`
- `expires_at WHERE expires_at IS NOT NULL`
- `(agent_id, last_recalled_at DESC NULLS LAST)`

## Algorithms

### Create Memory

```text
Input: event, participant_role, relationship_context
1. derive memory_type
2. compute importance
3. compute emotional_weight
4. persist memory on participating agents
5. optionally set expires_at for low-importance temporary memories
```

### Forget Weak Memories

```text
Input: now
1. compute strength for each live memory
2. drop memories below forget threshold
3. preserve explicit hard-expiry semantics where configured
```

## Examples

### Example 1: Breakthrough Memory

- Event: disciple reaches Foundation
- Memory Type: triumph
- Importance: 0.78
- Emotional Weight: +0.85

Effect:

- boosts future confidence around cultivation opportunities
- increases chance of mentoring or public celebration events

### Example 2: Espionage Trauma

- Event: trusted guard framed during rival infiltration
- Memory Type: trauma
- Importance: 0.88
- Emotional Weight: -0.90

Effect:

- amplifies suspicion stimuli
- makes future betrayal and investigation actions more likely

## Impact On Core Domains

### Agents

- memories alter evaluation and action scores

### Relationships

- memories preserve emotional residue that relationships alone cannot capture

### Events

- high-importance memories make future event chains more coherent and story-worthy

## Design Guidance

- keep memory types compact and interpretable
- store summary text for story surfaces, but drive decisions from structured weights
- avoid creating memories for every trivial event