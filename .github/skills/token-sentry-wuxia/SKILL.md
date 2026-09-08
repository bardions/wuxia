---
name: token-sentry-wuxia
description: "Use when work must stay within a strict context budget: evidence-first debugging, narrow feature slices, migration-safe edits, and compressed verification handoffs."
---

# Token Sentry Wuxia Skill

Use this skill to reduce token usage while preserving deterministic correctness.

## When to use
- the task scope is local but the repo context is large
- previous attempts consumed too many tokens without converging
- the user asks for low-token execution or compact handoffs
- you need migration/replay/API fixes with evidence-first discipline
- production readiness is blocked by Azure secret drift, stale DB URL values, or a failed migration path that requires a tight context budget

## Required workflow
1. Load only: QUICKSTART_AI.md, docs/AI_CONTEXT.md, docs/README.md, and one owning file.
2. Run path-scoped search before opening any additional files.
3. Add at most 2 files per evidence round.
4. Make one minimal patch set, then run one focused verification command.
5. If verification fails, form one root-cause hypothesis and iterate once.
6. Conclude with delta-only handoff:
   - Goal
   - Changed files
   - Verification command and result
   - Remaining risk
   - Next action

## Guardrails
- Avoid re-reading files unless they changed or ambiguity remains.
- Avoid full-suite tests unless a focused suite is unavailable.
- Avoid multi-feature edits in one pass.
- Prefer schema-compatible fixes over broad refactors.

## Optimization checklist
- Did you start from one concrete anchor?
- Did you keep each evidence round <= 2 files?
- Did you validate immediately after the first edit?
- Is the handoff 5 lines and delta-only?
