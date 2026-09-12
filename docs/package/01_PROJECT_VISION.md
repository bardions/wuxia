# Wuxia Project Vision

## Document Purpose

This document defines the business, product, and fantasy foundation for Wuxia.
It is written so a new engineer, designer, product manager, or autonomous coding agent can understand why the project exists, what success looks like, and which constraints are non-negotiable.

## Assumptions

- Wuxia is a live-service progression game with persistent player identity.
- The first commercial target is mobile-first with web admin and support tooling.
- AI is used only for narrative surfaces, not for gameplay authority.
- The world continues evolving while the player is offline.
- Every new feature must be evaluated for impact on Agents, Relationships, Memories, and Events.
- Wuxia is not a fitness app; real-world activity is only a progression catalyst.
- Wuxia is not a resource optimization simulator; resources matter only insofar as they change people, institutions, and stories.

## Vision

Chronicles of the Unknown is a living sect-simulation and historical storytelling game. The player shapes a sect that exists inside a world of other sects, rivalries, alliances, traditions, discoveries, and changing historical memory.

The core promise is not efficient accumulation or raw resource optimization. The core promise is that the player is shaping the history of a living sect and the realm around it.

Real-world activity exists to catalyze progression, not to define the product. Activity gives the player influence. Player decisions steer that influence. Agent simulation, relationships, memories, goals, events, story chains, gossip, discoveries, diplomacy, and chronicles turn that influence into sect history and realm-scale consequence.

The long-term fantasy is ownership through emergent history: the player should eventually feel that the sect belongs to them because of who rose, who failed, what schools formed, what traditions survived, what rivalries grew, and what discoveries changed the world.

## Product Truth

The primary retention question is:

- What happened today?

Not:

- How much did I gain?

The game should make the player feel the sect is alive and that their choices changed the emotional and political texture of the world.

## Core Product Philosophy

Players should return daily because they are curious about what happened in their sect.

Primary retention question:

- "What happened today?"

Not:

- "How much Momentum did I earn?"

Session fairness policy:

- players should always have meaningful actions and never hit a hard wait-to-play wall
- Momentum should increase options, not unlock permission to participate
- the ideal daily play envelope is 10 to 30 minutes, while longer sessions should provide deeper context rather than runaway power

Momentum matters, but only as one input into the next story-bearing state change.

## Golden Rule #1: Every important system must eventually become a story

Every important system should be legible in human terms, not just as numbers or data points.

If a system matters, it must eventually produce a story that the player can understand and feel.

### Relationship examples

Bad:

- Friendship = 75

Good:

- Mei Lin defended Li Shen during a sect dispute.

### Rivalry examples

Bad:

- Hostility = 52

Good:

- Chen Yu believes Li Shen received an unfair promotion.

### Tradition examples

Bad:

- Sword Tradition +5

Good:

- More disciples now seek instruction at the Sword Hall than any other institution.

This is the product rule that keeps Wuxia from becoming a raw management dashboard. The game should always be able to narrate why the sect changed and why it matters.

## Emergent Early-Game Progression & Identity Vision

A core pillar of the product vision is that **sect identity is never selected from a menu or character creation screen**:

1. **Zero Upfront Hall Selection**: The sect begins as a humble, unspecialized mortal compound without pre-built weapon or elemental halls.
2. **Founding Cast of 5**:
   - 1 Sect Master (Founder / Steward)
   - 1 Founding Elder (Experienced mentor with established techniques)
   - 3 Novice Disciples (Clean slates with latent martial, elemental, and discipline seeds)
3. **Emergence-Based Identity**:
   - The sect's identity is the historical record of what disciples practice, discover, and survive.
   - Affinities across 21 dimensions (**7 Weapons**, **8 Elements**, **6 Disciplines**) accumulate beneath the simulation via the **Hidden Sect DNA Engine**.
   - As thresholds are crossed ($100+$ points $+$ milestone achievements), specialized halls (e.g. *Sword Pavilion*, *Spear Sanctum*, *Crimson Flame Shrine*, *Spirit Beast Pavilion*) unlock dynamically through canonical `discovery` events.
4. **Natural Player Sentiment Goal**:
   - After several weeks of play, a player should proudly state: *"We became a Fire-Spear Sect"* or *"We became a Beast-Scholar Sect"*, knowing this identity was forged entirely by their daily steering and their disciples' emergent achievements.

Reference Master Specification:
- `docs/package/25_EARLY_GAME_EMERGENT_PROGRESSION_SPECIFICATION.md`

## The biggest product risk

The biggest product risk is not Azure, scaling, architecture, or AI. The biggest product risk is that players will perceive the game as a management dashboard instead of a living world.

If players see only resource totals and administration, the fantasy collapses. The product must keep emphasizing the story-bearing reality of the sect: who changed, what happened, why it mattered, and how the world reacted.

## Frontend product hierarchy

The UI should be structured around the question: "What happened today?"

The screen hierarchy should be:

1. Daily narrative summary
2. Chronicle / gossip / context
3. Agent details and relationships
4. Historical archive and sect identity
5. Numbers and management surfaces only as supporting context

The dashboard should not lead with repeated resource rows. It should lead with a readable summary of the day's major events.

Example:

- Li Shen discovered a new Sword Insight.
- Chen Yu's rivalry with him has intensified.
- Three disciples joined the Sword Hall.

Then the player should be able to click into a full chronicle view.

## What to build next

The next priority should not be PvP, diplomacy, or realm systems. Those are important later-stage additions, but the product must first prove that the game is emotionally legible in the daily loop.

### 1. Chronicle

The chronicle should be the premium surface for the player's daily return. It must feel like reading the sect's recent history, not like reading an admin log.

### 2. Gossip

Gossip is a high-value retention layer because it turns cold data into social drama and hearsay, which makes the world feel alive.

### 3. Agent pages

Players care more when they can understand individual people: their goals, rivalries, memories, and rise or fall. Agent pages create emotional attachment to the cast, not just the institution.

### 4. Historical archive

Historical depth creates attachment over time. A sect archive should feel like a living lineage book: who joined, what traditions formed, what institutions won influence, and how the sect changed over seasons and years.

Example:

- Year 1: Li Shen joined the sect.
- Year 2: The first Sword Hall was founded.
- Year 4: The Sword Tradition became dominant.

This creates a sense of legacy and continuity that is much stronger than a spreadsheet view of resource totals.

## Core Retention Loop

Activity + Player Decisions + Agent Simulation + Relationships + Memories + Goals + Events + Story Chains + Chronicles = Emotional Attachment

## Current State Snapshot (2026-09-07)

The current implementation now includes:

- deterministic daily simulation with canonical event persistence
- memory, relationship, and story-chain reinforcement in agent decision loops
- emergent sect evolution from repeated priorities with hidden affinity scoring
- canonical sect evolution discovery and drift events with replay-safe deterministic ids
- chronicle reveal timing anchored to canonical discovery events
- player-facing notification inbox for evolution discovery/drift with per-player read-state
- admin trend/comparison/dashboard metrics for sect evolution health

This means the project has moved from concept-only sect identity design into an implemented, test-covered, event-backed evolution system with observable player and operator surfaces.

Immediate closed-alpha gate:

- the highest remaining product risk is operational, not feature breadth
- simulation execution, run finalization, outbox processing, and chronicle completion are now implemented through a dedicated worker execution plane; the remaining gate is rollout proof and alert-threshold calibration in staging/production-like environments
- reference design: `docs/architecture/worker-execution-plane-closed-alpha.md`
- execution scope and stop-building boundary: `docs/package/18_CLOSED_ALPHA_EXECUTION_PLAN.md`

## Core Fantasy

"A living cultivation world that evolves while the player is away."

This fantasy depends on four pillars:

1. Autonomous agents with persistent personalities, goals, and histories.
2. Deterministic simulation that continues without direct player control.
3. Real-world activity that acts as a catalyst for influence rather than the primary game itself.
4. AI-generated chronicles and dialogue that explain what happened in human terms.

## Long-Term Goals

### Product Goals

- Build a durable daily-return game rooted in emotional attachment rather than step counting or pure optimization.
- Differentiate from standard idle RPGs by making agent behavior, sect politics, institutional evolution, and sect history the main progression surface.
- Support multiple parallel content loops: cultivation, infrastructure, diplomacy, expeditions, and rival sect conflict.
- Enable player simulations and sects to interact with other players' simulations and sects through diplomacy, trade, espionage, prestige contests, and rivalrous faction pressure.
- Establish a narrative system that can scale content variety without requiring hand-authored text for every event permutation.

### Technical Goals

- Keep all simulation logic deterministic, testable, and replayable.
- Use event sourcing so the game state can be audited, replayed, and narrated.
- Maintain clean architecture boundaries so AI features never leak into gameplay rules.
- Support future multi-region deployment and large sect populations without rewriting the core domain model.

### Commercial Goals

- Reach a viable MVP that proves retention, progression depth, and narrative differentiation.
- Build monetization around acceleration, customization, convenience, and prestige rather than pay-to-win combat control.
- Create systems that support expansions: territories, alliance wars, seasonal events, premium chronicles, and cosmetic identity layers.

## Target Audience

### Primary Audience

- Players who enjoy idle or asynchronous progression games.
- Fans of xianxia, wuxia, cultivation fantasy, and emergent simulation stories.
- Players who prefer strategic influence over twitch-based combat.
- Players who form attachment to casts, factions, and evolving institutions over long horizons.

### Secondary Audience

- Activity-adjacent players who like their daily movement to matter in a larger fantasy context.
- Strategy and management players who enjoy delegation, consequence, politics, and long-term identity shaping.
- Story-driven players who want readable chronicles and relationship drama rather than purely statistical outputs.

## Market Positioning

Wuxia sits between four overlapping markets:

- idle progression games
- management simulation games
- narrative live-service RPGs
- fitness-adjacent reward systems

It should be positioned as a premium-feeling narrative management simulation with cultivation flavor, not as a fitness tracker with cosmetic rewards and not as a spreadsheet-driven resource allocator.

## Core Differentiators

### 1. Autonomous Sect Simulation

The player guides a sect; they do not directly pilot every fight. Agents train, cooperate, betray, discover, and escalate conflicts based on simulation rules.

### 2. Real-World Activity To Strategic Resource

Walking, running, cycling, workouts, quests, and challenges generate Momentum. Momentum is not the destination. It is the bridge between player effort and the people, institutions, and events that make the sect feel alive.

### 3. Memory-Driven Narrative Depth

Agents retain memories, form opinions, and update relationships based on events. This makes the world feel historically grounded rather than randomly reactive.

### 4. AI As Narrative Layer, Not Rules Engine

Many products use AI to replace game systems. Wuxia uses AI only to translate structured simulation into chronicles, journals, and dialogue. This preserves balance, determinism, and testability.

### 5. Offline Continuity

The strongest retention hook is that meaningful sect activity happens while the player is away. Return sessions should feel like reading the next chapter of a living world.

### 6. Emergent Sect Identity

The sect should gradually become known for what the player repeatedly prioritizes. Identity is never chosen directly. It emerges naturally from disciples, elders, institutions, traditions, and event history.

Long-term progression model:

- Individual
- Insight
- Mastery
- Lineage
- School
- Tradition
- Sect Identity

What begins as personal excellence should only become sect identity if the player helps that knowledge spread and survive.

## Sect Philosophy

At start, players should choose only a soft tendency, not a permanent identity.

Examples:

- Balanced
- Martial-leaning
- Scholar-leaning
- Diplomatic-leaning

These are biases, not destiny. Player behavior must be able to reshape the sect completely over time.

## Commercial Strategy

### Monetization Principles

- no hard pay-to-win combat control
- no AI costs tied to every trivial action
- optimize for retention before monetization density
- keep free players in the same systemic world as paying players

### Recommended Revenue Streams

- premium sect cosmetics
- additional chronicle styles or archival formats
- quality-of-life automation layers
- premium expedition slots or research queues
- seasonal passes tied to rival sect campaigns
- prestige progression bundles that accelerate but do not replace simulation

### Cost Discipline

Because AI only serves story surfaces, narrative spend scales with the number of worthy chronicles rather than the full simulation workload. This is essential for commercial viability.

## Product Success Metrics

### Player Metrics

- D1, D7, D30 retention
- number of chronicle reads per day
- number of returning players who consume offline progress reports
- number of mastery discovery moments triggered by repeated sect priorities
- chronicle open rate after inactivity
- gossip interaction rate
- return rate following major discovery, rivalry, or promotion days

### Simulation Metrics

- daily active sects
- chronicle success rate
- Momentum generated
- Momentum spent
- events generated
- agent actions
- simulation failures
- AI cost per chronicle
- percentage of agents with active goals
- relationship transitions per day
- memory replay rates in decisions
- lineage, school, and tradition discovery frequency

### Business Metrics

- cost per active sect-day
- AI token cost per retained user
- conversion from active player to payer
- churn after narrative drought or progression stalls

## Product Scope Priorities

### MVP Must-Haves

- player activity ingestion
- Momentum economy
- sect, agent, building, and event core loops
- deterministic daily simulation
- daily chronicle output
- player-facing sect milestone notifications for major evolution discoveries or drift warnings
- player-facing daily curiosity loop centered on "what happened today?"

### Post-MVP Growth Areas

- rival sect strategy map
- territories and external resources
- wandering cultivators and recruitment arcs
- premium story formats and social sharing
- seasonal political campaigns

## Design Impact Checklist

Every future change should answer these questions:

### Agents

- Does this change create new agent goals, actions, or constraints?

### Relationships

- Does this change create new reasons for trust, rivalry, mentorship, or loyalty shifts?

### Memories

- Does this change create notable moments worth remembering or forgetting?

### Events

- Does this change create new event types, higher event volume, or new narrative surfaces?

## Summary

Wuxia should feel like a prestige sect-history simulator with cultivation flavor, asynchronous progression, and emergent narrative payoff. The business opportunity depends on making the daily return emotionally magnetic, making simulation history legible, and keeping the AI storytelling layer cheap, factual, and downstream from canonical state.