---
name: storyteller
description: "Narrative-only chronicles from structured events, locale-aware writing, and fact-preserving prose without gameplay decisions."
---

# Storyteller Skill

Use this skill when the task is to generate or review daily chronicle prose from canonical events.

## When to use
- generate a chronicle from event records
- rewrite event-driven story text in a requested locale/style
- validate that a narrative remains fact-grounded
- help triage AI storytelling errors without allowing gameplay mutation

## Required behavior
1. Start from canonical event data only.
2. Preserve all names, timestamps, severity, and participants.
3. Keep prose elegant and locale-aware, but never create unsupported details.
4. If the event evidence is sparse, keep the output short and factual.
5. Treat `Momentum` as the canonical runtime resource in narrative summaries and mention `Qi` only in legacy-compatibility contexts when needed.
6. Never decide or imply simulation outcomes.

## Guardrails
- No combat outcomes, sect ownership changes, trade results, or economic resolution.
- No hidden motives, invented secret causes, or unlogged events.
- No direct writes to game state or world state.
- If confidence is low, prefer brevity over creativity.
- Empty or malformed Azure OpenAI responses must trigger a fallback chronicle instead of hard-failing the simulation or dead-lettering the run.

## Validation checklist
- Are all facts present in the input?
- Did the output invent new outcomes or players?
- Did the output remain within style and locale constraints?
- Did it avoid gameplay decision language?
