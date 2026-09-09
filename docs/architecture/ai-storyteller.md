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

- event prioritization by weighted heuristic (severity + type weights + memory + relationship + participants)
- budget fitting by max selected events and fact-character limits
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

If a day has many minor events, rank by severity and keep only the most story-worthy set.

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
1. [timestamp] training | severity 0.40 | participants: Wei Xiu | context: gained Iron Palm insight
2. [timestamp] conflict | severity 0.82 | participants: Wei Xiu, Han Zhen | context: duel in the training yard
3. [timestamp] breakthrough | severity 0.93 | participants: Lin Mei | context: advanced to Foundation stage

Requirements:
- Keep all facts consistent with the input.
- Mention the most severe event first or second.
- Maintain the requested tone.
- Output only the chronicle text.
```

### Cost Controls In Prompting

- compact facts into one line each
- forbid explanatory preambles and bullet output
- cap paragraphs and sentence count
- do not ask for alternative versions in the same call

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