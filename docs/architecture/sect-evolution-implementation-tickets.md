# Sect Evolution Implementation Tickets

## Purpose

This ticket list turns the sect evolution roadmap into file-level implementation work. It is organized to keep the feature deterministic, replayable, and grounded in existing event, memory, relationship, story-chain, and chronicle systems.

## Numbered Implementation Checklist

Status key:
- complete: implementation and focused tests are in place
- in progress: partially complete or pending final validation
- queued: planned but not started

### 1. Define sect evolution state in the domain

Status: complete

Priority: P0

Depends on: none

Goal:
Add the minimum domain state needed to represent traditions, hidden affinities, and visible mastery discovery.

Files:
- [src/wuxia/domain/sect/models.py](../../src/wuxia/domain/sect/models.py)
- [src/wuxia/domain/sect/services.py](../../src/wuxia/domain/sect/services.py)

Work:
- add sect evolution summary fields
- add tradition score tracking helpers
- add composite identity summary fields
- keep the behavior derived from repeated decisions, not manual selection

Acceptance criteria:
- the sect aggregate can store and update tradition scores
- the sect aggregate can expose current mastery and composite identity summaries
- no irreversible mastery lock is introduced

### 2. Persist sect evolution in the ORM

Status: complete

Priority: P0

Depends on: 1

Goal:
Store sect evolution state in the database without changing the event-first model.

Files:
- [src/wuxia/infrastructure/database/orm/sects.py](../../src/wuxia/infrastructure/database/orm/sects.py)
- [alembic/versions/](../../alembic/versions/)
- [docs/schema/schema.sql](../schema/schema.sql)

Work:
- add columns or related tables for tradition scores, discovery state, and composite identity summary
- add a forward-only Alembic migration
- mirror the schema in the canonical SQL reference

Acceptance criteria:
- a sect’s evolution state survives persistence and reload
- the migration is forward-only and replay-safe
- the schema remains compatible with the current sect model

### 3. Derive hidden affinity from existing signals

Status: complete

Priority: P0

Depends on: 1, 2

Goal:
Compute tradition growth from existing gameplay history.

Files:
- [src/wuxia/domain/events/story_chain_rules.py](../../src/wuxia/domain/events/story_chain_rules.py)
- [src/wuxia/domain/agents/memory_hooks.py](../../src/wuxia/domain/agents/memory_hooks.py)
- [src/wuxia/domain/agents/goal_engine.py](../../src/wuxia/domain/agents/goal_engine.py)
- [src/wuxia/application/chronicle_pipeline.py](../../src/wuxia/application/chronicle_pipeline.py)

Work:
- feed repeated story patterns into tradition growth
- use memory importance and emotional weight as supporting signals
- treat repeated goal priorities as another supporting signal
- keep all scoring deterministic and auditable

Acceptance criteria:
- repeated behavior increases the correct tradition scores
- unrelated behavior decays or fails to reinforce those scores
- the same history always produces the same affinity result

### 4. Add thresholding and discovery events

Status: complete

Priority: P0

Depends on: 1, 2, 3

Goal:
Turn hidden affinity into visible mastery and composite mastery discovery.

Files:
- [src/wuxia/domain/sect/models.py](../../src/wuxia/domain/sect/models.py)
- [src/wuxia/application/chronicle_pipeline.py](../../src/wuxia/application/chronicle_pipeline.py)
- [src/wuxia/domain/events/story_chain_rules.py](../../src/wuxia/domain/events/story_chain_rules.py)

Work:
- add latent, rising, strong inclination, discovery, and established mastery states
- add combo thresholds for composite identities such as Blazing Blade Sect or Imperial Advisors
- emit discovery events when thresholds are crossed and supported by history

Current status:
- threshold crossings now emit canonical `discovery` events from the simulation worker using deterministic event ids
- mastery and composite-identity discoveries are replay-safe and only materialize once per source transition

Acceptance criteria:
- mastery discovery is deterministic
- combo identities only appear after sustained reinforcement
- the sect can still pivot through new behavior over time

### 5. Project sect identity for read paths

Status: complete

Priority: P1

Depends on: 1, 2, 3, 4

Goal:
Expose the current sect identity, tradition scores, and discovery state through a projection layer.

Files:
- [src/wuxia/application/backend_services.py](../../src/wuxia/application/backend_services.py)
- [src/wuxia/application/metrics_service.py](../../src/wuxia/application/metrics_service.py)
- [src/wuxia/application/chronicle_pipeline.py](../../src/wuxia/application/chronicle_pipeline.py)

Work:
- add a sect identity summary read model
- surface the current dominant mastery and any composite identity
- optionally add identity-discovery metrics later

Acceptance criteria:
- read paths can return the sect’s current evolution state
- projection output is derived from canonical events and state
- the implementation does not require a new gameplay loop

### 6. Expose sect evolution through API contracts

Status: complete

Priority: P1

Depends on: 5

Goal:
Make the new identity state visible to clients where the UI needs it.

Files:
- [src/wuxia/api/schemas.py](../../src/wuxia/api/schemas.py)
- [src/wuxia/api/public.py](../../src/wuxia/api/public.py)
- [src/wuxia/api/v1/sects.py](../../src/wuxia/api/v1/sects.py)

Work:
- add sect identity and tradition score fields to response schemas if needed
- surface identity summaries on sect endpoints
- keep all API output aligned with the projection layer

Acceptance criteria:
- clients can display current mastery and composite identity summaries
- API changes remain compatible with the current event-first architecture
- the UI can show discovery without requiring manual mastery selection

### 7. Reveal identity in chronicles and journals

Status: complete

Priority: P1

Depends on: 4, 5, 6

Goal:
Make sect evolution emotionally legible in narrative output.

Files:
- [src/wuxia/application/chronicle_pipeline.py](../../src/wuxia/application/chronicle_pipeline.py)
- [src/wuxia/application/chronicle_service.py](../../src/wuxia/application/chronicle_service.py)

Work:
- foreshadow identity before naming it
- add discovery moments for single and composite masteries
- keep chronicles fact-grounded and non-authoritative

Acceptance criteria:
- chronicles can show the sect becoming known for repeated behavior
- discovery moments are satisfying but not melodramatic
- the storyteller never invents hidden causes

### 8. Add tests for evolution and combinations

Status: in progress

Priority: P0

Depends on: 1, 2, 3, 4, 5, 6, 7

Goal:
Prove the system is deterministic, reversible in practice, and replay-safe.

Files:
- [tests/unit/domain/](../../tests/unit/domain/)
- [tests/unit/application/](../../tests/unit/application/)
- [tests/integration/](../../tests/integration/)

Work:
- add tests for affinity growth and decay
- add tests for threshold crossing and discovery timing
- add tests for mixed and composite identities
- add tests for chronicle language and API summaries
- add replay-safe integration coverage if persistence is added

Acceptance criteria:
- tests prove mastery and combo emergence are repeatable from the same history
- tests prove later behavior can shift the sect’s identity over time
- tests prove the UI-facing data comes from canonical state

Current status:
- focused unit and API coverage is implemented and passing for evolution scoring, discovery/drift event materialization, chronicle reveal, metrics reads, and notification read-state
- remaining work is expanded replay and long-window tuning coverage rather than first-pass correctness

### 9. Keep docs and guidance synchronized

Status: in progress

Priority: P2

Depends on: 1, 2, 3, 4, 5, 6, 7, 8

Goal:
Keep implementation and repo guidance aligned as the system evolves.

Files:
- [docs/architecture/sect-evolution-system.md](sect-evolution-system.md)
- [docs/architecture/sect-evolution-rollout-plan.md](sect-evolution-rollout-plan.md)
- [docs/README.md](../README.md)
- [docs/AI_CONTEXT.md](../AI_CONTEXT.md)
- [docs/package/01_PROJECT_VISION.md](../package/01_PROJECT_VISION.md)
- [docs/package/02_GAME_DESIGN_DOCUMENT.md](../package/02_GAME_DESIGN_DOCUMENT.md)
- [docs/package/07_SKILL_SYSTEM.md](../package/07_SKILL_SYSTEM.md)
- [docs/package/13_MVP_ROADMAP.md](../package/13_MVP_ROADMAP.md)
- [docs/package/14_PRODUCT_BACKLOG.md](../package/14_PRODUCT_BACKLOG.md)
- [docs/package/17_GLOSSARY.md](../package/17_GLOSSARY.md)
- [.github/copilot-instructions.md](../../.github/copilot-instructions.md)
- [.github/agents/sect-evolution.agent.md](../../.github/agents/sect-evolution.agent.md)
- [.github/skills/sect-evolution/SKILL.md](../../.github/skills/sect-evolution/SKILL.md)

Work:
- keep the terminology consistent between roadmap, architecture, and repo guidance
- keep the specialization/evolution boundary explicit
- keep the docs Momentum-first and AI-safe

Acceptance criteria:
- docs and guidance all describe the same implementation path
- future work can follow the ticket list without re-deriving the design

Current status:
- architecture, API, database, schema, roadmap, backlog, and AI context docs have been updated for discovery/drift events, metrics surfaces, and notification read-state
- keep this ticket open until replay runbook and warning-remediation notes are fully linked

## Recommended execution order

1. Domain state and persistence.
2. Signal derivation from existing systems.
3. Thresholds, discovery events, and composite identities.
4. Projections and API exposure.
5. Chronicle and UI reveal.
6. Tests and tuning.
7. Documentation synchronization.

## Dependency order for direct execution

1. Domain state and helpers in the sect aggregate.
2. ORM persistence for the new sect state.
3. Signal derivation from existing systems.
4. Thresholding, discovery, and composite identities.
5. Projection and API exposure.
6. Chronicle and UI reveal.
7. Tests and tuning.
8. Documentation synchronization.
