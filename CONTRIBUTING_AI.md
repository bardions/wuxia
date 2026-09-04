# CONTRIBUTING_AI

Compact contributor protocol for humans and AI agents.

## Source of truth

Start here before any implementation:
- docs/AI_CONTEXT.md
- docs/README.md
- .github/copilot-instructions.md

For go/no-go release checks and fast-start bootstrap details, use:
- docs/AI_CONTEXT.md (Release Readiness Checklist)
- docs/AI_CONTEXT.md (Contributor Fast-Start Pack)

## Fast-start workflow

1. Read only the three source-of-truth files above plus one task-specific architecture doc.
2. Check workspace scope with: git status --short
3. Check schema head with: .venv/bin/alembic heads
4. Run one focused test command for the touched area.
5. Update docs immediately if behavior, API, migration, or workflow changed.

## Required PR handoff format

Use this exact format in PR descriptions, session handoffs, or agent completion notes.

Task Goal and Scope
- What was requested and what was intentionally out of scope.

Changes Made
- Files changed.
- Behavioral summary of each change.

Migrations
- Added: <revision ids> or None.
- Head after change: <alembic heads output>.

Verification
- Focused tests run.
- Result summary (pass/fail and counts).
- Any warnings observed.

Risk and Rollback
- Known risks.
- No-go triggers if relevant.
- Rollback or containment notes.

Next Contributor Step
- Single highest-priority next action.

## Token-efficiency rules

- Do not restate full project context in PR text; link to docs/AI_CONTEXT.md instead.
- Keep handoff to concrete deltas only (what changed, why, verification, risk).
- Reuse the required handoff format verbatim to avoid re-deriving context structure.
