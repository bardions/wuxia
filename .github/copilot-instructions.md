# Wuxia Copilot Instructions

Canonical AI policy: `docs/ai/wuxia-ai-operating-contract.md`. Read it when the task involves AI, narrative, prompts, agents, or skills.

## Core Invariants
- **0% Gameplay Authority for AI (ADR-0003)**: LLMs generate localized chronicle and journal prose from committed events only. Simulation, combat, economy, and ownership transitions are 100% deterministic code.
- **Resource Standard**: `Momentum` is the canonical runtime sect resource. `Qi` is legacy/compatibility-only.
- **Architecture Boundaries**: Follow FastAPI + SQLAlchemy async + PostgreSQL + outbox event sourcing. Migrations are forward-only and idempotent.
- **Story-Chain Pipeline**: Root event -> relationship pressure -> memory/goal influence -> scheduled steps -> materialized events -> chronicle summary. Chroniclers must consume facts, never invent missing causes.
- **Culture & Presentation**: Culture packs and localization are strictly presentation-only.

## Verification & Execution Standards
- **Virtual Environment**: Always use repo `.venv` (`.venv/bin/pytest`).
- **Targeted Verification**: Run the smallest relevant test suite before claiming completion.
- **Replay & Idempotency**: All event outbox dispatches and simulation runs must be idempotent and replay-safe.

## AI Agents & Workflows
- **Narrative & Audit**: Use `storyteller` for chronicle rendering and `narrative-audit` for causal/fact validation.
- **Sect Identity & Progression**: Use the owning deterministic domain service first; use `sect-evolution` or `sect-specialization` only for design review.
- **Ops & Deployment**: Use `wuxia-ops` for Postgres, migrations, and Azure Container Apps troubleshooting.
- **Token Efficiency**: Use `token-sentry-wuxia` for bounded evidence rounds (max 2 files/round) and delta-only handoffs.

## Context Handoff Format
- Keep handoffs delta-only: Goal, Changed Files, Verification Result, Remaining Risk, Next Action.
