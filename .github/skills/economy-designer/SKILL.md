---
name: economy-designer
description: "Use for deterministic economy design, cost-model tuning, and culture-neutral resource adaptation without changing the simulation architecture."
---

# Economy Designer Skill

Use this skill when the task is to review or design economy systems, resource scaling, or cost-model changes.

## When to use
- replace a culturally specific resource with a neutral model
- tune daily generation and action cost curves
- review anti-inflation and growth scaling rules
- preserve architecture compatibility while adjusting the player economy

## Required behavior
1. Keep the current architecture and event pipeline intact.
2. Treat `Momentum` as the canonical runtime resource and keep `Qi` as deprecated compatibility-only data.
3. Prefer capped, deterministic percentage-based systems when the design is player-facing.
4. Maintain compatibility with daily activity generation and sect action consumption.
5. Preserve culture-neutral semantics even when the presentation layer changes by locale.
6. Keep sect specialization separate from economics: it can influence emphasis and narrative tone, but not create a new resource loop or hidden balance mechanic.

## Guardrails
- No hidden currencies or unbounded progression loops.
- No culture-specific gameplay mechanics.
- No system redesign that breaks existing event or story-chain determinism.
- No permission to mutate simulation state outside the resource model itself.

## Validation checklist
- Does the design fit the current simulation and event architecture?
- Is the new model capped and anti-inflationary?
- Does it remain presentation-neutral across Eastern and Western styles?
- Does it preserve deterministic daily generation and sect action behavior?
- Are action previews and mutation retries backed by the same server rules and a durable idempotency boundary?
