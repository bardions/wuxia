# Skill System

## Purpose

This document defines skill progression, XP, modifiers, mutations, and the initial skill set for Wuxia.

## Assumptions

- Skills are deterministic progression systems.
- Skills belong to agents, not directly to players.
- Skills influence agent decisions and event generation.
- Skill mutations provide specialization and narrative differentiation.
- Sect evolution sits above skills: repeated sect priorities can reveal masteries such as Sword, Beast, Fire, Scholar, or Shadow traditions without requiring manual selection.

## Skill Categories

- combat
- crafting
- spiritual
- social
- knowledge

## Skill Progression

Each learned skill has:

- level
- XP
- acquired timestamp
- base modifiers
- unlocked mutations

### XP Progression

Suggested cumulative XP curve:

$$
XP(level) = \sum_{n=1}^{level-1} base\_xp \times n^{curve\_factor}
$$

Default tuning:

- `base_xp = 100`
- `curve_factor = 1.35`

## Skill Effects

Skills alter:

- action eligibility
- action quality
- event severity or quality
- social standing for specialist roles

## Initial Skills

### Iron Palm

- Category: combat
- Fantasy: forceful palm-striking art
- Base Modifier: combat power
- Typical Users: aggressive disciples, martial elders

Mutations:

- Crushing Palm: armor penetration
- Burning Palm: damage over time pressure

### Wind Step

- Category: spiritual
- Fantasy: agility and repositioning art
- Base Modifier: move speed
- Typical Users: scouts, envoys, duel specialists

Mutations:

- Phantom Step: evasion chance
- Sky Stride: burst mobility

### Stone Body

- Category: combat
- Fantasy: body-tempering defense art
- Base Modifier: resilience
- Typical Users: guards, front-line protectors

Mutations:

- Jade Skin: damage reduction
- Mountain Core: pressure resistance

## Mutation Rules

Mutations unlock through:

- level reached
- event chain
- relationship state

This ensures that not all growth is grind-only. Social context and historical events matter.

## Example Progression

1. Disciple Lin trains Iron Palm daily.
2. XP reaches the threshold for level 5.
3. Crushing Palm unlocks.
4. Future training and conflict Events reflect the new specialization.

## Individual-First Mastery Design

Sect identity must begin with people.

Example:

- Li Shen
- Minor Sword Insight
- Sword Adept
- Sword Master
- Sword Dao Enlightenment

This is still personal progression. It only becomes sect progression if the player and simulation allow the knowledge to spread.

## Sect Evolution Link

Skills are still learned per agent, but repeated skill use across the sect can contribute to a larger mastery pattern.

Long-term propagation model:

- person
- students
- lineage
- school
- sect institution
- tradition
- sect identity

Examples:

- repeated sword-linked skills and teaching -> Sword Lineage and later Sword Tradition
- repeated archive and doctrine skills -> Scholar School and later Scholar Tradition
- repeated beast-tracking expedition skills -> Beast School and later Beast Tradition
- repeated fire-linked elemental skills -> Fire Tradition if institutions keep reinforcing it

This does not replace agent skills. It gives the sect a readable long-term identity built from aggregate behavior.

Implementation decision:

- skill progression remains an agent-owned progression system
- sect evolution can bias which skills matter most narratively or strategically, but it does not directly grant learned skills or mutate skill levels
- sect specialization remains a separate identity lens and should not be collapsed into the skill or sect evolution system

## Data Model

```sql
CREATE TABLE skills (
    id UUID PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    category skill_category NOT NULL,
    description TEXT,
    max_level INT NOT NULL
);

CREATE TABLE agent_skills (
    id UUID PRIMARY KEY,
    agent_id UUID NOT NULL,
    skill_id UUID NOT NULL,
    level INT NOT NULL,
    xp INT NOT NULL,
    acquired_at TIMESTAMPTZ NOT NULL
);
```

## Skill Modifier Model

Base modifiers and mutation modifiers should support:

- additive scaling
- multiplicative scaling
- event-specific unlock logic

## Relationship To Core Domains

### Agents

- skills affect which actions an agent can perform well

### Relationships

- mentorship and rivalry can accelerate or redirect skill growth

### Memories

- breakthrough or humiliation moments around skills should become memorable

### Events

- training, sparring, and conflict events should carry skill context

## Example Effects By System

| Skill | Agent Impact | Relationship Impact | Memory Impact | Event Impact |
|---|---|---|---|---|
| Iron Palm | stronger combat bias | rivalries escalate through duels | remembered victories | harsher conflict events |
| Wind Step | exploration and envoy utility | trusted companion scouting pairs | escape and pursuit memories | more movement-rich events |
| Stone Body | protective behavior | reinforces guard loyalty | survival trauma and rescue memories | defense and siege resilience events |

## Tuning Guidance

- keep skill count small early
- let mutations create identity, not only raw power
- prefer readable progression over opaque combinatorics