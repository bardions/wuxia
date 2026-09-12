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

## Emergent Early-Game Architecture

### 1. Founding Cast (5 Members)
The game begins with a fixed founding cast rather than generic population numbers:
- **1 Sect Master**: The founder/steward; high leadership and balanced cultivation (Foundation Stage).
- **1 Founding Elder**: The veteran mentor; provides baseline training bonuses and technique transmission (Foundation Stage).
- **3 Novice Disciples**: Clean slates with latent martial, elemental, and discipline seeds (Qi Condensation Stage).

### 2. The 21 Affinity Dimensions
Affinities accumulate across three distinct categories:
- **7 Weapon Affinities**: Sword, Spear, Bow, Blade (Saber), Hammer, Staff, Dagger.
- **8 Elemental Affinities**: Fire, Water, Earth, Wind, Lightning, Ice, Wood, Metal.
- **6 Discipline Affinities**: Beast, Scholar, Alchemy, Formation, Shadow, Spirit.

### 3. The 21 Unlockable Emergent Halls
No halls exist at start. Halls unlock dynamically through accumulated affinity points ($100+$ pts) and milestone breakthroughs:
- **Weapon Halls (7)**: Sword Pavilion, Spear Sanctum, Gale Archery Range, Tiger Blade Courtyard, Mountain Hammer Forge, White Cloud Cloister, Shadow Dagger Den.
- **Elemental Halls (8)**: Crimson Flame Shrine, Tide & Stream Sanctum, Iron Mountain Pillar, Gale Spire, Thunder Peak Altar, Frost Jade Pavilion, Verdant Grove, Refined Metal Bastion.
- **Special Discipline Halls (6)**: Spirit Beast Pavilion, Grand Scripture Archive, Nine Cauldron Chamber, Eight Trigram Array Hall, Nightfall Enclave, Soul Spring Sanctum.

### 4. Hidden Sect DNA Engine
Tracks player decisions, expedition outcomes, and disciple breakthroughs over time:
$$\Delta \text{Affinity}(k) = \text{BaseGain} \times (1 + \text{DiscipleLoyalty}) \times \text{DecisionMultiplier} \times \text{EventSeverity}$$
- *Decay*: $2.5\%$ daily decay if a dimension receives zero reinforcement over 7 consecutive days.
- *Opposition Pressure*: Gaining heavy Fire affinity exerts natural counter-pressure ($15\%$ ratio) on conflicting Water/Ice affinity unless balanced by dual-tradition cultivation.

### 5. Disciple Combat Model
Combat is deterministic and resolved via a 6-layer formulation:
$$\text{Power} = \text{RealmBase} \times \left(1 + \sum \frac{\text{Attr}_i}{100}\right) \times (1 + M_{\text{weapon}} + M_{\text{elem}}) \times (1 + T_{\text{trait}}) \times (1 + R_{\text{rel}}) \times (1 + \text{Roll})$$
- **Realm Base**: Mortal ($10$), Qi Condensation ($50$), Foundation ($200$), Core Formation ($800$), Nascent Soul ($3,200$).
- **Attributes**: Physique (damage/mitigation), Qi Spirit (elemental potency), Agility (initiative/evasion), Perception (crit/detection), Willpower (trauma resistance).
- **Relationship Morale**: Mentors/Friends provide $+10\text{--}15\%$ effectiveness and sacrifice protection; Grudges give $-10\%$ coordination but $+15\%$ competitive breakthrough chance.
- **Bounded PRNG Roll**: Deterministic seed variance within $[-0.05, +0.05]$.

### 6. Expedition Strategy: Split vs. Grouped Teams
- **Split Teams (2–3 Exploration Pairs)**: High discovery rate, $3\times$ wider territory coverage, more opportunity hooks, but higher risk of disciple injury and ambush.
- **Grouped Cohort (All 5 Together)**: Overwhelming combat power, high boss/ruin clearance rate, deep camaraderie bonding, but single-target geographic coverage.

### 7. Early-Game Pacing Curve
- **Days 1–7 (Foundation & Spark)**: Rapid individual breakthroughs (Mortal $\rightarrow$ Qi Condensation), initial affinity emergence, first hall discovery trigger.
- **Days 7–30 (Identity Discovery & Lineages)**: First Lineages form via Elder mentorship, 2–3 specialized halls constructed, composite identity declared (e.g. *Fire-Spear* or *Beast-Scholar*).
- **Days 30+ (Sect Tradition & Specialization)**: Renowned tradition recognition across the realm, rival sect diplomatic adaptation, legendary technique synthesis.

Reference Master Specification:
- `docs/package/25_EARLY_GAME_EMERGENT_PROGRESSION_SPECIFICATION.md`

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

The complete 26-tier cultivation ladder spanning Mortal to Supreme:

1. **Mortal** ($10$ base)
2. **Body Tempering** ($25$ base)
3. **Qi Gathering** ($40$ base)
4. **Qi Condensation** ($50$ base)
5. **Foundation Establishment** ($200$ base)
6. **Core Formation** ($800$ base)
7. **Golden Core** ($1,600$ base)
8. **Nascent Soul** ($3,200$ base)
9. **Soul Transformation** ($6,000$ base)
10. **Spirit Lord** ($12,000$ base)
11. **Void Walker** ($25,000$ base)
12. **Domain Master** ($50,000$ base)
13. **Heavenly Ascendant** ($100,000$ base)
14. **Saint** ($200,000$ base)
15. **Great Saint** ($400,000$ base)
16. **Dao Lord** ($800,000$ base)
17. **Dao King** ($1.6\text{M}$ base)
18. **Dao Emperor** ($3.5\text{M}$ base)
19. **True Immortal** ($7.5\text{M}$ base)
20. **Earth Immortal** ($15\text{M}$ base)
21. **Heavenly Immortal** ($30\text{M}$ base)
22. **Golden Immortal** ($60\text{M}$ base)
23. **Immortal King** ($120\text{M}$ base)
24. **Immortal Emperor** ($250\text{M}$ base)
25. **Celestial Sovereign** ($500\text{M}$ base)
26. **Eternal Sovereign** ($1\text{B}$ base)

### Prestige & Recruitment Dynamics
- **Prestige Sources**: Constructed Emergent Halls, School lineages, recognized traditions, historic discoveries, ruin exploration, tournament victories, alliance leadership, and sect age.
- **Cultivation Prestige Multiplier**: Breakthroughs scale by the actor's realm and status (Master $5.0\times$, Elder $3.0\times$, Disciple $1.0\text{--}1.5\times$, Legendary $10.0\times$).
- **Recruitment Tiers**:
    - *Unknown Sect* ($0\text{--}100$ Prestige): $3\text{--}8$ disciples capacity.
    - *Local Sect* ($101\text{--}500$ Prestige): $10\text{--}20$ disciples capacity.
    - *Established Sect* ($501\text{--}2,500$ Prestige): $20\text{--}40$ disciples capacity.
    - *Renowned Sect* ($2,501\text{--}10,000$ Prestige): $40\text{--}80$ disciples capacity.
    - *Legendary Sect* ($10,000+$ Prestige): $80\text{--}150+$ disciples capacity.
- **Recruit Potential & Talent Alignment**: Candidates possess potential ratings (Common, Promising, Talented, Exceptional, Legendary) and actively gravitate toward sects matching their affinity inclinations (Fire recruits to Fire sects, Beast talents to Beast sects).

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