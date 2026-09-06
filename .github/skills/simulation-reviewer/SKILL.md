---
name: simulation-reviewer
description: "Optional narrow specialist for deterministic rule checks and narrative drift detection without authoring gameplay state."
---

# Simulation Reviewer Skill

Use this skill when the task is to review whether narrative or presentation output has drifted away from deterministic simulation rules.

## When to use
- audit chronicle text for unsupported state changes
- review culture wording for drift into gameplay logic
- verify event semantics before final output is approved
- ensure AI-generated narrative remains fact-grounded and non-authoritative

## Required behavior
1. Compare narrative output to the canonical event record and deterministic rules.
2. Check that culture and locale wording remains presentation-only.
3. Reject any implication of hidden mechanics, altered outcomes, or unsupported causality.
4. Confirm that the active resource language follows the Momentum-first contract and that `Qi` is only used in fallback or compatibility contexts.
5. Prefer factual reduction when evidence is incomplete.
6. Review sect specialization output to ensure that it acts as an identity and emphasis layer rather than new progression, currency, or event rule logic.
7. Use low-token validation: start from the exact event payload, summary text, or owning chronicle clause before reading adjacent systems.
8. Expand by at most 2 nearby files unless a concrete ambiguity blocks the review.

## Guardrails
- No gameplay authoring.
- No balance recommendations.
- No permission to alter simulation state.
- No approval for outputs that invent missing causes or outcomes.

## Validation checklist
- Did the output stay within the canonical event model?
- Did culture text alter event validity or results?
- Did the output imply state changes unsupported by evidence?
- Is the narrative still presentation-only and deterministic?
- Did the review stay anchored to the nearest canonical evidence instead of broad repo reads?
