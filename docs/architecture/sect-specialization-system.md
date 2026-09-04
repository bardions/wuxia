# Sect Specialization System

## Purpose

Sect specialization is a lightweight identity layer for a sect. It does not create a new economic loop, new resource, or new combat system. Instead, it changes how the existing systems behave:

- which events are more likely to be generated
- how relationship pressure accumulates
- which memory categories become more prominent
- which story-chain rules are more likely to escalate
- how chronicles are phrased and framed

This makes specialization a stylistic and strategic filter on the existing simulation rather than a separate subsystem.

Sect specialization is distinct from sect evolution: specialization defines the sect’s current identity lens, while sect evolution captures repeated priorities that later surface as masteries.

## Core design rule

A specialization is a persistent sect profile that biases the existing event pipeline without changing deterministic rules. The canonical simulation remains the source of truth.

Implementation principle:

- no new core mechanics
- no new currencies or loops
- no hidden modifiers outside the existing event, relationship, memory, and chronicle layers
- all effects are expressed as weighted tendencies over existing data

## Specialization model

Each sect has one active specialization slug and a tier.

```text
sect_specialization = {
  slug: "martial" | "scholar" | "diplomatic" | "shadow" | "balanced",
  tier: "founder" | "established" | "renowned",
  changed_at: datetime,
  reason: optional string,
}
```

The specialization should be stored as metadata on the sect aggregate or sector profile, not as a separate simulation branch. It is resolved during event generation and narrative rendering by reading the sect’s current specialization and tier.

## Specializations

### 1. Balanced Sect

Fantasy identity:
- A sect that prizes stability, discipline, and broad competence.
- It is respected because it can handle many problems without spectacular extremes.

Passive bonuses:
- modestly smoother relationship recovery after conflict
- slightly more stable memory decay outcomes
- less volatility in story-chain escalation

Event generation tendencies:
- training, alliance, mentorship, resource management, and public recognition events are favored
- fewer dramatic betrayals or extreme rivalry spikes

Relationship tendencies:
- relationship drift is more likely toward trust, mentorship, and balanced rivalry than pure hostility
- mixed social circles are easier to maintain

Story chain tendencies:
- chains are more likely to progress through challenge, competition, or reputation than sabotage or obsession
- escalation tends to be measured and durable

Chronicle style differences:
- chronicles emphasize continuity, resilience, and steady reputation
- language is measured and historically grounded

Long-term strengths:
- consistent adaptation
- broad legitimacy
- enduring sect stability

Long-term weaknesses:
- slower to reach shocking dominance
- less effective in extreme political or covert scenarios

### 2. Martial Sect

Fantasy identity:
- A sect defined by martial discipline, prestige, and body-to-body mastery.
- It carries the reputation of directness and visible strength.

Passive bonuses:
- duel, sparring, and challenge events gain more narrative weight
- public reputation and status-linked memories become more durable
- rival relationships escalate faster after defeats or public challenges

Event generation tendencies:
- tournaments, practice duels, open challenges, fractures in status, and public demonstrations are common

Relationship tendencies:
- stronger resentment after humiliation
- stronger camaraderie after shared victories
- more direct friend/rival/enemy patterns

Story chain tendencies:
- challenge and revenge chains are more likely
- public confrontation carries higher escalation weight than subtle intrigue

Chronicle style differences:
- prose is more kinetic and dramatic
- battle references, public prestige, and status renown dominate

Long-term strengths:
- rapid visible strength gains
- strong deterrence and status pressure
- potent rival and enemy narratives

Long-term weaknesses:
- reputational overextension
- increased risk of costly rivalry spirals
- less effective at subtle diplomacy or patient intrigue

### 3. Scholar Sect

Fantasy identity:
- A sect built on learning, memory, refinement, and disciplined inquiry.
- It excels by understanding patterns before acting.

Passive bonuses:
- memory retention is more durable for high-importance events
- insight-driven decisions gain more weight through accumulated memory and goal pressure
- public recognition events tied to research, training, and breakthroughs are amplified

Event generation tendencies:
- learning, mentorship, research, debate, archive discoveries, and reputation-building milestones appear more often

Relationship tendencies:
- trust grows through recurring knowledge exchange and mentorship
- rivalries are often intellectual, layered, and long-lived

Story chain tendencies:
- chains lean toward reputation, mentorship, competition over methods, and delayed revenge through knowledge or reputation damage
- sabotage is more likely to be subtle and strategic

Chronicle style differences:
- chronicles are more reflective, archival, and layered
- emphasis on insight, lineage, and scholarly reputation

Long-term strengths:
- deep memory-driven continuity
- stronger long-view strategic behavior
- durable influence through reputation and knowledge

Long-term weaknesses:
- slower to react in immediate crises
- vulnerable to covert pressure and identity-based manipulation
- weaker in purely direct confrontation

### 4. Diplomatic Sect

Fantasy identity:
- A sect whose power is expressed through trust, negotiation, and cultivated alliances.
- It shapes the world through status, ceremony, and relationship influence.

Passive bonuses:
- public praise, alliance, and diplomacy events gain more narrative weight
- relationship recovery after minor conflict is smoother
- social reputational memory has stronger long-term influence

Event generation tendencies:
- diplomacy, mediation, alliance conferences, public recognition, and ceremonial rituals appear more often

Relationship tendencies:
- stronger positive drift toward allies and mentors
- lower chance of escalating purely hostile chains unless provoked in a public or humiliating way

Story chain tendencies:
- long-form chains are more likely to focus on alliance stress, betrayal, public humiliation, or silent political rivalry
- escalation tends to be strategic rather than immediate

Chronicle style differences:
- prose foregrounds alliance, symbolism, ceremony, and political nuance
- narratives feel layered and courtly rather than direct

Long-term strengths:
- resilient alliance networks
- strong social persuasion and legitimacy
- long-term political leverage

Long-term weaknesses:
- weaker under direct coercion or covert sabotage
- vulnerable when public trust is broken
- slower to seize sharp tactical advantage

### 5. Shadow Sect

Fantasy identity:
- A sect whose power is hidden, patient, and destabilizing.
- It operates through secrecy, pressure, and quiet manipulations rather than obvious force.

Passive bonuses:
- covert or hidden action patterns become more visible in memory and event generation
- betrayal, clandestine pressure, and secret conflict chains escalate more quickly
- reputation can be built through fear and silence as much as open status

Event generation tendencies:
- sabotage, secret meetings, covert interference, concealment, intimidation, and hidden rivalry outcomes are favored

Relationship tendencies:
- distrust accumulates faster
- friend/enemy transitions sharpen more quickly
- retaliatory chains are more likely to appear after betrayal or insult

Story chain tendencies:
- sabotage, revenge, stealth retaliation, and hidden pressure chains are strongest
- longer chains are more likely to be covert and multi-step

Chronicle style differences:
- prose is darker, more private, and more ominous
- emphasis on hidden motives, quiet signals, and delayed consequences

Long-term strengths:
- powerful covert influence
- excellent response to betrayal or secrecy
- devastating escalation when the sect is cornered

Long-term weaknesses:
- brittle public legitimacy
- greater risk of social collapse if exposure occurs
- more likely to create bitter, long-running enmity

## Specialization change rules

A sect may change specialization only when the existing system and historical evidence justify it.

Rules:

1. One specialization at a time.
2. Change is allowed only after a major evidence threshold is reached.
3. The old specialization must leave a visible imprint in memory, relationship history, and narrative history.
4. Switching specialization is not a reset; it is a reputational and identity pivot.
5. Change is not allowed if it bypasses impossible or contradictory state.

Recommended change conditions:

- a sect has repeatedly generated a majority of events in a different specialization direction
- a story chain has reproduced the new identity across at least two distinct arcs
- memory records reflect consistent patterns tied to the alternate specialization
- relationship patterns show meaningful and stable drift toward the new specialization

A change process should create a transition event or narrative log, but not a new gameplay loop. It should simply re-bias the same event and relationship generation logic.

## Upgrade tiers

Each specialization has tiers that refine the same behavior rather than creating a new subsystem.

### Tier 1: Founder

- specialization is emerging
- only mild tendencies are active
- narrative emphasis is subtle

### Tier 2: Established

- specialization produces clearer event patterns and relationship biases
- story chains begin to recur around the sect’s archetype
- chronicle language becomes more recognizable

### Tier 3: Renowned

- specialization becomes highly visible in events, memory, and narrative summaries
- rivalries, alliances, and long-term histories align with the specialization’s defining tendencies
- the sect’s identity is now a narrative force in the world

These tiers are not separate resources. They are derived from current event history, relationship drift, memory pattern, and story-chain continuity.

## Progression milestones

A specialization should progress through existing systems, not through a separate farm loop.

Suggested milestones:

- 10+ events of the specialization’s dominant type in a meaningful window
- 3 relationship outcomes in the specialization’s favored pattern
- 2 story-chain arcs that reinforce the specialization
- memory records that repeatedly narrate the specialization’s identity
- a chronicle summary that clearly signals the sect’s dominant identity

Milestones should be tracked by existing event and memory data, not by a new progress meter.

## Retention hooks

The specialization must persist through the existing state graph.

### Event retention
- every generated event should keep a specialization tag or weighted metadata field
- this allows later decision and chronicle logic to recognize the sect’s identity without new mechanics

### Relationship retention
- public tension, mentorship, rivalry, or secrecy patterns are stored as normal relationship state
- the specialization simply biases which patterns become more frequent

### Memory retention
- memory records should preserve the specialization identity of the originating sect in their event context
- long-held memories become stronger signals for future story chains

### Story chain retention
- specialization influence should reappear in follow-up chain selection and cadence
- repeated patterns become more likely to be recognized as the sect’s established style

### Chronicle retention
- rendering should differentiate tone and emphasis by specialization without altering event validity
- this is a presentation-only output layer and must never change simulation outcomes

## Implementation approach

### Phase 1: sect metadata
Add a `specialization_slug` and `specialization_tier` field to the sect profile or ORM model. This is not a new simulation loop; it is only identity metadata.

### Phase 2: bias event generation
Apply specialization-aware weighting at the point where events are selected or generated:

- event generation rules receive a small bias based on specialization
- the actual event still must be backed by canonical state and valid outcomes
- bias only changes likelihood and emphasis, not existence

### Phase 3: relationship and memory hooks
Use specialization to influence which relationship deltas and memory categories are more likely to be emphasized after major interactions.

Examples:
- martial: public duel and humiliation loops
- scholar: mentorship and knowledge-driven rivalry
- diplomatic: alliance and ceremony loops
- shadow: secrecy, betrayal, and covert retaliation loops
- balanced: stability and broad continuity loops

### Phase 4: story-chain weighting
Add specialization-specific weighting in the story-chain rule engine:

- which step kinds get stronger weights
- which follow-up schedules are preferred
- which negative or positive event types cluster more often

This should still be sourced from the existing story chain rule tables and memory/relationship pressure values.

### Phase 5: chronicle rendering
Adjust chronicle phrasing and emphasis rather than altering the underlying event stream:

- martial chronicles sound martial
- scholar chronicles sound reflective and archival
- diplomatic chronicles sound ceremonial and social
- shadow chronicles sound secretive and ominous
- balanced chronicles sound steady and resilient

This remains presentation-only and must not change event validity, rules, or state.

## Safety guardrails

- no new core mechanics
- no hidden or second economy
- no new resource loop
- no culture pack gameplay mutation
- no event validity changes for one specialization
- no direct AI decision-making authority over specialization outcomes
- all changes must be auditably tied back to existing event, relationship, memory, or chronicle systems

## Success criteria

The specialization system is successful when:

1. a sect has a clear identity without separate gameplay systems
2. the same event stream produces different flavor and pressure patterns by specialization
3. the system is visible in relationships, memory, story chains, and chronicles
4. no new loop or resource is required to feel the specialization
5. the underlying simulation remains deterministic and canonical

## Summary

Sect specialization is a transformation layer on top of the already-existing event, relationship, memory, story-chain, and chronicle architecture. It does not introduce a new mechanic; it makes the sect feel like a distinct historical pattern without breaking the deterministic engine.
