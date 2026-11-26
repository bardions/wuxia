# Daily Simulation Pipeline

## Goal

Run one deterministic sect-day as a stable pipeline:

Player Activity
-> Momentum Generated
-> Momentum Allocation
-> Agent Decisions
-> Events
-> Chronicle

Post-alpha, this same pipeline must also be able to absorb shared-world interaction pressure from other player-owned sects without splitting into a separate simulation model.

The pipeline must preserve three existing project rules:

- gameplay remains deterministic and rule-based
- event persistence is durable before downstream side effects
- Azure OpenAI is used only for chronicle text, never for simulation outcomes

Resource naming rule:

- Momentum is the canonical runtime resource for current gameplay state.
- Qi references in this document describe legacy compatibility context or conceptual lineage only.

And one post-alpha rule:

- player-to-player interaction, including PvP-flavored conflict, is resolved through the same canonical event and simulation layers rather than a detached multiplayer subsystem

## Current Implementation Snapshot

Verified on local PostgreSQL, 2026-10-19 (Sprint 1):

- `DailySimulationScheduler.enqueue` creates the unique sect-day run and its deterministic seed.
- `WorkerPlane.run_finalize_once` claims runs and invokes `DailySimulationWorker.commit_and_finalize`.
- `DailySimulationProducer.produce` now executes before the gameplay commit. Previously that boundary only changed run status and queued narration; it did not produce agent actions.
- Missing goals receive stable initial objectives based on the persisted founding role. Existing goals are preserved. All eligible agents decide through existing `evaluate` / `decide` rules, with zero noise, run-date time, stable ordering, seeded target tie-breaking, persisted goals/traits/relationships, and up to 64 prior source-linked memories.
- Supported daily actions are meditation, rest, and forge alliance. The producer calls the pure decision functions directly; `AgentSimulator` remains an optional port-based domain orchestrator, not the production entry point.
- When `alpha_history_layer_enabled` is enabled, pending player-submitted expeditions for the current sect are resolved inside the same deterministic run savepoint, using that run's `simulation_date`, before Chronicle selection. This is separate from the daily agent action slot. A completed generic sect-action expedition never creates or verifies a historical site; site creation still requires an approved canonical origin source.
- Every chosen action appends `DailyAgentActionEvent` to `world_events` through the event store's caller-owned transaction API, records its `events` projection and participants, and creates one outbox record. The payload retains action, goal, seed, decision-score, and memory-source provenance.
- Alliance actions use `RelationshipService`, including reciprocal deltas, canonical relationship changes, and the existing relationship opportunity outbox. Event-derived memory hooks materialize before gameplay commit. Meditation records practice and a training memory, not resource gains, learned skills, or cultivation advancement. Rest has no invented social or memory effect.
- A savepoint rolls back partial production before the worker can record failure. Run status becomes `chronicle_pending` and the Chronicle job commits with gameplay. Provider failure cannot roll back that commit.
- Completion processes existing relationship opportunities/story chains, then renders Chronicle/journals from canonical events and signals. Relationship signals are reconstructed as of the simulation date using the change ledger; later bond updates cannot erase earlier facts.
- Relationship jobs are scoped in SQL before claiming/limiting and expired processing leases can be reclaimed. One sect's Chronicle cannot strand another sect's jobs.

### Verified Ownership

| Responsibility | Runtime owner |
| --- | --- |
| Initial missing goals and daily state hydration | `DailySimulationProducer` |
| Rule-based action scoring and selection | `domain/agents/evaluation.py`, `decision.py` |
| Canonical action envelope and event projection | Producer + `PostgresEventStore.append_many_in_session` |
| Reciprocal bond changes and change ledger | `RelationshipService` |
| Event-derived memory candidates and persistence | `memory_hooks.py`, `MemoryMaterializationService` |
| Relationship consequences and due story steps | Existing `DailySimulationWorker` consumers |
| Fact selection and narrative rendering | `ChronicleService` / `ChroniclePipeline` |
| Retry, leases, and transaction boundaries | Scheduler, `DailySimulationWorker`, `WorkerPlane` |

```mermaid
sequenceDiagram
    participant Scheduler
    participant Worker as DailySimulationWorker
    participant Producer as DailySimulationProducer
    participant Rules as evaluate / decide
    participant DB as PostgreSQL
    participant Chronicle as ChronicleService
    Scheduler->>DB: Create unique sect-day run + seed
    Worker->>DB: Claim queued run
    Worker->>Producer: Produce inside gameplay savepoint
    Producer->>DB: Lock sect; enforce chronology; check stable event IDs
    Producer->>Rules: Goals + traits + bonds + prior memories + day time
    Rules-->>Producer: Supported action + scores
    Producer->>DB: World event + projection + participants + effects + memories + outbox
    Worker->>DB: Commit gameplay + chronicle_pending + Chronicle job
    Worker->>DB: Consume relationship opportunities / due story steps
    Worker->>Chronicle: Committed events + memory / as-of bond signals
    Chronicle-->>Worker: Fact-based prose (templates or optional LLM)
    Worker->>DB: Persist one Chronicle and linked journals
```

### Replay And Proof

- Action and event identities derive from sect, date, and agent. Relationship rows, change-ledger entries, memory rows, and outbox entries have stable identities. Existing events are checked before a new decision is made.
- The sect row lock serializes production. Later days wait for earlier uncommitted runs; new backdated production behind a committed later day is rejected. Already-materialized days remain replayable. This is a guard, not a historical state-rebuild engine.
- `tests/integration/test_daily_world_postgres.py` runs on a migrated PostgreSQL database with an outer rollback transaction, not ORM stubs. It provisions the real five-member founding roster at zero Momentum, executes the worker completion boundary for Days 1, 2, and 3, and checks five action events/day, canonical world records, reciprocal relationship history, source-linked memories reaching Chronicle input, and one persisted Chronicle per run.
- The same suite checks unchanged replay IDs/state, identical canonical facts from the same state/seed, rollback after partial writes, Chronicle failure after gameplay commit, fresh-session narration recovery, chronological rejection, date-correct bond signals, cross-sect job isolation, and expired-lease recovery. Narration uses the real deterministic pipeline with `allow_llm=False`; this is not a live-provider or deployed-worker proof.
- Example invocation, with required application settings configured: `POSTGRES_INTEGRATION_URL="$DATABASE_URL" .venv/bin/pytest tests/integration/test_daily_world_postgres.py -q`.

Scope limits: initial goals are persisted and influence decisions, but daily goal advancement/completion is not wired. Skill practice progression, breakthroughs, combat outcomes, resource production/settlement, and broader autonomous world activity remain outside this bounded producer. The three-day result proves the offline causal loop exists, not that long-term variety, balance, or retention is proven. No migration is required; head remains `2026_10_14_0034`.

Target architecture (next-phase direction):

- `DailySimulationOrchestrator` and explicit step services remain the desired decomposition for clearer scaling, ownership, and testability.

Current runtime is centered in `DailySimulationWorker` and uses a two-phase completion:

1. deterministic daily production and effects commit with run state `chronicle_pending`
2. chronicle and journal generation runs as retryable completion work

Implemented entry points:

- `commit_deterministic_result(...)`
- `complete_run_outputs(...)`
- `process_pending_chronicle_completions(...)`

This keeps deterministic state commits independent from narrative generation success.

## Architecture

### Control Flow (Target Architecture)

The daily pipeline is orchestrated by one application service:

- `DailySimulationOrchestrator`

It coordinates six step services in a fixed order:

1. `PlayerActivitySettlementService`
2. `QiGenerationService`
3. `QiAllocationService`
4. `AgentDecisionService`
5. `EventMaterializationService`
6. `ChronicleService`

Each step writes its durable result before the next step begins. That gives replayability, auditability, and partial rerun control.

### Recommended Module Layout (Target Architecture)

Add an application layer for orchestration-only code:

```text
src/wuxia/application/
  simulation/
    orchestrator.py
    services.py
    scheduler.py
    dto.py
    locks.py
```

Layer boundaries:

- `domain/`: pure rules for Qi, agents, relationships, skills, memories
- `application/`: pipeline orchestration, batching, idempotency, retries
- `infrastructure/`: database repositories, outbox dispatch, storyteller client, scheduler entrypoints
- `api/`: admin or observability endpoints only

### Core Runtime Components (Target Architecture)

#### 1. Activity Settlement

Consumes player activities recorded during the real-world day.

Responsibilities:

- load unsettled `activities` for one simulation date
- validate each activity is eligible exactly once
- group activities by sect and player
- produce activity settlement records for the day

Outputs:

- settled activity batch
- per-sect activity totals
- idempotent settlement marker

#### 2. Qi Generation

Transforms settled activities into sect Qi.

Responsibilities:

- apply deterministic conversion rules from activity -> Qi
- compute per-activity and per-player contributions
- produce sect daily Qi totals
- write a Qi ledger entry for the simulation date

Outputs:

- `qi_generated_total`
- contribution breakdowns for balancing and analytics

#### 3. Qi Allocation

Distributes generated Qi into sect budgets before agents act.

Recommended buckets:

- reserve: protects sect from volatility
- operations: supports passive upkeep and maintenance
- development: building upgrades and sect growth
- agent_pool: fuels actions that consume sect resources
- emergency: optional override when threats or deficits exist

Responsibilities:

- inspect sect state, deficits, active buildings, recent threats
- apply deterministic allocation policy
- persist allocation decisions for the day

Outputs:

- `QiAllocationPlan`
- available action budget for downstream agent execution

#### 4. Agent Decisions

Runs the existing perceive -> evaluate -> decide -> act loop for eligible agents.

Responsibilities:

- load agents in sect order with stable sorting
- build perception from current sect state, relationships, memories, Qi allocation, and recent events
- execute `AgentSimulator.tick(agent)`
- collect emitted actions and action results
- apply local post-action domain updates such as skill XP, relationship deltas, and memory creation

Important rule:

- agent order must be deterministic for a given date and sect, for example by `(cultivation_stage DESC, created_at ASC, id ASC)`

Outputs:

- action intents
- action execution results
- per-agent tick audit trail

Post-alpha extension:

- agent decisions may include counterparty pressure from player-owned sects as well as NPC factions
- rivalry, diplomacy, espionage, and prestige-contest context should feed the same perception and decision layers

#### 5. Event Materialization

Turns action results into canonical events and pushes them through the event-sourcing path.

Responsibilities:

- map actions to domain events
- append `world_events`
- enqueue `event_outbox`
- update projections such as `events`, relationship effects, memory effects, and future read models

Important rule:

- no chronicle generation happens inline with event writes

Post-alpha rule:

- inter-player rivalry and PvP-flavored events still materialize through the same canonical append path
- sect-evolution consequences, school pressure, and public recognition should be downstream from those committed events

Outputs:

- durable world events
- pending outbox rows
- updated projections

#### 6. Chronicle

Produces narrative summaries from already-persisted events.

Responsibilities:

- gather the day’s notable projected events per sect
- rank and cluster them into chronicle-worthy story beats
- call `infrastructure/ai/storyteller.py` asynchronously
- persist chronicle/story rows without mutating gameplay state

Important rule:

- if the storyteller fails, the pipeline still succeeds and a retryable chronicle job remains pending

Outputs:

- daily chronicle entries
- token/cost metadata

## Service Design

### Orchestrator

```python
class DailySimulationOrchestrator:
    async def run_for_date(self, simulation_date: date) -> DailySimulationResult: ...
    async def run_sect_day(self, sect_id: UUID, simulation_date: date) -> SectDayResult: ...
```

Responsibilities:

- acquire singleton run lock
- enumerate active sects
- execute sect-days sequentially or with bounded concurrency
- store run status, metrics, and failure details
- trigger chronicle dispatch after durable event persistence

Implemented status lifecycle:

- `queued`
- `running`
- `chronicle_pending`
- `completed`
- `failed`

### Step Services

```python
class PlayerActivitySettlementService:
    async def settle(self, sect_id: UUID, simulation_date: date) -> SettledActivities: ...


class QiGenerationService:
    def generate(self, settled: SettledActivities) -> QiGenerationResult: ...


class QiAllocationService:
    def allocate(self, snapshot: SectSnapshot, generated_qi: float) -> QiAllocationPlan: ...


class AgentDecisionService:
    async def simulate_sect(self, context: SectSimulationContext) -> AgentSimulationBatch: ...


class EventMaterializationService:
    async def persist_batch(self, batch: AgentSimulationBatch) -> EventBatchResult: ...


class ChronicleService:
    async def create_daily_chronicle(self, sect_id: UUID, simulation_date: date) -> ChronicleResult: ...
```

### Supporting Infrastructure Services

- `SimulationRunRepository`: tracks started/completed/failed daily runs
- `SimulationLockService`: PostgreSQL advisory lock wrapper
- `OutboxDispatcher`: publishes pending outbox rows after event commit
- `ChronicleCandidateSelector`: ranks notable events before LLM narration
- `DailyMetricsService`: emits timing, counts, and failure metrics

Implemented persistence artifacts after completion:

- one `daily_chronicles` row per run
- up to one `agent_journals` row per agent per run (unique constraint)

## Data Contracts

### DailySimulationContext

Contains immutable inputs for one sect-day:

- `sect_id`
- `simulation_date`
- `settled_activities`
- `generated_qi`
- `allocation_plan`
- `recent_event_window`

### DailySimulationResult

Contains pipeline outputs:

- run status
- per-sect counts
- Qi generated and allocated totals
- actions executed
- events persisted
- chronicle success or retry pending
- timings per stage

## Job Scheduler

### Recommended Scheduling Model

Use an external scheduler to launch a dedicated worker process once per simulation day.

Recommended production shape:

- Azure Container Apps Job, Kubernetes CronJob, or host cron
- entrypoint command: `python -m wuxia.application.simulation.scheduler --date YYYY-MM-DD`

Do not run the daily scheduler inside FastAPI web workers. In-process schedulers will double-run in multi-replica deployments and complicate shutdown semantics.

### Execution Policy

One top-level job per real-world day:

- acquires global advisory lock for `simulation_date`
- creates or resumes a `simulation_runs` record
- processes sects with bounded concurrency, for example 4 to 8 sects at once
- leaves chronicle generation in a separate retryable stage when LLM calls fail

### Retry Policy

- activity settlement: safe to retry with idempotency keys
- Qi generation/allocation: safe to retry when keyed by `(sect_id, simulation_date)`
- agent simulation: retry only from the start of the sect-day if event persistence did not commit
- chronicle generation: independently retryable because it is side-effect-free for gameplay state
- chronicle completion retries are driven by outbox status and `next_retry_at`

### Failure Model

- if one sect-day fails, mark that sect failed and continue with the rest when business policy allows
- if the global lock cannot be acquired, exit cleanly because another worker is active

## Post-Alpha Shared-World Extension

Shared-world interaction should enter the daily pipeline as deterministic input pressure, not as a separate runtime.

Examples:

- diplomacy request from another player-owned sect
- espionage incident traced to another player-owned sect
- public prestige contest with another player-owned sect
- PvP-flavored retaliatory conflict chain

Recommended placement:

1. load inbound inter-sect interactions before sect-day simulation
2. project them into agent tasks, relationship pressure, and institutional tension
3. materialize resulting events through the same event/outbox path
4. let chronicles, gossip, and sect evolution reflect the consequences afterward

Canonical progression naming rule:

- cultivation levels and mastery-path tiers remain canonical in simulation state
- culture packs localize them only when rendering UI and narrative surfaces
- if event persistence succeeds but chronicle fails, mark chronicle pending and finish the run as `completed_with_warnings`

Outbox completion row behavior:

- processing failure increments retry count and schedules backoff
- exceeding retry limit moves row to `dead_letter`
- admin requeue can return dead-letter rows to `pending`

### Suggested Scheduler Entrypoint

```python
async def main(simulation_date: date) -> int:
    async with simulation_lock.for_date(simulation_date):
        run = await run_repo.start(simulation_date)
        try:
            result = await orchestrator.run_for_date(simulation_date)
            await run_repo.complete(run.id, result)
            return 0
        except Exception as exc:
            await run_repo.fail(run.id, str(exc))
            raise
```

## Sequence Diagrams

### 1. Daily Run

```mermaid
sequenceDiagram
    autonumber
    participant Scheduler
    participant Orchestrator
    participant Activity as ActivitySettlementService
    participant QiGen as QiGenerationService
    participant QiAlloc as QiAllocationService
    participant Agent as AgentDecisionService
    participant EventSvc as EventMaterializationService
    participant Chronicle as ChronicleService

    Scheduler->>Orchestrator: run_for_date(simulation_date)
    Orchestrator->>Activity: settle(sect_id, simulation_date)
    Activity-->>Orchestrator: SettledActivities
    Orchestrator->>QiGen: generate(settled)
    QiGen-->>Orchestrator: QiGenerationResult
    Orchestrator->>QiAlloc: allocate(snapshot, generated_qi)
    QiAlloc-->>Orchestrator: QiAllocationPlan
    Orchestrator->>Agent: simulate_sect(context)
    Agent-->>Orchestrator: AgentSimulationBatch
    Orchestrator->>EventSvc: persist_batch(batch)
    EventSvc-->>Orchestrator: EventBatchResult
    Orchestrator->>Chronicle: create_daily_chronicle(sect_id, simulation_date)
    Chronicle-->>Orchestrator: ChronicleResult
    Orchestrator-->>Scheduler: DailySimulationResult
```

### 2. Agent Decision Slice

```mermaid
sequenceDiagram
    autonumber
    participant AgentSvc as AgentDecisionService
    participant Perception
    participant Simulator as AgentSimulator
    participant ActionSink
    participant Domain

    AgentSvc->>Perception: build_perception(agent_id, sect_id)
    Perception-->>AgentSvc: Perception
    AgentSvc->>Simulator: tick(agent)
    Simulator->>Simulator: evaluate(perception)
    Simulator->>Simulator: decide(evaluation)
    Simulator->>ActionSink: emit(action)
    ActionSink-->>Simulator: ActionResult
    Simulator-->>AgentSvc: TickResult
    AgentSvc->>Domain: apply post-action updates
    Domain-->>AgentSvc: updated skills/memories/relationships
```

### 3. Event To Chronicle Flow

```mermaid
sequenceDiagram
    autonumber
    participant EventSvc as EventMaterializationService
    participant Engine as EventSourcingEngine
    participant Store as EventStore
    participant Outbox as EventOutbox
    participant Projector
    participant Chronicle as ChronicleService
    participant Storyteller

    EventSvc->>Engine: append_many_and_publish(events)
    Engine->>Store: append_many(events)
    Engine->>Outbox: enqueue(events)
    Engine->>Projector: publish_many(events)
    Projector-->>Chronicle: notable event candidates
    Chronicle->>Storyteller: generate_story(event_cluster)
    Storyteller-->>Chronicle: narrative text
    Chronicle-->>EventSvc: story persisted
```

## Operational Conventions

- use UTC simulation dates and explicit day windows
- make every stage idempotent by `(sect_id, simulation_date)` or `(activity_id)`
- store per-stage durations and record counts for observability
- keep chronicle generation async and decoupled from state mutation
- prefer append-only ledgers for Qi and events so balancing can be audited later

## Scalability Notes

- shard by `sect_id` first; the sect-day is the natural unit of parallelism
- keep the agent decision phase bounded; avoid loading every sect into memory at once
- use outbox-driven projection and chronicle retries instead of inline network calls
- add a `simulation_runs` table before production rollout to support resume, replay, and ops tooling