# Mastery Evolution

Masteries in Chronicles of the Unknown must emerge naturally from play history. They are not chosen manually and they do not create a separate progression loop. This design extends the existing sect evolution system with a longer mastery ladder:

Individual -> Insight -> Mastery -> Lineage -> School -> Tradition -> Sect Identity

## 1. Domain Model

- Each mastery track keeps its hidden score, public stage, and mastery evolution tier.
- Public stage still answers how visible the mastery is.
- Mastery evolution tier answers how deeply the mastery has rooted itself in the sect.

Long-term design note:

- `insight` and `mastery` begin at the person level
- lineage, school, tradition, and sect identity are the propagation layers the sect-level system observes directly
- current alpha implementation tracks the sect-visible propagation layers while using agent goals, memories, and events as evidence for the earlier personal layers

Current runtime model:
- `SectMasteryState`
  - `score`
  - `stage`
  - `evolution_tier`
  - `last_reinforced_at`
- `SectIdentitySummary`
  - dominant masteries
  - active identity naming
  - tradition score
  - support masteries
  - mastery focus tier

## 2. Event Model

Canonical `discovery` events now cover both visibility and long-term rooting:

- `mastery`: a mastery becomes publicly recognizable
- `mastery_drift`: a recognized mastery recedes
- `mastery_path`: a mastery deepens into `school`, `tradition`, or `sect_identity`
- `mastery_path_drift`: a rooted mastery recedes below a prior tier
- `composite`: compatible masteries are publicly recognized together
- `composite_drift`: a composite identity loses support
- `identity`: the sect is publicly named by its emergent identity
- `identity_drift`: that named identity recedes

## 3. Growth Paths

Growth still comes from existing deterministic signals.

Masteries begin with people. The sect only changes when that knowledge spreads.

Sword:
- challenge chains
- rivalry pressure
- strongest-disciple goals
- betrayal fallout

Beast:
- expedition and hunt-style opportunity hooks
- pack or handler style event history
- wild-territory story pressure

Fire:
- destructive breakthrough patterns
- forge or ritual style event clusters
- aggressive conflict pacing

Scholar:
- learn-skill and mastery goals
- promotion memories
- archive, teaching, and theory-heavy event history

Shadow:
- sabotage chains
- betrayal memories
- covert pressure and power-seizure goals

## 4. AI Narrative Integration

AI does not decide mastery outcomes.

The narrative layer only reads:
- current identity summary
- canonical mastery discovery events
- canonical mastery drift events
- long-term path events such as `mastery_path`

Chronicles should:
- foreshadow early tendencies at `individual` and `lineage`
- describe recognizable method at `school`
- describe inherited culture at `tradition`
- name the sect openly only when `identity` is canonically revealed

## 5. Discovery Moments

Discovery moments should feel earned and sparse.

Recommended player-facing beats:
- `school`: disciples begin to resemble one another
- `tradition`: elders and successors preserve a recognizable doctrine
- `sect_identity`: outsiders and chroniclers openly name the sect for it

The code emits `mastery_path` only for `school`, `tradition`, and `sect_identity` to avoid noise.

## 6. Player Decisions

Players influence mastery indirectly through choices already in the game:
- whom they raise into elder influence
- what goals dominate their agents
- whether the sect prefers alliances, knowledge, rivalry, secrecy, or force
- what patterns keep reappearing in event history
- whether insight is taught broadly or kept narrow
- whether one school or institution is funded over another

This preserves emergent authorship instead of explicit class selection.

## 7. Public Recognition Drift

Composite identities are not only named; they are also pressure-tested.

- while a composite identity remains supported, it reinforces the relevant school history and strengthens the pattern in public perception
- if one half of the pair fades, the identity loses support, or a newer dominant pattern appears, the prior composite is marked as drifting
- the drift remains canonical and auditable through `composite_drift` events rather than silent state mutation
- the public-recognition layer stays downstream from the same deterministic evidence that drives halls, schools, and traditions

## 8. Public Recognition Reinforcement

Public recognition behaves like a slow, real-world reinforcement signal.

- recognition-heavy events raise the school history for the recognized lineage
- ongoing attendance and public-facing attention make a school or tradition feel more durable over time
- when recognition stops and the routine loop continues, the school signal fades gradually through historical drift rather than a hard reset
- this keeps public reputation as a pressure layer on the same canonical school/tradition flow instead of creating a separate resource loop

## 9. Long-Term Progression

Long-term progression is reversible but sticky.

- `individual`: isolated talent
- `insight`: early personal breakthrough or unusual pattern
- `mastery`: personal excellence becomes repeatable and teachable
- `lineage`: repeated mentor-disciple continuity
- `school`: stable shared method across multiple members
- `tradition`: inherited cultural identity with persistence across events
- `sect_identity`: the sect is publicly known for that mastery or blend

A sect can drift backward when support weakens or opposed behavior dominates, but canonical drift events make that visible instead of silent.
