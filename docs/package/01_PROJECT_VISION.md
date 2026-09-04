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

## Vision

Wuxia is an AI-powered cultivation sect simulator where the player does not micromanage combat or issue every command. Instead, the player shapes a living organization of autonomous disciples, elders, guards, and rivals. The core promise is that the world remains active, reactive, and narratively rich even when the player is away.

The player generates progress through real-world and in-game activity, converts that effort into Momentum, and directs that Momentum into long-term sect growth. The result is a hybrid fantasy: part idle strategy, part simulation RPG, part story engine.

## Current State Snapshot (2026-09-04)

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
- simulation execution, run finalization, outbox processing, and chronicle completion must run through a dedicated worker execution plane before opening closed alpha
- reference design: `docs/architecture/worker-execution-plane-closed-alpha.md`
- execution scope and stop-building boundary: `docs/package/18_CLOSED_ALPHA_EXECUTION_PLAN.md`

## Core Fantasy

"A living cultivation world that evolves while the player is away."

This fantasy depends on four pillars:

1. Autonomous agents with persistent personalities, goals, and histories.
2. Deterministic simulation that continues without direct player control.
3. Meaningful real-world activity conversion into in-game power.
4. AI-generated chronicles and dialogue that explain what happened in human terms.

## Long-Term Goals

### Product Goals

- Build a durable progression game that rewards long-term retention rather than short session intensity.
- Differentiate from standard idle RPGs by making agent behavior and sect politics the main progression surface.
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

### Secondary Audience

- Habit trackers and quantified-self users attracted by walking, running, cycling, and workout conversion into progress.
- Strategy and management players who enjoy system interactions, delegation, and optimization.
- Story-driven players who want readable chronicles and relationship drama rather than purely statistical outputs.

## Market Positioning

Wuxia sits between four overlapping markets:

- idle progression games
- management simulation games
- narrative live-service RPGs
- fitness-adjacent reward systems

It should be positioned as a premium-feeling strategy simulation with narrative depth rather than a lightweight step counter with cosmetic rewards.

## Core Differentiators

### 1. Autonomous Sect Simulation

The player guides a sect; they do not directly pilot every fight. Agents train, cooperate, betray, discover, and escalate conflicts based on simulation rules.

### 2. Real-World Activity To Strategic Resource

Walking, running, cycling, workouts, quests, and challenges generate Momentum. Momentum becomes the bridge between player effort and the simulation economy.

### 3. Memory-Driven Narrative Depth

Agents retain memories, form opinions, and update relationships based on events. This makes the world feel historically grounded rather than randomly reactive.

### 4. AI As Narrative Layer, Not Rules Engine

Many products use AI to replace game systems. Wuxia uses AI only to translate structured simulation into chronicles, journals, and dialogue. This preserves balance, determinism, and testability.

### 5. Offline Continuity

The strongest retention hook is that meaningful sect activity happens while the player is away. Return sessions should feel like reading the next chapter of a living world.

### 6. Emergent Sect Identity

The sect should gradually become known for what the player repeatedly prioritizes. Repeated training, research, expedition, or elemental choices should reveal emergent masteries over time instead of forcing a manual class or mastery selection.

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
- average Momentum generated per active player
- number of chronicle reads per day
- number of returning players who consume offline progress reports
- number of mastery discovery moments triggered by repeated sect priorities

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

Wuxia should feel like a prestige simulation product with cultivation flavor, asynchronous progression, and emergent narrative payoff. The business opportunity depends on keeping the deterministic simulation deep enough to retain players and the AI storytelling cheap enough to scale.