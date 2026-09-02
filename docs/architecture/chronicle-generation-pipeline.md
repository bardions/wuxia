# Chronicle Generation Pipeline

## Goals

- budget-aware narrative output
- deterministic event prioritization
- robust fallback when LLM is unavailable
- wuxia tone and world consistency
- daily summary capped below 400 words

## Inputs

- daily events
- agent memories
- important relationships

## Outputs

- daily chronicle
- per-agent journal entries

## Pipeline Architecture

```mermaid
flowchart TD
    A[Load daily events] --> B[Join memory and relationship context]
    B --> C[Deterministic scoring and ranking]
    C --> D[Budget fit selector]
    D --> E{LLM available?}
    E -- yes --> F[Generate daily chronicle via storyteller]
    E -- no --> G[Deterministic fallback renderer]
    F --> H[Word-cap enforcement <= 400]
    G --> H
    H --> I[Agent journal generator]
    I --> J[Persist chronicle and journals]
```

## Deterministic Event Prioritization

Event score formula:

$$
S(e) = 100 \cdot \text{severity}(e) + W_{type}(e) + B_{memory}(e) + B_{relation}(e) + B_{participants}(e)
$$

Components:

- severity term: event.severity clamped to [0,1], scaled by 100
- type weight term:
  - breakthrough: +18
  - betrayal: +17
  - death: +16
  - conflict: +14
  - espionage: +13
  - competition: +10
  - diplomacy/alliance: +8
  - discovery: +7
  - trade: +6
  - ritual: +5
  - training: +4
- memory bonus:
  - up to 4 memories linked by event_id
  - each memory contributes: $7 \cdot importance + 3 \cdot |emotional\_weight|$
  - capped at +20
- relationship bonus:
  - up to 4 relationships with last_event_id == event_id
  - each contributes: $6 \cdot \frac{|score|}{100}$
  - +2.5 on relationship type transition
  - capped at +18
- participant bonus:
  - $1.5 \cdot min(participant\_count, 5)$

Deterministic tie-breakers:

1. higher score first
2. earlier occurred_at first
3. lexicographic event id

## Budget-Aware Selection

Selection constraints:

- max events per chronicle: default 10
- max fact payload characters: default 1800
- max daily chronicle words: 400 hard cap
- max journals per day: default 6
- max words per journal: default 70

Selection algorithm:

1. iterate ranked events in order
2. include event if:
   - selected_count < max_events
   - projected_fact_chars <= max_fact_chars
3. stop when next event exceeds budget (after at least one selected)

## Generation Strategy

### Primary Path (LLM)

- single batched call per sect-day
- low temperature for stable style and cost
- style and locale constrained in prompt
- strict "facts only" instruction to prevent outcome invention
- post-process with hard 400-word truncation

### Fallback Path (No LLM)

Deterministic renderer creates wuxia-flavored prose from selected facts:

- opening atmospheric sentence
- one sentence per selected event with time, type, participants, severity
- closing annal-style sentence
- hard word cap at 400

This guarantees output even during provider outages.

## Agent Journal Heuristics

Per-agent salience score:

$$
J(a) = 50 \cdot event\_severity(a) + 20 \cdot \sum_{top3\ memories} importance + 0.15 \cdot \sum_{top3\ relations} |score|
$$

Journal generation rules:

1. rank agents by salience descending
2. stable tie-break by agent id
3. keep top N (budget.max_journal_entries)
4. build deterministic entry from:
   - most relevant event involvement
   - strongest memory (importance then emotional magnitude)
   - strongest relationship intensity
5. truncate each entry to max_journal_words

## Failure Handling

- LLM exception does not fail simulation
- pipeline falls back to deterministic renderer
- metadata records fallback usage for monitoring

## Domain Impact

- Agents: journal salience favors agents with meaningful activity
- Relationships: high-intensity and transitioning bonds surface in stories
- Memories: emotionally strong memories increase narrative priority
- Events: ranking remains deterministic and replay-safe
