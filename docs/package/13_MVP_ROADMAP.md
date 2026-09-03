# MVP Roadmap

## Purpose

This roadmap defines a four-sprint path to an MVP that proves the core fantasy, technical viability, and commercial direction of Wuxia.

## Assumptions

- sprint length is two weeks
- one cross-functional team owns backend, design, and infrastructure
- the initial success condition is a playable sect loop with daily reports

## Sprint 1

### Theme

Foundations: identity, Qi loop, sect core, and baseline persistence.

### Deliverables

- player and sect persistence
- activity ingestion for walking, running, cycling, workouts
- Qi generation and basic allocation
- baseline API endpoints
- local development environment and CI foundation

### Acceptance Criteria

- a player can create or load a sect
- activity can be submitted and converted into Qi
- Qi can be allocated into at least two sinks
- database schema can be created and migrated locally
- engineers can run core tests in a consistent environment

### Risks

- auth model implemented; remaining risk is operational policy hardening (session analytics, incident response)
- schema churn before migration discipline is established
- real-world activity normalization may require later rebalancing

## Sprint 2

### Theme

Autonomous agents, relationships, and memory.

### Deliverables

- agent lifecycle implementation
- perception, evaluation, decision, and action flow
- relationship scoring and type transitions
- memory creation, replay, and decay
- event generation for training, exploration, conflict, and breakthrough

### Acceptance Criteria

- a sect-day can simulate multiple agents deterministically
- at least one relationship transition can be observed in tests
- memories affect future action scoring
- events are persisted for all meaningful agent actions

### Risks

- agent simulation performance may degrade with too-large perceptions
- relationship and memory tuning can become noisy without good thresholds

## Sprint 3

### Theme

Storytelling, reports, rival sect pressure, and cross-player interaction.

### Deliverables

- daily chronicle generation
- journal and dialogue prompt strategy
- rival sect domain model and daily event generation
- cross-player sect interaction layer for diplomacy, trade, espionage, and prestige contests
- daily report view model
- background scheduling for sect-day runs

### Acceptance Criteria

- a completed sect-day produces a readable chronicle
- rival sect events appear in daily output
- a player sect can participate in structured interaction with other players' simulations or sects without breaking deterministic state rules
- story generation is non-blocking relative to deterministic state changes
- batch jobs can run daily simulation from a scheduler entrypoint

### Risks

- Azure OpenAI cost could spike if prompt budgets are not enforced
- rival sects can feel shallow if only narrative and not systemic

## Sprint 4

### Theme

MVP hardening for production and commercial test readiness.

### Deliverables

- Azure deployment baseline
- auth and authorization
- monitoring and alerts
- onboarding documentation
- first pass retention metrics and live-ops dashboards
- event-store and outbox hardening with dead-letter operations
- daily KPI endpoint for simulation and AI-cost metrics

### Acceptance Criteria

- staging deployment works end to end
- all write endpoints are authenticated and ownership-checked
- daily simulation failures are observable and retryable
- a new engineer can set up the project in one day

### Risks

- operational polish can consume feature bandwidth
- without strong telemetry, tuning feedback will be weak

## MVP Exit Criteria

- one player can generate Qi and invest it meaningfully
- agents act autonomously and create persistent world history
- relationships and memories visibly matter
- events reliably produce readable daily reports
- Azure-hosted staging environment is stable enough for internal playtests