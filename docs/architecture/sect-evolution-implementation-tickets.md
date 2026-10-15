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

## Additive History Interpretation Tickets (2026-10-12)

These tickets extend the completed mastery implementation. They do not reopen its original domain, persistence, scoring, or discovery work.

### 10. Wire validated evidence producers

Status: in progress

Priority: P1

Goal: Select deterministic canonical event producers for evidence tags, define each tag's participant-role semantics, and wire only tags supported by persisted event facts. Reject arbitrary/free-form values and never derive tags from narrative text.

Acceptance criteria:
- tag names and actor-role semantics are documented and validated at producer boundaries
- `evidence_types` is a JSON array capped at 8 values; each kind and domain enum is validated, qualifiers are lowercase identifier tokens capped at 40 characters, and non-finite memory importance is rejected
- extraction remains based on committed source event identity and deterministic memory hooks
- producer tests prove unrecognized tags and prose cannot create evidence
- only selected canonical producers emit supported tags; no prose-generation path can emit them
- each producer has a focused test proving canonical provenance and replay behavior
- generic `DISCOVERY` events do not imply knowledge; death loss evidence is attributed only to canonical witnesses, otherwise kept unattributed
- scheduled research completion now accepts an optional sect-owned `acting_agent_id`, includes it in idempotency, persists it as the event `INITIATOR`, and atomically updates the evidence projection in the action-lifecycle worker
- unassigned legacy research remains valid and untagged; Daily Decisions now offers an optional sect-scoped research actor selector and preserves the selected actor across retries
- expeditions remain untagged until both acting-agent provenance and deterministic knowledge outcome semantics are materialized; an optional `TARGET` does not establish who performed the action

### 11. Expose Memory interpretation through an authenticated read model

Status: complete

Priority: P1

Depends on: 10

Goal: Expose the bounded projection through the existing authenticated sect-evolution read model, including candidate provenance and contested status.

Acceptance criteria:
- read access is sect-owner scoped and does not expose another sect's event/character data
- candidate sources link only to authorized canonical event/read surfaces
- legacy or insufficient evidence is represented as unavailable/none, not inferred from mastery totals
- contested candidates are all preserved and no winner is selected by the API or narrative layer
- malformed source UUIDs and unknown candidate keys are omitted, while candidate and source arrays remain bounded

### 12. Add player-facing evidence trail

Status: complete

Priority: P2

Depends on: 11

Goal: Present Memory interpretations as a historical evidence trail, not a class choice or power progression screen.

Acceptance criteria:
- support, contradiction, evaluation time, and character provenance are distinguishable
- contested state is explicit and does not imply an uncommitted schism or gameplay consequence
- UI handles unavailable/legacy projections without filling missing causes
- source links use only owner-scoped canonical event and agent routes

### 13. Design historical backfill and rediscovery semantics

Status: queued

Priority: P2

Depends on: 10, 11

Goal: Decide whether canonical historical events can seed the projection and define lost-discovery/rediscovery rules before implementing additional concepts.

Acceptance criteria:
- backfill is deterministic, bounded, replay-safe, and does not mutate canonical events
- event provenance and cutoff rules are explicit
- gameplay effects, PvE/PvP effects, and automatic schisms are excluded unless a separate approved deterministic design is produced

### 14. Persist canonical historical sites and player-selected expedition inputs

Status: in progress (partial: first-slice contract, passive site persistence, explicit owner-validated archive-fire producer, projection worker, authenticated site reads, and owner-validated expedition input receipts are implemented and tested. Archive-fire producer remains unscheduled; submission returns pending and does not invoke the resolver; other source families remain disabled.)

Priority: P1

Depends on: existing deterministic ruins outcome resolver

Goal: Implement the approved contract for canonical historical-site creation and player-selected expedition rosters. The current `RuinSpec` and `ExpeditionOutcome` types are domain-only; there is no production ruin persistence, creation source, selection API, or resolver caller.

Acceptance criteria:
- inventory each approved source family against actual canonical producers; adjacent event types/services do not count as a site producer without all qualifying structured facts
- only the approved source families create sites: sect collapse, civil war, world disaster, legendary character death, verified discovery, major political event, regional catastrophe, cultural migration, foreign arrival, or lost discovery
- implement the minimum structured predicate for each source family in Section B of `historical-sites-discoveries-and-expeditions.md`; ordinary death/arrival/discovery events do not qualify by event type alone
- keep a source family disabled if its owning producer cannot provide the full predicate; do not synthesize missing fields from prose or current state guesses
- each site stores its canonical source event, stable identity, lifecycle/version, region, origin, ownership/visibility scope, and replay key
- default sect-origin site/evidence visibility to sect-private; elevate site existence only when source facts explicitly establish public exposure, without making private evidence public
- the authenticated site/expedition contract is owner-scoped; private evidence is not leaked by public site visibility
- `GET /api/v1/sects/{sect_id}/historical-sites` checks sect ownership before reading and returns only the sect's private sites plus regional/world-visible sites; this route is not added to service-worker caching
- `POST /api/v1/sects/{sect_id}/historical-sites/{site_id}/expeditions` accepts a visible `ruin` site and a duplicate-free owned roster containing its leader, persists strategy/inputs under per-player idempotency (`2026_10_13_0033`), and returns `resolution_status=pending`; no resolver or gameplay outcome is implied
- identical expedition submission replay returns the same receipt; a changed request under the same key is rejected; private site visibility, leader inclusion, non-owned agents, and invalid strategies are covered
- the player explicitly selects an eligible sect-owned leader, roster, and strategy; foreign/missing agents and missing/ineligible sites are rejected
- team power, strategy, mentor presence, mastery match, preparation bonus, and deterministic seed/roll source are persisted or reproducibly derived from canonical state
- action idempotency binds the selected ruin, leader, team, and strategy
- migrations are forward-only, and existing scheduled expeditions remain valid without fabricated ruin outcomes
- tests cover ownership, deterministic reconstruction, idempotency, and rejection of missing or foreign ruin/agent references
- every source family has positive, near-miss, and duplicate/replay predicate tests; unsupported producers remain disabled instead of inferring from prose
- the archive-fire projection adapter validates required structured fields and commits the site write with outbox publication in the caller's transaction; malformed payloads remain retryable/dead-letterable and valid nonqualifying payloads publish without a site
- the worker claims archive-impact rows with `FOR UPDATE SKIP LOCKED`, isolates each projection with a savepoint, and has PostgreSQL rollback/replay coverage proving site state and outbox publication are atomic
- explicit `WorldHistoryService.record_archive_fire` appends the linked disaster and archive-impact facts with outbox entries through `PostgresEventStore.append_many`; stable event ids bind idempotency key and sect, and the command is never scheduled or automatically invoked
- mobile PWA site/expedition mutations remain online and server-authoritative; no offline mutation queue is added
- private site evidence is never placed in service-worker caches; any public summary cache waits on account partitioning/logout purge and cross-account isolation tests for existing user-scoped caches

### 15. Materialize ruin expedition outcomes and evidence

Status: blocked on canonical profile provenance/population and agent resolver inputs (submission receipts remain `resolution_status=pending`)

Priority: P1

Depends on: 10, 14

Goal: Invoke the deterministic ruins resolver from its owning lifecycle worker and persist its canonical outcome with evidence atomically.

An optional versioned site-resolution profile is now stored in `HistoricalSiteORM.resolution_profile` (migration `2026_10_14_0034`). It contains the `RuinSpec` site facts: name, danger tier, primary mastery affinity, base required power, discovered time, artifact catalogue, and investigation progress. `WorldHistoryService.record_archive_fire` can carry this only when an explicit structured profile is provided; old/absent profiles remain NULL, and no production caller currently supplies one. Define which fields are source-event facts and which come from an explicit deterministic generation policy, then add positive/near-miss/replay tests before populating profiles. Do not infer values from site kind, archive-fire severity, prose, or submitted roster. `has_resolution_profile` does not mean a complete expedition is resolvable; submissions remain pending.

Resolver input provenance must also be explicit: combat power can use `calculate_combat_power` only after persisted agent attributes and skill-to-weapon/element mappings are defined; mentor presence must come from canonical relationship rows; mastery match requires the persisted site's primary affinity and canonical agent mastery; investigation bonus requires persisted canonical investigation state; seeded roll must be derived from a persisted stable seed. Missing any required value must prevent resolution rather than silently substituting a guessed score or reward.

Pre-implementation decision checklist:
- define the versioned deterministic policy/authorized producer that supplies `SiteResolutionProfile` to `ArchiveDestroyed`, with provenance for every field; the payload/storage contract exists, but no automatic caller populates it
- define canonical agent combat attributes and stable skill-to-weapon/element mastery mappings, or explicitly narrow/remove resolver modifiers that lack canonical backing
- define investigation progress as persisted event-derived state, with replay-safe updates and a clear maximum/decay rule
- define a stable per-submission seed derivation and store its source/version before any random factor is applied
- only then add an input builder that returns a complete immutable resolver input or a typed `not_ready` result; do not default absent facts to zero/false where those defaults alter outcomes

Producer contract and acceptance criteria:
- persist the selected expedition leader as the canonical event `INITIATOR`; never substitute an optional `TARGET`
- persist ruin/outcome identifiers and structured result facts, including recovered artifact UUIDs
- emit `evidence_types=["knowledge"]` with a fixed lower-snake-case qualifier only when `outcome.success` is true and `outcome.artifacts_acquired` is non-empty
- failures and successful outcomes without recovered artifacts emit no knowledge evidence
- commit event, participants, and evidence projection atomically and replay-idempotently
- never derive outcome or evidence from `chronicle_summary`

## Dependency order for direct execution

1. Domain state and helpers in the sect aggregate.
2. ORM persistence for the new sect state.
3. Signal derivation from existing systems.
4. Thresholding, discovery, and composite identities.
5. Projection and API exposure.
6. Chronicle and UI reveal.
7. Tests and tuning.
8. Documentation synchronization.
