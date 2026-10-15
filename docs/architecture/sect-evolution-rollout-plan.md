# Sect Evolution Rollout Plan

## Purpose

This document turns the sect evolution design into a practical implementation sequence. It keeps the rollout aligned with the existing deterministic architecture and preserves the current boundaries:

- Momentum remains the live resource
- AI remains narrative-only
- events remain the source of truth
- sect specialization remains the identity lens
- sect evolution remains the emergent mastery layer

## Implementation Status (2026-09-04)

Completed phases:
- Phase 1 domain contract: complete
- Phase 2 hidden affinity model: complete
- Phase 3 discovery thresholds and canonical discovery events: complete
- Phase 4 narrative and player-facing reveal surfaces: complete for MVP scope
- Phase 5 persistence and projections: complete for MVP scope

Active phase:
- Phase 6 validate and tune: in progress (focused tests passing; replay/ops verification remains a release gate)

## History Interpretation Status (2026-10-12)

The 2026-09-04 phases above describe the mastery and identity runtime rollout. The first additive history-interpretation slice is implemented separately:

- deterministic evidence extraction is in `src/wuxia/domain/sect/evidence.py`
- evidence and the `memory` interpretation persist as a bounded projection in `evolution_identity_summary`; no migration was added
- source-event, participant-role, structured-context, and same-event memory provenance are retained
- scheduled research emits typed knowledge evidence only when an explicitly assigned sect-owned agent is persisted as the event initiator; the action-lifecycle worker writes event and evidence projection in one transaction, while unassigned legacy research remains untagged
- the API accepts `acting_agent_id`, but the Daily Decisions UI does not yet select or submit it; scheduled expeditions remain untagged until actor and outcome semantics are specified
- replay stability, serialization compatibility, candidate counterfactuals, and worker wiring have focused unit coverage
- independently supported `living_legacy` and `open_knowledge` readings remain contested, with no gameplay or social consequence
- `GET /api/v1/sects/{sect_id}/evolution` exposes the optional interpretation and bounded support/contradiction UUID provenance after sect ownership validation
- `/sect/evolution` renders candidate scores, evidence types, supporting/contradicting event links, contributing-person links, and explicit contested/absent states

The existing fixed hall, school, tradition, and composite identity rules remain active. This prototype does not implement historical backfill, lost-discovery/rediscovery, the larger discovery catalog, or PvE/PvP effects.

Next rollout slice:
1. Implement the approved canonical site-source predicates and owner-scoped site/team persistence; the existing ruins resolver has no production persistence or caller.
2. Add player-selected eligible roster/leader validation and deterministic outcome inputs, then materialize outcomes as canonical events; only successful outcomes with recovered artifact IDs qualify for knowledge evidence.
3. Design historical backfill and rediscovery independently, keeping gameplay effects out until separately specified and tested.

## Implementation Roadmap

### Phase 1: lock the domain contract

Define how emergent mastery works before touching runtime code.

Goals:
- confirm that mastery emerges from repeated priorities
- confirm that no explicit class selection is introduced
- confirm that no mastery is irreversible
- confirm that tradition scores and discovery states are derived from canonical history

### Phase 2: add the hidden affinity model

Track repeated behavior in hidden tradition scores.

Goals:
- create tradition tracks such as Sword, Beast, Fire, Scholar, Diplomatic, and Shadow
- accumulate affinity from character achievements, Momentum spending, relationships, memories, and story chains
- apply slow decay so identity can evolve over time
- keep the model deterministic and replayable

Current status:

- sect evolution scoring now applies deterministic decay to unreinforced masteries
- opposed mastery families now exert mild counter-pressure during later reinforcement passes

### Phase 3: build discovery thresholds

Turn hidden affinity into visible mastery discovery.

Current status:

- the sect evolution scoring service now detects threshold crossings for mastery and composite identity discovery
- the simulation worker now materializes those crossings as canonical `discovery` events with deterministic ids
- replaying the same source transition does not create duplicate discovery events
- regressions from previously discovered identities now materialize replay-safe drift-oriented `discovery` events

Goals:
- add staged thresholds like latent, rising, strong inclination, discovery, and established mastery
- generate a discovery event when a threshold is crossed and supported by history
- allow mixed identities such as Sword-Beast or Fire-Scholar
- allow composite mastery identities such as Blazing Blade Sect or Imperial Advisors when multiple base masteries stay strong together
- keep discovery reversible in practice through later behavior changes

### Phase 4: connect narrative surfaces

Make chronicles and UI reveal the identity naturally.

Current status:

- the chronicle pipeline now renders deterministic reveal text from the persisted sect identity summary
- strong combinations are framed as emerging patterns before public naming
- discovered combinations are named directly in chronicle and journal output
- player-facing notifications now project canonical sect evolution discovery and drift events into an inbox-style read surface

Goals:
- foreshadow identity before naming it
- create emotionally rewarding discovery moments
- show emerging and established states in the UI
- avoid class-picker language or irreversible presentation

Implementation decision:

- sect specialization remains its own identity layer rather than being overwritten by sect evolution
- skill progression remains an agent skill system rather than being directly granted by sect evolution
- shared signals can inform all three systems, but canonical state changes should stay separated by domain boundary

### Phase 5: persist and project the state

Store the current identity and its supporting history in the event-store-backed model.

Current status:

- sect evolution reads now expose both the current summary and a dedicated identity-history timeline endpoint
- daily admin metrics now report discovery, drift, and composite-reveal counts from canonical identity events
- admin trend reads now expose time-bucketed sect evolution discovery and drift points across date ranges
- admin comparison reads now expose per-sect sect evolution momentum summaries across date ranges
- admin dashboard reads now expose ranked rising sects and drifting sect alerts over a date range
- player notifications persist per-player read-state with `acknowledged_at` and `dismissed_at` without mutating canonical events

Goals:
- add persistence for tradition scores, discovery state, and sect identity summary
- add projections for current identity and historical traces
- preserve replay safety and deterministic reconstruction

### Phase 6: validate and tune

Prove the system behaves correctly under replay and long-term drift.

Goals:
- add unit tests for affinity growth, decay, threshold crossing, and mixed identities
- add chronicle tests for discovery timing and tone
- add projection/replay tests for deterministic reconstruction
- tune thresholds so identity feels earned but not locked

## File-by-File Implementation Plan

### Documentation and governance

- [docs/architecture/sect-evolution-system.md](docs/architecture/sect-evolution-system.md)
  - keep the concept definition, thresholds, and examples aligned with implementation
  - add links to this rollout plan

- [docs/architecture/sect-evolution-rollout-plan.md](docs/architecture/sect-evolution-rollout-plan.md)
  - serve as the implementation checklist and rollout sequence

- [docs/architecture/sect-evolution-implementation-tickets.md](sect-evolution-implementation-tickets.md)
  - break the rollout into file-by-file implementation tickets

- [docs/README.md](../README.md)
  - surface the rollout plan alongside the architecture docs

- [docs/AI_CONTEXT.md](../AI_CONTEXT.md)
  - keep the AI handoff aware that sect evolution is a separate mastery layer from specialization

- [.github/copilot-instructions.md](../../.github/copilot-instructions.md)
  - keep the repo-level guardrails aligned with the emergent mastery contract

- [.github/agents/sect-evolution.agent.md](../../.github/agents/sect-evolution.agent.md)
  - review mastery emergence, hidden affinity thresholds, and reversible progression

- [.github/skills/sect-evolution/SKILL.md](../../.github/skills/sect-evolution/SKILL.md)
  - validate future design changes against the same emergent mastery rules

### Domain and persistence

- [src/wuxia/domain/sect/models.py](../../src/wuxia/domain/sect/models.py)
  - add sect identity fields for evolution summary, active mastery states, composite identities, and/or tradition history
  - expose helpers to record tradition growth and discovery transitions
  - keep all changes deterministic and derived from existing state

- [src/wuxia/infrastructure/database/orm/sects.py](../../src/wuxia/infrastructure/database/orm/sects.py)
  - persist the sect evolution summary and identity-related state
  - keep the ORM aligned with the domain aggregate

- [alembic/versions/](../../alembic/versions/)
  - add a forward-only migration for any new sect evolution columns or related tables
  - make the migration idempotent-friendly where practical

- [src/wuxia/domain/events/story_chain_rules.py](../../src/wuxia/domain/events/story_chain_rules.py)
  - feed repeated story patterns into evolution signals
  - ensure long-form chains can reinforce traditions without creating a new narrative engine

- [src/wuxia/domain/agents/memory_hooks.py](../../src/wuxia/domain/agents/memory_hooks.py)
  - contribute memory importance and emotional weight signals to the affinity model

- [src/wuxia/domain/agents/goal_engine.py](../../src/wuxia/domain/agents/goal_engine.py)
  - surface repeated goal priorities as another supporting signal for tradition growth

### Application layer

- [src/wuxia/application/chronicle_pipeline.py](../../src/wuxia/application/chronicle_pipeline.py)
  - detect discovery moments and chronicle them with the right timing and tone
  - surface composite identity reveals when base masteries reinforce one another over time
  - keep chronicles fact-grounded and non-authoritative

- [src/wuxia/application/backend_services.py](../../src/wuxia/application/backend_services.py)
  - include sect evolution summary fields in read responses if needed
  - keep the API response aligned with the new projections

- [src/wuxia/application/metrics_service.py](../../src/wuxia/application/metrics_service.py)
  - report identity-discovery, drift, and composite-reveal metrics from canonical events

### API and presentation

- [src/wuxia/api/schemas.py](../../src/wuxia/api/schemas.py)
  - add read-model fields for sect identity, tradition scores, composite identity, and discovery state if exposed

- [src/wuxia/api/public.py](../../src/wuxia/api/public.py)
  - surface sect evolution summaries on the relevant sect endpoints if the UI needs them

- [src/wuxia/api/v1/sects.py](../../src/wuxia/api/v1/sects.py)
  - expose sect-facing endpoints for identity summaries, discovery progress, and canonical identity-event history

### Tests

- [tests/unit/domain/](../../tests/unit/domain/)
  - add tests for affinity growth, decay, threshold crossing, mixed identities, and composite identity formation

- [tests/unit/application/](../../tests/unit/application/)
  - add chronicle and service tests for discovery timing and identity summaries

- [tests/integration/](../../tests/integration/)
  - add replay-safe integration coverage if sect evolution persists into projections or new tables

## Recommended Build Order

1. Add the sect evolution persistence model and migration.
2. Implement hidden tradition scoring from existing event and relationship signals.
3. Add deterministic thresholding and discovery events.
4. Wire chronicles and UI-facing summaries.
5. Add tests and tune thresholds.
6. Backfill docs and release notes if needed.

## Success Criteria

- the sect identity emerges from repeated choices, not menu selection
- the same event stream can produce different identities based on play history
- composite identities emerge when multiple base masteries stay strong together
- the system remains deterministic and replayable
- the player can pivot over time instead of being permanently locked
- chronicles make the evolving identity readable and satisfying

## Remaining Work To Exit Rollout

- complete full Postgres-backed replay validation for discovery/drift idempotency under retries
- resolve known ORM warning overlap for qi allocations and relationships
- publish UI consumption guidance for notification acknowledgment and dismissal semantics
