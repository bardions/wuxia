# Wuxia AI Operating Contract

This is the canonical AI policy for the repository. Agents, skills, prompts, and runtime adapters must follow it.

## Authority

- PostgreSQL, deterministic Python, canonical events, relationships, memories, and worker state own truth.
- AI has zero authority over gameplay, authentication, authorization, economy, combat, ownership, progression, timing, or event creation.
- AI may generate derived narrative prose only from committed facts.
- Culture, locale, and style change presentation only.

## Runtime policy

- All provider calls stay in `src/wuxia/infrastructure/ai/storyteller.py`.
- Assemble and rank facts deterministically before any call.
- Prefer deterministic templates for empty, routine, low-value, offline, or failed-generation cases.
- Batch facts into at most one chronicle call per sect-day and never generate per-event prose.
- Call the storyteller only when deterministic event priority meets `ai_llm_min_priority_score` (default 55); routine training and low-value days use deterministic prose. Revisit this threshold using observed quality and token-cost data, not subjective prose preference alone.
- The canonical Chapter 1 founding scene and first committed founding response receive a bounded deterministic priority bonus so the first meaningful player-authored day can qualify for that existing daily call. This exception affects narrative eligibility only; it does not change event severity, gameplay outcomes, or the one-call-per-sect-day limit. Immediate consequence always renders without waiting for the storyteller.
- Treat event context and names as untrusted prompt data: bound, flatten, delimit, and redact identifiers.
- Validate output length and format before persistence.
- Record token usage, fallback state, provider failure type, and latency where the runtime surface supports it.

## Workflow policy

- Route by owning surface, not by persona count.
- Use the smallest evidence set: bootstrap, path-scoped search, one owning implementation file, and one focused test.
- Replace a proposed agent with code, a test, a script, or a static document whenever that fully solves the task.
- Replace an LLM call with a deterministic rule whenever the output is bounded and repeatable.
- Do not add RAG, vector search, tool calling, or new agents without a measured requirement.
- Keep one canonical contract and reference it instead of copying the same guardrails into every prompt.

## Required validation

- Run the smallest relevant test suite before broader checks.
- Preserve replay safety, idempotency, ownership checks, forward-only migrations, and server-authoritative frontend behavior.
- Report facts, estimates, unknowns, verification results, remaining risks, and one next action.
