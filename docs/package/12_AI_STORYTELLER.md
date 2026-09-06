# AI Storyteller

## Purpose

This document defines the narrative service architecture for chronicles, journals, and dialogue.

## Non-Negotiable Rule

AI is only used for:

- chronicles
- storytelling
- journals
- dialogue

AI is not used for gameplay decisions.

## Service Scope

The storyteller consumes structured Events and returns prose.

Inputs:

- event list or event cluster
- locale
- writing style
- sect context safe for narrative use

Outputs:

- chronicle text
- journal entry text
- dialogue snippet text
- token accounting metadata

## Narrative Service Architecture

```mermaid
flowchart LR
    Events[Structured Events] --> PromptBuilder[Prompt Builder]
    PromptBuilder --> Policy[Cost and Safety Policy]
    Policy --> AOAI[Azure OpenAI]
    AOAI --> Narrative[Chronicle / Journal / Dialogue]
    Narrative --> Persistence[Story Storage]
```

## Prompt Design Principles

- pass compact structured facts
- never ask the model to invent mechanics
- never include hidden balancing numbers unless safe and required
- explicitly specify style and locale
- output prose only

## Chronicle Generation

Chronicles summarize the most important sect-day events.

They are the primary daily destination in the product and should make the player feel that the sect changed meaningfully while they were away.

Recommended pattern:

- sort by severity and significance
- cap to top 8 to 12 events
- generate one chronicle per sect-day
- persist fallback-safe output even if the LLM request fails
- generate per-agent journals from the same selected fact set
- prioritize emotionally explanatory facts over raw resource totals

### Chronicle Prompt Template

```text
System:
You are the official chronicler of a cultivation sect.
Write narrative prose only from the provided structured facts.
Do not invent mechanics, hidden motives, or outcomes not present in the data.

User:
Task: Write the daily sect chronicle.
Locale: {locale}
Style: {style}
Length: {paragraph_cap} short paragraphs maximum.

Facts:
1. {timestamp} | {event_type} | severity={severity} | participants={participants} | context={context}
2. ...

Requirements:
- Keep all facts consistent.
- Mention the most severe event early.
- Output only the chronicle text.
```

## Journal Generation

Journals are more character-centered than chronicles.

Use journals when:

- focusing on one Agent
- recapping one expedition or failure
- surfacing a disciple’s subjective growth arc

### Journal Prompt Template

```text
Task: Write a personal cultivation journal entry.
Perspective: {agent_name}
Locale: {locale}
Style: intimate and reflective

Facts:
- cultivation stage: {stage}
- important memories: {memory_summaries}
- recent events: {event_summaries}

Requirements:
- Stay faithful to the facts.
- Do not invent unseen gameplay outcomes.
- Output only the journal entry.
```

## Dialogue Generation

Dialogue is for small conversational surfaces.

Use dialogue when:

- a player inspects an agent
- a rival envoy appears
- a mentor comments on a breakthrough

### Dialogue Prompt Template

```text
Task: Write a short dialogue line.
Speaker: {speaker}
Listener: {listener}
Tone: {tone}
Locale: {locale}

Facts:
- relationship: {relationship_state}
- recent memory: {memory}
- triggering event: {event_summary}

Requirements:
- One to three lines maximum.
- Stay in character.
- Do not change the underlying game state.
```

## Implementation Strategy

- keep all Azure OpenAI code in one infrastructure module
- use application services to prepare prompt-safe inputs
- persist outputs with token counts and timestamps
- make failure non-blocking for simulation completion
- enforce deterministic pre-selection before prompt generation
- store `used_fallback` to measure narrative reliability over time

## Cost Optimization

- batch chronicle generation by sect-day
- use low temperature and bounded max tokens
- avoid one call per trivial event
- cache or skip low-value narrative surfaces
- make journal and dialogue generation on-demand where possible
- compute AI cost per chronicle from persisted prompt/completion token counts

## Domain Impact Notes

### Agents

- agents are narratively described from structured state, not model-invented psychology

### Relationships

- relationship context enriches tone and subtext in journals and dialogue

### Memories

- memories provide narrative continuity and emotional texture

### Events

- events are the storyteller’s primary input and factual boundary
- chronicles, gossip, and journals may explain faction tension, lineage growth, and tradition emergence only when canonical events already support those facts