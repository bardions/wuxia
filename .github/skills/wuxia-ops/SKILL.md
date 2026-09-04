---
name: wuxia-ops
description: "Use when: validating migrations, local Postgres integration, scheduler mode changes, Azure deployment checks, or debugging runtime regressions in the Wuxia project."
---

# Wuxia Operations Skill

This skill is for operational work on the Wuxia codebase.

## Use this skill when
- the task involves local setup and integration verification
- a migration or schema change may affect Postgres behavior
- the scheduler or run ledger is being refactored
- deployment plumbing or Azure Container Apps instructions need review
- the repo needs a low-risk, evidence-driven workflow for bug investigation
- memory retention, relationship event hooks, or future-story influence regressions need validation
- story-chain causality, scheduled consequence steps, multi-day arc validation, or event-store lineage issues need validation
- a design change introduces relationship, memory, or goal pressure into future narrative generation and needs deterministic proof
- a design change adds a new culture pack or locale data and must verify that the config changes remain presentation-only and do not alter game rules or outcomes
- a design change introduces player-vs-player or sect-vs-sect interaction and must preserve the canonical event model while making the interaction legible through culture-aware rendering and diplomacy/trade/escalation events
- simulation execution, run finalization, outbox processing, and chronicle completion need dedicated worker-plane operationalization

## Required workflow
1. Gather a minimal, root-cause-oriented read of the affected area.
2. Prefer a failing targeted test or a minimal reproduction.
3. Apply the smallest fix consistent with project architecture.
4. Verify with the narrowest relevant command.
5. Update the relevant docs when behavior or setup assumptions change.
6. If the task changes workflow, contracts, deployment expectations, or operational behavior, also update the matching guidance in `.github/agents/` and `.github/skills/` so the repo keeps a single source of truth.
7. For story chains, validate that generated steps are deterministic, idempotent, and causally linked back to the root event before claiming completion.
8. For worker-plane work, follow `docs/architecture/worker-execution-plane-closed-alpha.md` and prove lease, retry, dead-letter, and crash recovery behavior.
9. Use token-budget rounds: search first, then open only evidence-bearing files; expand by at most 3 files per round unless escalation is necessary.
10. Keep completion notes delta-only and include unknowns with exact commands when evidence is incomplete.

## Safety rules
- Keep AI in storytelling layers, not gameplay state transitions.
- Preserve tenant and sect ownership boundaries.
- Keep migration behavior deterministic and compatible with existing forward-only policy.
- Do not broad-scope unrelated refactors while fixing a production issue.
- No silent retry loops: all retryable work must persist `last_error`, `retry_count`, and `dead_lettered_at` before escalating to dead-letter state.
- Outbox and story-chain materialization must be idempotent; repeated processing of the same identity must not create duplicate chain rows or duplicate world events.
- Dead-letter rows require explicit admin replay or repair; they are not reprocessed automatically.
- AI may narrate only committed facts from the canonical event stream; it must not invent missing causes, mechanics, or outcomes.
- Advisory locks are for singleton loop guards only; row claims must use transactional leasing with `FOR UPDATE SKIP LOCKED`.

## Verification commands
- Unit/scheduler checks: `.venv/bin/python -m pytest tests/unit/application -q`
- Local Postgres integration: `.venv/bin/python -m pytest tests/integration/test_relationship_system_postgres.py -q`
- Migration validation: `.venv/bin/python -m alembic upgrade head`
