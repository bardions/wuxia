# AI Storyteller

## Goal

Convert a daily list of structured sect events into one localized daily sect chronicle.

Inputs:

- ordered event list
- optional participant names
- requested writing style
- requested locale

Output:

- one chronicle text block for the day
- token usage for cost tracking
- style and locale metadata

The storyteller must respect the existing project rule: LLMs narrate facts only and never influence game state.

## Current Implementation Snapshot

Chronicle generation is implemented in `application/chronicle_pipeline.py` with deterministic pre-processing before any LLM call.

Implemented behavior:

- deterministic event prioritization by severity, type weights, event-linked memory, event-linked relationship transitions, canonical discoveries/feud resolutions, specialization, participant evidence, and the authored Chapter 1 bonus
- greedy budget fitting that preserves the highest base-ranked event while adding bounded event-type and unseen-participant coverage; oversized fact lines are skipped rather than terminating selection
- deterministic memory shortlisting: source-event relevance, event severity, importance, emotional weight, recency, then stable IDs; max 30 per day and 3 per agent; worker SQL read is bounded at 500 same-sect pre-day rows
- relationship journal coverage is restricted to relationship rows whose `last_event_id` belongs to the selected event set
- exact duplicate chronicle paragraphs are removed after factual grounding
- absent future pressure, consequence explanations, and next steps remain explicitly unrecorded instead of being generated as generic tomorrow predictions
- strict output truncation for chronicle and per-agent journals
- automatic fallback renderer when LLM fails or returns invalid output
- malformed or empty Azure responses are treated as recoverable storyteller failures and must not dead-letter the simulation run
- token usage metadata persisted for downstream cost metrics

## Cheap Execution Strategy

The cheapest reliable strategy is one model call per sect-day, not one call per event.

Rules:

- batch the day into a single chronicle prompt
- send only compact event facts, not whole ORM objects
- cap the event count per request, for example top 8 to 12 notable events
- keep the output short, for example 3 to 6 paragraphs
- use low temperature for predictable cost and cleaner localization
- avoid hidden chain-of-thought requests or verbose prompt scaffolding

If a day has many events, rank by canonical event importance, then use a small deterministic diversity bonus to keep event types and participants from disappearing behind a repetitive high-volume class. See `docs/architecture/chronicle-quality-audit.md` for exact weights and budgets.

Selected, source-linked memory summaries are passed in a separate subjective-recollection block. The worker joins the source-preferred memory event ID to an actual same-sect event before the simulation-day boundary; the final shortlist only includes selected-event sources. The model may use a selected memory only in the exact attributed form `Owner remembers: exact selected summary`; `ChronicleGroundingValidator` rejects paraphrased, unattributed, source-less, or unselected memory statements. This does not make a memory independently verified event truth. See `docs/architecture/chronicle-quality-audit.md` for the contract and tests.

Exact weights, tie-break order, memory selection quotas, residual repetition risk, and verification are specified in `docs/architecture/chronicle-quality-audit.md`.

## Writing Styles

Recommended supported styles:

- `classical`: elevated wuxia chronicle voice
- `dramatic`: intense and emotional, focused on conflict
- `concise`: short record-like summary for low-cost generation
- `court`: formal sect-annal register with restrained tone

Style only changes presentation. It never changes facts or outcomes.

## Localization

Localization should be explicit, not inferred.

Input:

- locale code such as `en-US`, `zh-CN`, `ja-JP`, `es-ES`

Rules:

- instruct the model to write fully in the target locale
- preserve proper names unless a transliteration policy is explicitly configured
- keep event facts identical across locales
- include locale fallback to `en-US`

## Prompt Design

### System Prompt

```text
You are the official chronicler of a cultivation sect.
You write narrative prose only from provided structured events.
Do not invent mechanics, numbers, causes, motivations, or outcomes not present in the input.
If the input is sparse, stay brief instead of filling gaps.
Write in the requested style and locale.
```

### User Prompt Shape

```text
Task: Write the daily sect chronicle.
Locale: en-US
Style: classical
Length: 4 short paragraphs maximum

Facts:
1. | [timestamp] | training | severity=0.40 | participants=Wei Xiu | context=gained Iron Palm insight
2. | [timestamp] | conflict | severity=0.82 | participants=Wei Xiu, Han Zhen | context=duel in the training yard
3. | [timestamp] | breakthrough | severity=0.93 | participants=Lin Mei | context=advanced to Foundation stage

Requirements:
- Keep all facts consistent with the input.
- Do not invent mechanics, numbers, causes, motivations, or outcomes not present in the input.
- Mention the most severe event early in the chronicle.
- Preserve names as given unless transliteration is explicitly required by the locale.
- Output only the chronicle text.
```

### Prompt Engineering & Token Optimization Standards

- **Single Model Call per Sect-Day**: Never make per-event LLM calls; batch all prioritized daily events into a single consolidated daily chronicle generation request.
- **Compact Pipe-Delimited Fact Lines**: Format each event into a dense single-line fact: `idx. | timestamp | event_type | severity=X.XX | participants=... | context=...`.
- **Anti-Hallucination Negative Constraints**: Enforce strict fact fidelity in both system and user prompts to prevent the model from inventing mechanics, stat bonuses, or unrecorded motivations.
- **Prompt Prefix Caching Alignment**: Keep the system prompt static and invariant across requests so Azure OpenAI / OpenAI prompt prefix caching reduces token costs by up to 50% on repeated calls.
- **Token Budget Ceilings**:
  - Prompt tokens: $\approx 250 - 450 \text{ tokens}$ per daily chronicle.
  - Completion tokens: capped at $360 \text{ tokens}$ (average output $\approx 180 - 220 \text{ tokens}$ across 2–3 paragraphs).
  - Cost per chronicle: $\approx \$0.0008 - \$0.0015 \text{ USD}$ on GPT-4o-mini tier.

## Structured Event-RAG (Retrieval Architecture)

The project avoids heavy vector databases in favor of **Deterministic Structured Retrieval (Event-RAG)**:

```mermaid
flowchart TD
    Events[Append-Only World Events for Sect-Day] --> Filter[Filter: Discard Severity < 0.2]
    Filter --> Scorer[ChroniclePipeline Scorer<br/>Severity * 100 + Type Weight + Memory Bonus + Relationship Bonus + Specialization Bonus]
    Scorer --> BudgetFit[Budget Fitter<br/>Max 10 Events / Max 1,800 Chars]
    BudgetFit --> LLM[Azure OpenAI / Template Fallback]
```

1. **Atomic Chunks**: Chunks are individual structured event objects ($\approx 30 - 60 \text{ tokens}$ each).
2. **Context Enrichment**: Disciples' memory signals and relationship changes are joined by foreign key rather than fuzzy vector proximity.
3. **Resilience**: On LLM timeout, rate limit, or network failure, the pipeline seamlessly renders through the deterministic culture-pack fallback (`_render_fallback_daily`), guaranteeing zero broken user requests.

## Service Architecture

### Components

- `ChroniclePromptBuilder`: converts events to compact prompt facts
- `DailyChronicleGenerator`: LLM boundary adapter in `infrastructure/ai/storyteller.py`
- `ChronicleService`: application-layer orchestration for selection, generation, and persistence
- `ChroniclePipeline`: deterministic ranking, budget fit, fallback, and journal production
- `ChronicleStyle`: enum for supported styles
- `ChronicleRequest` and `ChronicleResult`: structured I/O models

### Flow

1. Query events for one sect-day.
2. Rank and trim to a cost-bounded event list.
3. Build localized style-aware prompt.
4. Call Azure OpenAI once.
5. Persist chronicle output and token usage.
6. If generation fails, mark retryable without mutating gameplay state.

## Implementation Notes

- keep all Azure OpenAI imports in `infrastructure/ai/storyteller.py`
- expose a pure prompt-building surface that is unit-testable without network calls
- use dataclasses for chronicle request and result objects
- sort events deterministically by severity desc, occurred_at asc, id asc before truncation
- default style should be `classical`
- default locale should be `en-US`
- enforce chronicle max length (word cap) as a hard post-process rule
- persist `used_fallback`, `prompt_tokens`, `completion_tokens`, and `model_deployment`

## Recommended Future Extensions

- per-sect preferred style and locale settings
- event clustering into named story beats
- token budget policy by account tier
- fallback template-based chronicle when LLM is unavailable