# Game Design Document

## Purpose

This document defines the playable systems of Wuxia from the perspective of game design, product design, and system implementation.

## Assumptions

- The player is the founder or steward of a sect, not a direct combat avatar in most gameplay.
- Progression is asynchronous and daily-report oriented.
- Real-world activity is one of several inputs into Momentum generation.
- Simulation is deterministic.
- AI is only used to narrate outcomes.

## High-Level Gameplay Loop

```mermaid
flowchart TD
    A[Player Activity<br/>walking running cycling workouts quests] --> B[Momentum Generation]
    B --> C[Momentum Allocation]
    C --> D[Player Cultivation]
    C --> E[Disciples and Elders]
    C --> F[Buildings and Research]
    C --> G[Expeditions and Defense]
    E --> H[Agent Simulation]
    F --> H
    G --> H
    H --> I[Events]
    I --> J[Chronicles Journals Dialogue]
    J --> K[Player Returns and Reinvests]
    K --> C
```

## Core Loop

1. Player performs real-world or in-game activities.
2. Activities are normalized into Momentum and related progression resources.
3. The player allocates Momentum among strategic sinks.
4. Agents act autonomously based on personalities, goals, skills, memories, and relationships.
5. The simulation generates events.
6. Events update world state and produce narrative outputs.
7. The player returns to review, respond, and steer the next cycle.

## Secondary Loops

### Cultivation Loop

- generate Momentum
- invest in cultivation
- unlock higher realms
- gain strategic bonuses and authority

### Sect Loop

- build infrastructure
- recruit or promote agents
- handle crises and rival pressure
- convert organizational stability into stronger autonomous outcomes

### Narrative Loop

- events accumulate
- relationship and memory changes deepen context
- chronicles explain the consequences
- players form attachment to the sect’s internal cast

## Progression Systems

### Player Progression

- cultivation realm advancement
- authority level over sect policy
- strategic unlocks such as research, expeditions, diplomacy, and rival interventions

### Sect Progression

- sect tier growth
- territory control
- building network maturity
- prestige and reputation
- emergent masteries from repeated priorities

## Sect Evolution

Sect evolution is a long-term mastery layer built from repeated decisions. It does not ask the player to pick a class or mastery at creation time. Instead, the simulation records what the sect repeatedly emphasizes and gradually reveals the resulting identity.

Core examples:

- training focus -> Sword Mastery
- research focus -> Rune Mastery
- expedition focus -> Beast Mastery
- elemental research -> Fire Mastery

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

A daily report should include:

- Momentum generated and allocated
- key agent actions
- major relationship changes
- important new memories
- sect incidents and rival activity
- player-facing recommended interventions
- player-facing notifications for major sect evolution discoveries and drift warnings

## Player Decision Model

The player should make higher-order choices, such as:

- where Momentum goes
- which buildings to prioritize
- which agents to mentor, isolate, or elevate
- whether to appease or antagonize rival sects
- whether to push growth, security, or research

The player should not manually select every target or every combat move.

## Example Day

1. Player walks 8,000 steps and completes a quest.
2. Momentum enters the sect economy.
3. The player spends Momentum on the Training Hall and disciple cultivation.
4. A diligent disciple trains Iron Palm.
5. A rival envoy arrives with a trade offer.
6. A jealous guard investigates possible espionage.
7. The day ends with a chronicle summarizing both opportunity and tension.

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
- too many sinks for Momentum can obscure meaningful choice

## Design Success Criteria

- the player can explain why the sect changed while they were away
- agents feel distinct over time
- relationships and memories visibly alter outcomes
- events feel like consequences, not disconnected logs