# Game Design Document

## Purpose

This document defines the playable systems of Wuxia from the perspective of game design, product design, and system implementation.

## Assumptions

- The player is the founder or steward of a sect, not a direct combat avatar in most gameplay.
- Progression is asynchronous and daily-report oriented.
- Real-world activity is only a progression catalyst, not the core game.
- Simulation is deterministic.
- AI is only used to narrate outcomes.
- The primary retention question is "What happened today?"
- The game is not a fitness app and not a pure resource optimization simulator.

## High-Level Gameplay Loop

```mermaid
flowchart TD
    A[Activity Catalyst] --> B[Player Decisions]
    B --> C[Disciples Elders Schools Institutions]
    C --> D[Agent Simulation]
    D --> E[Relationships Memories Goals]
    E --> F[Events and Story Chains]
    F --> G[Chronicles Gossip Journals]
    G --> H[Daily Curiosity and Emotional Attachment]
    H --> B
```

## Core Loop

1. Player activity gives the player influence over the next day rather than serving as the product itself.
2. The player makes sect-shaping decisions: funding, promotions, teaching, intervention, mediation, restriction, or expansion.
3. Agents act autonomously based on goals, relationships, memories, skills, and institutional context.
4. The simulation generates social consequences, discoveries, and rival pressure.
5. Events and story chains preserve what happened as canonical history.
6. Chronicles, gossip, journals, and notifications explain the emotionally relevant consequences.
7. The player returns because they want to know what happened and what it means for the future of the sect.

## Retention Strategy

The product should retain players through curiosity, attachment, and continuity.

Primary retention trigger:

- uncertainty about the state of the sect cast, institutions, and traditions

Retention surfaces:

- daily chronicle
- gossip and rumors
- promotions and grievances
- tradition growth and institutional rivalry
- discovery moments in lineages, schools, and sect identity

## Secondary Loops

### Daily Curiosity Loop

- activity creates leverage
- player decisions shape the day
- simulation resolves social and institutional pressure
- chronicles and gossip reveal the outcome
- the player returns to respond

### Sect Loop

- build infrastructure
- recruit or promote agents
- handle crises and rival pressure
- convert organizational structure into stronger schools, traditions, and autonomous outcomes

### Narrative Loop

- events accumulate
- relationship and memory changes deepen context
- chronicles explain the consequences
- players form attachment to the sect’s internal cast

### Tradition Loop

- individual excellence produces insight and mastery
- teaching, mentorship, and promotion spread knowledge into lineages and schools
- institutions preserve or distort those schools
- traditions compete for sect-wide influence
- sect identity emerges from what survives historically

## Progression Systems

### Player Progression

- cultivation realm advancement
- authority level over sect policy
- strategic unlocks such as research, expeditions, diplomacy, and rival interventions
- stronger ability to decide what knowledge spreads, who receives backing, and which institutions survive

### Sect Progression

- sect tier growth
- territory control
- building network maturity
- prestige and reputation
- emergent masteries, lineages, schools, traditions, and eventual sect identity

## Sect Evolution

Sect evolution is a long-term identity layer built from repeated decisions, people, schools, and event history. It does not ask the player to pick a class or mastery at creation time. Instead, the simulation records what individuals achieve, what knowledge propagates, which institutions reinforce it, and what the sect repeatedly preserves.

Long-term mastery propagation model:

1. Individual
2. Insight
3. Mastery
4. Lineage
5. School
6. Tradition
7. Sect Identity

Individual-first rule:

- masteries begin with people, not menus
- the player decides whether personal excellence remains local or spreads through the sect
- sect identity is the result of preserved knowledge, not one-off talent

Core examples:

- training focus + repeated duel/challenge history -> Sword progression
- research focus + archive/promotion history -> Scholar progression
- expedition focus + survival/wild success history -> Beast progression
- destructive breakthrough and forge/ritual history -> Fire progression
- sabotage, betrayal, and covert power pressure -> Shadow progression

Design rule:

- the sect should never be locked into a single mastery path by a one-time choice
- repeated priorities should build hidden affinity over time
- discovery should be reversible in practice if the player changes behavior
- the mastery reveal should feel like a consequence of history, not a menu selection

Sect evolution should influence:

- event framing
- skill development emphasis
- relationship pressure
- memory importance
- chronicle wording
- gossip topics and faction tension

## Competing Traditions

Traditions should compete for influence.

Examples:

- Sword Hall wants funding.
- Beast Pavilion wants funding.
- Library scholars want patronage.

The player should not be able to satisfy every faction fully. That tension is productive because it creates rivalries, resentment, promotions, breakthroughs, and institutional stories.

Current implementation boundary:

- sect evolution does not directly replace sect specialization
- sect evolution does not directly grant or overwrite agent skills
- instead, specialization, skill progression, and sect evolution remain adjacent deterministic systems that can share evidence and bias one another

### Agent Progression

- cultivation stage
- skill mastery
- social standing within the sect
- loyalty, trust, rivalry, and trauma history

## Cultivation Realms

Initial cultivation realms:

1. Momentum Condensation
2. Foundation
3. Core Formation
4. Nascent Soul
5. Void Refinement
6. Body Integration
7. Mahayana

### Realm Design Principles

- each realm should unlock systemic capabilities, not only numeric bonuses
- higher realms should influence prestige, leadership eligibility, expedition range, and rival attention
- realm changes should create meaningful Events and often Memories for nearby agents

## Sect Systems

### Sect Roles

- disciples: high growth, volatile relationships, core population
- elders: stabilizers, mentors, political centers of gravity
- guards: defense and counter-espionage specialists
- wandering cultivators: temporary opportunities or threats
- rival sect envoys: catalysts for diplomacy, trade, espionage, and competition

### Sect Resources

- Momentum
- reputation
- knowledge
- supplies
- territory influence

### Sect Policy Surfaces

- Momentum allocation strategy
- promotion and recruitment policy
- tolerance for risk, betrayal, and rivalry
- diplomatic stance toward rival sects

## Buildings

Core building set:

- Training Hall
- Meditation Chamber
- Library
- Forge
- Garden
- Treasury

### Building Roles

- Training Hall: skill training and sparring outcomes
- Meditation Chamber: cultivation efficiency and calm-state bonuses
- Library: research, doctrine, and knowledge events
- Forge: equipment and expedition support
- Garden: passive recovery and alchemical inputs
- Treasury: Momentum storage resilience and trade leverage

### Building Design Rule

Buildings should alter simulation conditions, not just give flat income. They should affect what agents perceive, which actions are likely, and which Events become possible.

## Disciples

Each disciple has:

- personality traits
- cultivation stage
- goals
- skills
- relationships
- memories
- loyalty to the sect

Disciples are the core drivers of emergent drama. Two high-potential disciples with opposite temperaments should produce different event chains than two identical statistical units.

## Rival Sects

Rival sects create external pressure and long-range progression targets.

Interaction lanes:

- diplomacy
- trade
- espionage
- competition

Each lane should affect:

- Agents: envoy, escort, defense, duel, and investigation tasks
- Relationships: trust shifts, grudges, alliances, betrayals
- Memories: humiliations, victories, warnings, vows
- Events: inter-sect incidents, public challenges, trade openings, infiltration reports

## Events

Core event categories:

- training
- exploration
- breakthrough
- conflict
- promotion
- alliance
- betrayal
- discovery
- diplomacy
- trade
- espionage
- competition

Events are the bridge between simulation and narrative.

## Daily Reports

Daily reports are the player’s primary “return session” interface.

The first product question they should answer is:

- What happened today?

A daily report should include:

- key agent actions
- major relationship changes
- important new memories
- sect incidents and rival activity
- tradition growth or decline
- lineage, school, or institutional change
- gossip-worthy tensions and promotion pressure
- player-facing recommended interventions
- player-facing notifications for major sect evolution discoveries and drift warnings

Momentum should appear as context, not as the emotional headline.

## Player Decision Model

The player should make higher-order choices, such as:

- where Momentum goes
- which buildings to prioritize
- which agents to mentor, isolate, or elevate
- whether to appease or antagonize rival sects
- whether to push growth, security, or research
- whether to share or restrict knowledge
- whether to fund one tradition over another
- whether to mediate or exploit faction rivalry

The player should not manually select every target or every combat move.

## Gossip System

Gossip should be a core player-facing feature because it surfaces social motion before it becomes formal history.

Gossip should:

- expose hidden tensions
- explain promotion pressure
- reveal resentment between schools or halls
- increase curiosity before the player opens the full chronicle

## Example Day

1. Player activity gives the sect room to act.
2. The player funds the Sword Hall, promotes one disciple, and delays Beast Pavilion requests.
3. An elder backs one school while another faction grows resentful.
4. A diligent disciple’s personal sword insight begins spreading to students.
5. A rival envoy arrives while gossip swirls that Li Shen deserves promotion.
6. Beast Pavilion members resent recent favoritism and a subtle rivalry escalates.
7. The day ends with a chronicle explaining both the institutional shift and the emotional consequences.

## Simulation Overview Diagram

```mermaid
stateDiagram-v2
    [*] --> ActivityIngested
    ActivityIngested --> MomentumGenerated
    MomentumGenerated --> MomentumAllocated
    MomentumAllocated --> AgentActions
    AgentActions --> EventsRecorded
    EventsRecorded --> StoryGenerated
    StoryGenerated --> AwaitPlayerReturn
    AwaitPlayerReturn --> ActivityIngested
```

## Design Risks

- too little visible drama makes offline progression feel sterile
- too much randomness undermines player strategy
- too much AI text with too little systemic difference becomes repetitive
- too much economy framing can bury the emotional core of the product

## Design Success Criteria

- the player can explain why the sect changed while they were away
- the player returns primarily for chronicle, gossip, and social consequence curiosity
- agents feel distinct over time
- relationships and memories visibly alter outcomes
- events feel like consequences, not disconnected logs