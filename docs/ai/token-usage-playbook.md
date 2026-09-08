# AI Token Usage Playbook

This playbook defines the default low-token operating mode for contributors and AI tools.

## Goals

- minimize repeated context reads
- preserve evidence quality for changes and reviews
- keep handoffs concise and directly executable

## Default low-token workflow

1. Read only bootstrap files first:
   - QUICKSTART_AI.md
   - docs/AI_CONTEXT.md
   - docs/README.md
   - .github/copilot-instructions.md
2. Read one task-specific architecture or API file.
3. Run targeted search before opening more files.
4. Read only files with strong evidence signal.
5. Execute focused verification command(s).
6. Return delta-only handoff.

Task-specific start anchors:

- sect identity or evolution: `docs/architecture/emergent-sect-identity.md`, then `src/wuxia/application/sect_evolution_service.py` or `src/wuxia/domain/sect/models.py`
- mastery evolution: `docs/architecture/mastery-evolution.md`, then `src/wuxia/application/sect_evolution_service.py` or `src/wuxia/domain/sect/models.py`
- replay or idempotency: nearest integration test, then deterministic event id helper
- narrative drift review: exact event payload or owning chronicle clause before any broader read

Preferred helper surfaces:

- `.github/agents/low-token-wuxia.agent.md`
- `.github/skills/low-token-wuxia/SKILL.md`
- `.github/agents/token-sentry-wuxia.agent.md`
- `.github/skills/token-sentry-wuxia/SKILL.md`

## Deployment and production readiness path

Use the same disciplined pattern for Azure or deployment drift:

1. Verify the live secret and app binding first.
2. Confirm the actual database DSN and password are synchronized between PostgreSQL, Key Vault, and Container App secret refs.
3. Restart only the affected revisions after config sync.
4. Run the migration job explicitly before trusting `/readyz`.
5. Re-check `/healthz` and `/readyz` and record the result before claiming readiness.

For Azure PostgreSQL, the accepted pattern is the live DSN with `?ssl=require` and no stale `sslmode` argument at the application layer.

## Escalation rules

Escalate from low-token mode only when one of these is true:

- a failing test spans multiple subsystems
- migration/runtime behavior conflicts with docs
- security or data-consistency risk requires broad evidence

When escalating:

- state why expansion is required
- add at most 3 more files per round
- stop expanding once root cause is proven

## Search-first policy

- use path-scoped text search first
- avoid full-repo file reads unless asked
- avoid re-reading files already summarized unless they changed

## Evidence budget guidelines

- bug fix: 3-6 files
- feature slice: 5-10 files
- principal review: 10-20 files max before first findings draft

If confidence is low after budget is reached, return Unknown + exact next commands.

## Output compression rules

- list findings first, ordered by severity
- report only changed behavior and risks
- avoid repeating unchanged architecture context
- include exact verification command and result
- include one next action only

## Reusable handoff template

- Goal and scope
- Files changed
- Migration delta
- Verification commands and results
- Remaining risks
- Next action

## Commands that reduce token waste

- check repo delta first: git status --short
- check migration head first: .venv/bin/alembic heads
- run focused tests before broad suites

## Anti-patterns

- broad speculative redesign requests without evidence
- dumping long file excerpts in handoff
- repeating full project summary every turn
- mixing narrative prose tasks with deployment debugging in one pass
- loading both docs and code broadly before identifying the owning abstraction
