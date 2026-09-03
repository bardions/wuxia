---
name: causal-audit
description: "Review memory, goal, relationship, and story-chain causality to ensure narratives remain grounded in canonical state and never invent hidden causes."
---

# Causal Audit Skill

Use this skill when the task is to review whether narrative or system behavior is supported by real causal state.

## When to use
- debug story-chain or memory regressions
- audit goal-pressure and relationship-driven future events
- validate narrative summaries against canonical facts
- review whether AI output invents unsupported motives or outcomes

## Required behavior
1. Trace each claim to an actual event, memory, goal, or relationship state.
2. Distinguish supported causality from poetic or speculative language.
3. Prefer uncertainty and reduction over invention.
4. Compare generated outputs to the canonical event stream before approving them.
5. Check that resource language matches the Momentum-first contract, with `Qi` only appearing as deprecated compatibility context when explicitly required.

## Guardrails
- No unsupported cause creation.
- No narrative fill-in for missing root events.
- No AI permission to mutate world state or game outcomes.
- No claims of secret motives without recorded evidence.

## Validation checklist
- Is there an explicit root event or state source for the claim?
- Did the output invent outcomes or relationships not present in state?
- Does the narrative remain aligned with the event graph?
- Is the causal claim supported by memory, goals, or relationship evidence?
