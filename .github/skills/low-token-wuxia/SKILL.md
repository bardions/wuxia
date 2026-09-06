---
name: low-token-wuxia
description: "Use when you need a minimal-context investigation or implementation workflow in Wuxia: search-first debugging, owning-file-first feature work, replay/idempotency checks, or concise cross-tool handoffs."
---

# Low Token Wuxia Skill

Use this skill when the task should be completed with the smallest evidence budget that still supports a correct change.

## When to use
- debug one failing test or behavior without broad repo scans
- implement a focused feature slice in an existing subsystem
- validate replay/idempotency or migration-sensitive behavior
- prepare a delta-only handoff for another contributor or AI tool

## Required behavior
1. Start from one concrete anchor: failing test, endpoint, symbol, workflow job, or owning doc.
2. Search before reading; open only the owning file plus the nearest dependent file when needed.
3. Use evidence rounds of at most 3 files before making an edit or reporting Unknown.
4. Prefer the nearest executable validation after the first edit.
5. Keep handoff output delta-only: scope, changed files, verification, risk, next action.
6. For sect identity work, start in `src/wuxia/application/sect_evolution_service.py` or `src/wuxia/domain/sect/models.py`.
7. For replay/idempotency work, start in the nearest integration test or deterministic id helper.

## Guardrails
- No broad repo mapping by default.
- No rereading summarized files unless they changed or a local ambiguity remains.
- No speculative redesign when local evidence is enough.
- No final claim without one focused validation step if the environment supports it.

## Validation checklist
- Did you start from the owning abstraction or failing test?
- Did you limit reads to evidence-bearing files?
- Did you validate immediately after the first substantive edit?
- Is the final handoff delta-only and executable?
