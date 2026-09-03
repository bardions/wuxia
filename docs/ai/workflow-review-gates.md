# AI workflow review gates

This document defines when to invoke the project’s narrow AI roles during a normal feature cycle. The goal is to keep all AI work bound to narrative presentation, causal validation, and rule checking without allowing it to drive gameplay state.

## 1. Storyteller: use during narrative generation

Invoke the storyteller role when:
- a canonical event stream is ready and must be rendered into chronicle text
- a daily or weekly summary must be created from deterministic simulation facts
- a locale or culture style must be applied to existing event details
- the output is meant to be descriptive, not authoritative

Required pattern:
1. Collect the canonical event data.
2. Confirm the event type, participants, time, and locale.
3. Generate chronicle text from those facts only.
4. Keep writing concise and factual when evidence is thin.

Do not use the storyteller role for:
- choosing combat outcomes
- determining sect ownership
- inventing hidden causes or missing events
- deciding balance or resource changes

## 2. Causal-audit: use before finalizing narrative output

Invoke the causal-audit role when:
- a chronicle or summary is about to be finalized
- a story chain or memory-driven event sequence needs a fact check
- a narrative may imply hidden motives or unsupported linkages
- the review should confirm that the story is grounded in canonical state

Required pattern:
1. Trace each narrative claim back to a root event or memory state.
2. Validate the relationship and goal pressure supporting the chain.
3. Reject unsupported cause-and-effect language.
4. Require factual reduction if evidence is missing.

Do not use the causal-audit role for:
- inventing missing causes
- authoring gameplay logic
- approving unsupported simulation state changes

## 3. Simulation-reviewer: use during validation, not design

Invoke the simulation-reviewer role when:
- a narrative or locale rendering may have drifted into rule interpretation
- a feature needs a deterministic-check pass before merge
- the project needs a guardrail that ensures culture wording stays presentation-only
- there is suspicion that an output implies unsupported mechanics or outcomes

Required pattern:
1. Compare the output against the canonical event model and deterministic rules.
2. Confirm the event type and semantics remain unchanged.
3. Reject any suggestion that wording altered gameplay, balance, or progression.
4. Return a concise pass/fail with evidence.

Do not use the simulation-reviewer role for:
- authoring new mechanics
- deciding combat or diplomacy winners
- changing simulation rules or progression curves
- replacing the canonical event stream with narrative interpretation

## Normal feature cycle

### A. Design and implementation
- Define canonical events and their invariants.
- Implement simulation behavior and persistence.
- Add presentation metadata such as culture packs and locale phrasing.

### B. Narrative pass
- Use the storyteller to render canonical events into chronicle text.
- Keep style and locale changes in the presentation layer only.

### C. Review pass
- Use causal-audit before the output is accepted.
- Use simulation-reviewer if the output may have drifted into rule interpretation or if the feature touches culture rendering.

### D. Ops and deployment checks
- Keep migration, scheduler, Postgres replay, and deployment validation in the ops path.
- Do not mix these checks into the narrative workflow.

## Short rule of thumb

- Storyteller writes the story.
- Causal-audit validates the truth of the story.
- Simulation-reviewer checks that the story did not become a rule. 
- Ops handles deployment and replay safety separately.

This ensures the AI layer remains bounded to presentation, validation, and factual narration while the simulation remains deterministic and authoritative.
