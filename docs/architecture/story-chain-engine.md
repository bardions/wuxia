# Story Chain Engine v1 (Production)

The Story Chain Engine ensures events are causal across days instead of isolated one-offs.

## Goal

Given a seed event, automatically schedule deterministic follow-up beats.

Example chain:

- Day 1: Li Shen defeats Chen Yu
- Day 2: Chen Yu gains resentment
- Day 5: Chen Yu challenges Li Shen
- Day 15: Chen Yu attempts sabotage

## Architecture

```mermaid
flowchart TD
  A[Relationship interaction event] --> B[Outbox: story.opportunity.relationship]
  B --> C[Simulation consumer]
  C --> D[StoryEventChains rows created]
  D --> E[Daily run finalization]
  E --> F[Process due chain steps]
  F --> G[Create real Events + Participants]
  G --> H[Chronicle/Journals include consequences]
```

Components:

- chain generation rules in domain (pure deterministic logic)
- chain ledger table for scheduled future beats
- due-step materializer in simulation worker
- idempotent step identity to avoid duplicate generation

## Database Schema

Table: story_event_chains

Required columns:

- id (UUID)
- chain_id (UUID)
- root_event_id (UUID)
- sect_id (UUID)
- initiator_agent_id (UUID)
- target_agent_id (UUID)
- step_kind (resentment|challenge|sabotage)
- event_type
- scheduled_for
- status (pending|published|failed|dead_letter)
- produced_event_id
- payload (jsonb)
- retry_count / max_retries
- created_at / processed_at / last_error

Uniqueness:

- unique(root_event_id, initiator_agent_id, target_agent_id, step_kind)

## Chain Generation Rules

Input:

- root event id
- interaction_kind
- directional opportunities
- occurred_at

Rule trigger:

- for each opportunity with delta <= -8 (defeat side), generate one 3-step chain.

Generated steps:

1. resentment at +1 day (event_type discovery)
2. challenge at +5 days (event_type conflict)
3. sabotage at +15 days (event_type espionage)

Each produced event includes structured context linking back to:

- chain_id
- root_event_id
- step_kind
- interaction_kind
- days_after

## Execution Model

1. Relationship consumer reads `story.opportunity.relationship` rows.
2. It materializes memory hooks and story chain steps.
3. Daily finalization processes due chain steps for the sect/day window.
4. Each due step becomes a new event with initiator/target participants.
5. Step status transitions to published, or failed/dead-letter on error.

This keeps gameplay deterministic while preserving long-tail narrative consequences.

## Tests

- domain rule tests verify step scheduling and filtering.
- application tests verify:
  - relationship consumer writes scheduled chain steps.
  - due steps generate real events and participants.
