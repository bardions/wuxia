# Momentum, Session, and Retention Vision Update

## Purpose

This document evolves the product vision for the next roadmap window with one strict rule:

- the game must remain story-first and simulation-first
- Momentum must support play, not gate play

### Product-fit clarification

Momentum is never the primary reason to return. The first session and Founding Era hide resource
optimization behind a human story. Players first understand what happened, who changed, and what
response is available. Momentum becomes supporting context only when the story presents a
meaningful allocation choice.

Primary question remains:

- What happened today?

## 1. Vision Update Summary

Chronicles of the Unknown should support three equally valid session patterns while preserving fairness.

- casual players complete a satisfying daily story loop in 5 to 15 minutes
- average players complete the ideal loop in 20 to 30 minutes
- highly engaged players spend 30 to 90 minutes gaining understanding, influence options, and social context, not overwhelming power

The design target is no-wait play:

- players always have meaningful actions
- steps add optional leverage and flexibility
- no hard energy lockouts

## 2. Momentum Review

### Current strengths

- clear catalyst resource that links activity and play
- deterministic accounting that fits event sourcing and replay safety
- supports decision prioritization

### Current weaknesses

- risk of being perceived as an energy gate if sinks become mandatory
- risk of casual frustration if daily opportunity breadth scales too aggressively with activity
- risk of optimization pressure replacing narrative curiosity

### Retention impact

- positive when Momentum creates interesting tradeoffs and story consequences
- negative when Momentum is experienced as permission to play

### Fairness impact

- fair if Momentum increases options, not mandatory power
- unfair if progression speed is tightly coupled to steps and long sessions

## 3. Momentum 2.0 Design

### Design principles

- optional, rewarding, meaningful
- never a stamina wall
- no exclusive core-content lock behind steps

### Generation

Momentum sources:

- base daily grant from login and simulation continuity
- decision completion bonuses
- optional activity-derived contribution
- social and narrative participation bonuses

Design rule:

- every player receives enough baseline Momentum for a complete daily loop without walking

### Storage

- active pool: used for daily and weekly decisions
- reserve pool: protected buffer against bad streaks
- overflow conversion: excess activity Momentum converts to soft-value currencies such as archive tokens, rumor credits, or expedition prep credits

### Spending

- daily decisions and interventions
- weekly initiatives such as expeditions and diplomacy projects
- optional acceleration of parallel projects with diminishing returns

### Soft caps and diminishing returns

- activity-derived Momentum uses a daily soft cap curve
- after cap, conversion shifts from direct Momentum to side-value tokens
- side-value improves flexibility and information depth, not raw combat or permanent power

### Bonuses

- streak bonus for opening chronicle and resolving at least one decision
- social bonus for reading rival updates, envoy responses, or tournament recaps
- archive bonus for reviewing historical continuity

### Anti-cheat and trust

- source trust scoring for imported activity
- duplicate and overlap suppression
- anomaly flags and delayed settlement for suspicious spikes
- server-authoritative reconciliation

## 4. Example Day by Player Type

### Casual player, 5 to 15 minutes

- reads chronicle
- reviews key notifications
- resolves 2 to 4 impactful decisions
- spends baseline Momentum and one optional small bonus
- leaves with clear understanding of what changed

Outcome:

- satisfied daily progression with no wait and no step requirement

### Average player, 20 to 30 minutes

- full chronicle review plus gossip
- resolves 4 to 8 decisions
- adjusts one weekly project such as expedition prep or diplomacy initiative
- uses baseline plus moderate optional Momentum

Outcome:

- strongest target loop with meaningful strategy and visible identity shaping

### Highly engaged player, 30 to 90 minutes

- deep archive and rival analysis
- optimizes sequencing of decisions and weekly initiatives
- spends high optional Momentum and side-value tokens
- unlocks better foresight and flexibility, not dominant permanent power

Outcome:

- higher understanding and opportunity surface, balanced long-term parity

## 5. Progression Horizons and Pacing

### Horizon 1: Daily progression

- chronicles, gossip, relationship updates, notifications, decisions
- guaranteed complete loop with baseline Momentum

Player message:

- I understand what happened today

### Horizon 2: Weekly progression

- expeditions, schools, tournaments, research, diplomacy initiatives
- progress through repeated daily participation and strategic sequencing

Player message:

- my sect is becoming something

### Horizon 3: Legacy progression

- traditions, lineages, rivalries, alliances, influence, reputation
- event-driven memory and archive reinforcement over weeks to months

Player message:

- this is my sect history

## 6. No-Wait Design Improvements

Current friction to avoid:

- hard timer dependency for core engagement
- single-path daily spending that runs out too early
- mandatory activity to remain competitive

No-wait also means no mandatory wait for the first emotional consequence. Founding Era training,
missions, discoveries, and chronicle updates resolve immediately or within a short first-session
window. Longer return windows attach to reserved canonical events and are expressed as in-world
expectations, never as resource locks or queue mechanics.

Improvements:

- always-on micro actions: gossip triage, relationship nudges, archive annotation, envoy replies
- asynchronous queues where additional actions can be prepared without instant resolution
- optional side-value token sinks that keep long sessions meaningful

No-wait rule:

- there is always more to explore, but not more mandatory power to grind

## 7. Casual vs Active Balance Model

Casual players should retain access to:

- main story loop
- key systems and events
- major identity progression over time

Active players should gain:

- better planning depth
- more optional initiatives in parallel
- richer social and historical awareness

Active players should not gain:

- irreversible runaway power
- exclusive permanent dominance paths

Balancing levers:

- soft caps on direct Momentum gain from activity
- diminishing direct returns with overflow conversion
- delayed and noisy information compressed for casuals into high-signal summaries

## 8. Retention Driver Ranking

### D1 priority ranking

1. chronicles
2. relationships
3. gossip
4. discoveries
5. notifications

### D7 priority ranking

1. chronicles
2. rivalries
3. discoveries
4. relationships
5. traditions
6. gossip

### D30 priority ranking

1. traditions
2. rivalries
3. discoveries
4. tournaments
5. diplomacy
6. alliances
7. chronicles

### D90 priority ranking

1. traditions
2. diplomacy
3. alliances
4. realm events
5. rivalries
6. tournaments
7. historical archive continuity

Interpretation:

- chronicles win acquisition and habit formation
- identity, rivalry, and diplomacy win long-horizon retention

## 9. Implementation Guidance

### Backend

- keep FastAPI plus SQLAlchemy async plus PostgreSQL
- add Momentum 2.0 accounting fields through forward-only migrations
- preserve event-sourced auditability for generation, conversion, and spend
- add anti-cheat review flags and settlement status for activity imports
- extend operational metrics for baseline-completion rate by cohort

### Frontend

- keep chronicle-first home surface
- add session-size presets with smart recommendation cards
- show baseline daily completion progress independent of steps
- show optional activity bonus and overflow conversion transparently
- provide high-signal summaries for casual sessions and deep-drill views for engaged sessions

### LiveOps

- monitor cohort parity: casual completion rate versus active completion rate
- monitor no-wait KPI: percent sessions with at least one meaningful available action after primary spend
- tune soft caps and overflow conversion ratios weekly during alpha and open alpha

## 10. Success Criteria

- players enjoy meaningful daily play in 10 to 30 minutes without punishment
- highly engaged sessions of 30 to 90 minutes improve understanding and strategic flexibility without breaking balance
- steps remain optional and additive
- return motivation remains narrative curiosity about evolving sect history
