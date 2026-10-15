# World Interaction System

## Purpose

This document defines the long-term shared-world interaction layer for Chronicles of the Unknown after closed alpha.

The goal is to let player-owned sects interact with one another through the same deterministic systems that already govern NPC pressure:

- diplomacy
- trade
- espionage
- prestige competition
- PvP-flavored sect conflict

This is not a separate multiplayer mode. It is an expansion of the sect-history simulator into a shared social world.

Historical places and their discoveries use the event-first design in `historical-sites-discoveries-and-expeditions.md`. Shared-world rivalry may alter access, stewardship, or interpretation only through canonical events; it cannot cause an expedition to spawn a site or let narrative prose establish site history.

## Product Role

World interaction exists to deepen emotional attachment and long-term retention.

Players should return not only to ask what happened inside their sect, but also:

- who challenged us
- who betrayed us
- which rival sect copied or crushed our school
- which tradition gained public recognition
- which feud is now escalating into a wider sect conflict

## Core Rules

1. Shared-world interaction must remain canonical-event driven.
2. PvP must be expressed through sect and agent systems, not through a disconnected arcade combat loop.
3. Every inter-player interaction should create consequences for:
   - agents
   - relationships
   - memories
   - goals
   - events
   - story chains
   - chronicles
4. Culture packs may alter presentation, titles, ritual language, and chronicle tone only.
5. Cultivation levels must use shared canonical progression ids beneath presentation aliases.

## Interaction Lanes

### Diplomacy

Examples:
- envoy missions
- tribute exchanges
- insulted emissaries
- defensive pacts
- mediation of inter-sect disputes

### Trade

Examples:
- resource exchange
- dependency pressure
- opportunistic embargo
- market reputation shifts

### Espionage

Examples:
- infiltration
- sabotage
- information theft
- public exposure
- retaliatory investigation

### Prestige Competition

Examples:
- tournament duels
- doctrinal debate
- school-versus-school demonstrations
- public humiliation or recognition

### PvP-Flavored Conflict

Examples:
- sect challenge chains
- agent duels with political consequences
- targeted raids or reprisals
- retaliation driven by prior event history

## Event Model Direction

Inter-player interaction should use the same canonical families already familiar to the simulation:

- `diplomacy`
- `trade`
- `espionage`
- `competition`
- `conflict`
- `discovery`

Event context should identify:
- source sect
- target sect
- counterparty kind (`npc` or `player`)
- stakes (`prestige`, `trade`, `tradition_recognition`, `territory`, etc.)
- supporting agents
- relevant mastery or tradition pressure

## Sect Evolution Interaction

World interaction should reinforce sect evolution rather than bypass it.

Examples:
- repeated player-versus-player duels reinforce Sword or Fire traditions
- covert feuds reinforce Shadow traditions
- successful diplomacy reinforces Scholar or Diplomatic traditions
- public victories can make a composite identity legible to outsiders
- public defeats can trigger identity drift, institutional shame, or faction conflict

## Chronicle and Gossip Role

Chronicles remain the primary daily destination.

For shared-world interaction they should explain:
- what happened between sects
- why it mattered
- who inside the sect gained or lost standing
- what tradition or school was strengthened or embarrassed

Gossip should surface earlier and lower-certainty signals such as:
- resentment over recent duel selections
- accusations of favoritism
- rumors of espionage
- institutional rivalry over who caused the confrontation

## Retention Role

Shared-world interaction should increase retention by making the sect feel socially situated in a larger world.

Retention questions after alpha:
- what happened today?
- what happened between us and them?
- who is becoming our true rival?
- which school or tradition now defines our public reputation?

## Rollout Direction

### Beta 1

- player-to-player diplomacy and trade
- low-stakes prestige contests
- gossip surfaces for inter-sect tension
- diplomatic treaties (Non-Aggression Pacts, Trade Agreements, Research Unions, Defensive Alliances) with breach penalties and regional landmark influence mapping

Prestige contest consequence rule:

- public recognition and rival pressure remain canonical inputs
- competition events expose a bounded prestige multiplier from 1.0x to 1.5x
- recruitment reach is projected as `local`, `regional`, or `renowned`
- the projection is read-side and deterministic; it does not create a separate resource or manual faction choice

### Beta 2

- espionage and retaliation chains
- public duels and prestige rivalry
- tradition recognition pressure from other sects

Retaliation escalation rule:

- a negative relation score plus sustained espionage or public challenge pressure can trigger a deterministic `retaliation` event
- retaliation is a counter-intelligence and public-response layer, not a separate combat system
- the event should degrade trust, raise scrutiny, and spawn agent counter-intelligence tasks without inventing hidden state

Public feud escalation rule:

- sustained hostile relation pressure plus high espionage or competition focus can trigger a deterministic `feud` event
- the feud is a public, sect-level rivalry escalation rather than a detached PvP ladder
- the event should intensify public honor stakes, relationship drift, and future challenge chains while keeping all consequences anchored to canonical sect history

Feud resolution model & emission path:

- a feud resolves via a deterministic function that consumes `player_recognition`, `rival_recognition`, `relation_score`, `espionage_pressure`, `competition_focus`, `event_severity`, and relative sect tier
- outcomes are `public_win`, `public_loss`, `truce`, or `long_feud`
- a `public_win` grants positive prestige gain, raises the sect's public recognition delta, and increases the chance that elders and disciples improve via mission-based progression checks
- a `public_loss` reduces prestige but preserves the story hook for retaliation and future revenge arcs rather than deleting the rival sect or creating an arcade kill state
- the result emits a payload including `public_recognition_delta`, `pressure_index`, `mission_progression`, and `recruit_tier`
- the `recruit_tier` is projected from the same prestige model used in contests so new disciples begin with stronger status when the sect has proven itself publicly
- the resolution is materialized through `RivalSectService.resolve_and_emit_feud`, creating a canonical `EventORM` (`EventType.CONFLICT` with `system="rival_sect_feud"`), participant links, a `RivalSectDailyEventORM`, and an `EventOutboxORM` entry (`kind="rivalry.feud_resolved"`)
- the chronicle pipeline consumes this canonical event, prioritizing it with a dedicated narrative weight bonus, rendering the public resolution into the daily chronicle, and generating reflective agent journal entries (celebration, shame, or vigilance)

Sect conflict escalation rule:

- when a feud remains severe under sustained hostile pressure, a deterministic `conflict` event can trigger as the wider sect-level institutional rupture
- the conflict is a canonical escalation layer, not a detached duel arena or manual combat mode
- its purpose is to raise public tension, structure retaliation, and supply future narratives without inventing a parallel economy or separate gameplay system

### Beta 3

- broader PvP-flavored sect conflict
- institutional feuds across multiple schools or traditions
- long-running rival chronicles and shared-world retention arcs
