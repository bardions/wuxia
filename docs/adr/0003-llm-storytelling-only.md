# ADR-0003: LLMs Are Used for Storytelling Only

**Status:** Accepted  
**Date:** 2026-09-01  
**Deciders:** Lead Architect

## Context

Chronicles of the Unknown is a game with deterministic simulation logic (Qi calculation, agent behaviour, event generation). It also produces narrative text to enrich the player experience.

There is pressure to simplify development by routing gameplay decisions through LLMs.

## Decision

**LLMs (Azure OpenAI) are permitted only in `infrastructure/ai/storyteller.py`.**  
They are used exclusively to convert structured event data into narrative prose.  
They must never influence gameplay state, agent decisions, Qi calculations, or event outcomes.

## Rationale

| Concern | Using LLM for gameplay | Not using LLM |
|---------|----------------------|---------------|
| Determinism | ❌ Non-deterministic outcomes | ✅ Reproducible |
| Cost | ❌ Every decision billed | ✅ Only narrative calls |
| Latency | ❌ 200–2000ms per decision | ✅ Sub-millisecond |
| Testability | ❌ Cannot unit-test | ✅ Full unit coverage |
| Cheating surface | ❌ Prompt injection alters game state | ✅ Narrative only |
| Player trust | ❌ Unpredictable game feel | ✅ Consistent mechanics |

## Enforcement

- The `storyteller.py` module is the **single LLM boundary** in the codebase.
- CI lint rule: no `openai` or `azure` imports outside `infrastructure/ai/`.
- Story generation is **always async** and **always fails gracefully** — a failed LLM call must not block event persistence.
- Prompts must never include game balance numbers, Qi totals, or player identifiers.

## Consequences

- All gameplay logic is pure Python, fully testable without mocks.
- Azure OpenAI costs scale only with story generation volume, not simulation ticks.
- Future LLM providers can be swapped by replacing `storyteller.py` only.
