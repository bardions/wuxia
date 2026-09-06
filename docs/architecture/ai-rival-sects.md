# AI Rival Sects

## Goal

Model AI-controlled sects that pressure the player's sect through four deterministic interaction lanes:

- diplomacy
- trade
- espionage
- competition

These lanes create daily events, agent response hooks, and chronicle-worthy stories without using LLMs for decisions.

Post-alpha extension:

- the same interaction lanes should expand to player-owned sects as counterparties, not only AI-controlled rivals
- player-to-player rivalry must still resolve through canonical events, agents, and deterministic rules
- PvP should be treated as a sect-history generator rather than a disconnected combat ladder

## Database Models

### rival_sects

Stores the AI faction profile:

- identity and sect tier
- doctrine
- aggression, cunning, commerce, martial pressure
- Qi reserve
- preferred locale for stories and UI defaults

### inter_sect_relations

Stores one player-sect to rival-sect relationship:

- disposition
- relation and trust scores
- trade openness
- espionage pressure
- competition focus
- contact timestamps

### rival_sect_daily_events

Stores deterministic incidents produced by the daily simulation:

- diplomacy envoy
- trade exchange
- espionage probe
- competition challenge

This table is the direct source for story generation and agent task spawning.

## Agent Interactions

Each inter-sect event expands into one or more agent-scale interactions:

- diplomacy -> envoy mission
- trade -> trade escort and contract review
- espionage -> counter-intelligence sweep
- competition -> tournament duel or prestige challenge

The agent layer should consume these as structured tasks, not freeform text.

Post-alpha PvP-flavored examples:

- diplomacy -> contested treaty, mediation, or insulted envoy arc
- trade -> resource leverage, betrayal risk, or dependency pressure
- espionage -> theft, sabotage, exposure, retaliation, counter-intelligence sweep
- competition -> public duel, tournament bracket, prestige challenge, doctrinal humiliation

## Daily Event Generation

Daily rival-sect behavior is deterministic and score-based.

Inputs:

- rival sect traits
- current inter-sect relation
- player sect Qi health
- current simulation date

Outputs:

- zero to four rival-sect daily events

Generation rules:

- high trust and openness increase diplomacy and trade
- low trust plus high cunning increase espionage
- high martial pressure or competition focus increases public challenges

For player-owned counterparties after alpha:

- both sect histories contribute to the event generation context
- rivalry intensity should influence how likely interactions escalate into repeated chains
- the same pair of sects should be able to accumulate grudges, prestige swings, and public identity pressure over time

## Story Generation

Rival-sect stories should be generated as one compact inter-sect chronicle per pair per day.

Prompt rules:

- pass only ranked, compact event facts
- preserve named sects and event headlines exactly
- forbid invention of hidden victories or strategic outcomes
- support locale and style settings the same way as sect chronicles

Implementation surface:

- prompt builder: `build_rival_sect_chronicle_prompt`
- generator: `generate_rival_sect_chronicle`

## Operational Notes

- use `rival_sect_daily_events` as the durable audit surface
- treat story generation as retryable and non-blocking
- keep diplomacy and trade events lower severity by default than successful espionage or public competition crises

## Shared-World Direction

Post-alpha, replace the AI-only framing with a broader inter-sect interaction model:

- NPC sects remain one source of pressure
- player-owned sects become another source of pressure
- all such pressure is expressed through the same canonical event families
- culture and locale only affect presentation, not outcome logic