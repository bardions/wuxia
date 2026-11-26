# Wuxia Copilot Instructions

Canonical AI policy: `docs/ai/wuxia-ai-operating-contract.md`. Read it when the task involves AI, narrative, prompts, agents, or skills.

## Core Invariants
- **0% Gameplay Authority for AI (ADR-0003)**: LLMs generate localized chronicle and journal prose from committed events only. Simulation, combat, economy, and ownership transitions are 100% deterministic code.
- **Resource Standard**: `Momentum` is the canonical runtime sect resource. `Qi` is legacy/compatibility-only.
- **Architecture Boundaries**: Follow FastAPI + SQLAlchemy async + PostgreSQL + outbox event sourcing. Migrations are forward-only and idempotent.
- **Story-Chain Pipeline**: Root event -> relationship pressure -> memory/goal influence -> scheduled steps -> materialized events -> chronicle summary. Chroniclers must consume facts, never invent missing causes.
- **Culture & Presentation**: Culture packs and localization are strictly presentation-only.
- **Sect History Evidence**: Interpretations derive only from deterministic, structured canonical event and participant/memory provenance. Never use prose/model output as evidence; preserve competing supported readings as contested, and do not infer gameplay or schism consequences.
- **Historical Sites**: Only qualifying structured canonical events from approved source families create sites; expeditions only discover/visit existing sites and never spawn them. The player selects eligible expedition rosters; the server validates ownership. Follow the per-family predicates and private-by-default evidence visibility in `docs/architecture/historical-sites-discoveries-and-expeditions.md`; never infer missing source facts.

## Verification & Execution Standards
- **Virtual Environment**: Always use repo `.venv` (`.venv/bin/pytest`).
- **Targeted Verification**: Run the smallest relevant test suite before claiming completion.
- **Replay & Idempotency**: All event outbox dispatches and simulation runs must be idempotent and replay-safe.

## AI Agents & Workflows
- **Narrative & Audit**: Use `storyteller` for chronicle rendering and `narrative-audit` for causal/fact validation.
- **Sect Identity & Progression**: Use the owning deterministic domain service first; use `sect-evolution` or `sect-specialization` only for design review.
- **History Interpretation**: Start with `src/wuxia/domain/sect/evidence.py`, `docs/architecture/emergent-sect-identity.md`, and `.github/skills/sect-evolution/SKILL.md`; the owner-scoped evolution API and Sect Evolution UI expose the current bounded Memory interpretation without resolving contested candidates.
- **Historical Sites & Expeditions**: Start with `docs/architecture/historical-sites-discoveries-and-expeditions.md` and `.github/skills/post-alpha-shared-world/SKILL.md`; distinguish the pure ruins resolver from production persistence/materialization.
- **Figma & Frontend**: Route Figma work to the focused `.github/skills/figma-*/SKILL.md`; preserve `docs/design/figma-ai-feature-brief.md`, `docs/design/frontend-handoff-map.md`, and the current API/auth contracts. Figma is a visual reference, not gameplay authority.
- **Ops & Deployment**: Use `wuxia-ops` for Postgres, migrations, and Azure Container Apps troubleshooting.
- **Token Efficiency**: Use `token-sentry-wuxia` for bounded evidence rounds (max 2 files/round) and delta-only handoffs.

## Context Handoff Format
- Keep handoffs delta-only: Goal, Changed Files, Verification Result, Remaining Risk, Next Action.
