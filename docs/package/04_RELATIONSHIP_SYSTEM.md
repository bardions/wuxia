# Relationship System

## Purpose

This document defines the social simulation system for friendship, rivalry, mentorship, trust, and loyalty.

## Assumptions

- Relationships are directional.
- Relationships are numeric first, labels second.
- Relationship labels emerge from thresholds or explicit role assignment.
- Relationships influence future Agent decisions, Memory weighting, and Event likelihood.

## Core Concepts

### Relationship Score

- integer range: -100 to +100
- higher means more goodwill and reliability
- lower means greater hostility and danger

### Relationship Types

- Neutral
- Friend
- Rival
- Mentor
- Disciple
- Trusted Companion
- Enemy

### Supporting Dimensions

- trust: confidence in reliability
- loyalty: allegiance to sect or person
- affinity: emotional alignment, if modeled separately in derived analytics

## Relationship Rules

### Thresholds

| Score Range | Default Type |
|---|---|
| -100 to -60 | Enemy |
| -59 to -20 | Rival |
| -19 to +19 | Neutral |
| +20 to +59 | Friend |
| +60 to +100 | Trusted Companion |

Explicit roles:

- Mentor
- Disciple

These roles can override threshold labels until the relationship falls beneath a dissolution threshold.

## Friendship

Friendship grows from:

- successful cooperation
- shared training
- mutual defense
- receiving help during crises

Effects:

- higher cooperation probability
- lower betrayal probability
- stronger memory replay for shared events

## Rivalry

Rivalry grows from:

- competition for prestige
- repeated slights
- failed alliances
- clashing goals or promotions

Effects:

- more challenge and sabotage events
- stronger negative memory retention
- more rapid escalation under stress

## Mentorship

Mentorship is an explicit social role, not only a score outcome.

Created by:

- sect assignment
- voluntary teaching relationship
- rescue, oath, or lineage event

Effects:

- higher skill transfer probability
- strong loyalty influence
- severe fallout if betrayed

## Trust

Trust measures reliability under uncertainty.

Trust is affected by:

- kept promises
- shared success
- secrecy violations
- espionage suspicion
- response during emergencies

Trust should influence whether an agent interprets ambiguous events positively or negatively.

## Loyalty

Loyalty measures commitment to the sect, leader, or bond.

It is shaped by:

- resource fairness
- recognition and promotion
- punishment severity
- ideological alignment
- cumulative memories of treatment

## Formula Framework

### Relationship Score Update

Use a bounded additive update:

$$
score_{new} = clamp(-100, 100, score_{old} + \Delta event + \Delta memory + \Delta context)
$$

Where:

- $\Delta event$ is the direct effect of the current event
- $\Delta memory$ is the echo effect of relevant recalled memories
- $\Delta context$ captures traits, goals, and status tension

### Trust Update

$$
trust_{new} = clamp(-100, 100, trust_{old} + reliability\_signal - deception\_signal)
$$

### Loyalty Drift

$$
loyalty\_pressure = reward\_fairness + ideological\_fit - humiliation - neglect
$$

## Example Relationship Events

| Event | Score Change | Trust Change | Notes |
|---|---:|---:|---|
| Shared victory | +8 | +6 | Stronger if risk was high |
| Training help | +4 | +3 | Repeats can create friendship |
| Public insult | -6 | -2 | Larger impact if remembered by witnesses |
| Betrayal | -25 | -40 | Usually creates lasting Memory |
| Rescue from danger | +15 | +20 | Candidate for mentor or companion arc |

## Examples

### Example 1: Friendship Growth

- Wei Xiu and Lin Mei spar together for five days.
- They share two successful expeditions.
- Their relationship score rises from +10 to +27.
- Type changes from Neutral to Friend.

Impact:

- Agents are more likely to cooperate.
- Memories of shared success boost future trust.
- Events involving one agent increase salience for the other.

### Example 2: Mentor Collapse

- Elder Han mentors disciple Ren.
- Ren is later exposed in a rival-sect espionage event.
- Trust drops sharply and relationship score falls below dissolution threshold.

Impact:

- Mentor role dissolves.
- Both agents receive high-importance Memories.
- Future Events around betrayal gain increased narrative weight.

## Database Design

### Core Table Shape

```sql
CREATE TABLE relationships (
    id UUID PRIMARY KEY,
    sect_id UUID NOT NULL,
    source_agent_id UUID NOT NULL,
    target_agent_id UUID NOT NULL,
    relationship_type relationship_type NOT NULL,
    score INT NOT NULL CHECK (score >= -100 AND score <= 100),
    previous_type relationship_type,
    last_event_id UUID,
    updated_at TIMESTAMPTZ NOT NULL
);
```

### Index Strategy

- `(source_agent_id, target_agent_id)` unique constraint
- `source_agent_id` for outbound scans
- `target_agent_id` for reciprocal analysis
- `sect_id` for sect-local simulation

## System Impact Checklist

### Agents

- relationships directly change action scores and legal social actions

### Memories

- strong relationship events should create stronger or longer-lived Memories

### Events

- relationship transitions should emit first-class Events when story-worthy

## Design Guidance

- keep rules interpretable
- prefer few strong relationship transitions over many noisy micro-updates
- emit events when a label transition matters
- store enough context to explain why a relationship changed