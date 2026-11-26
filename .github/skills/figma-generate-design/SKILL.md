---
name: figma-generate-design
description: Create or update Figma screens from implemented Wuxia routes or an approved product description, using existing design-system components and verified behavior.
---

# Building Screens in Figma

Use when the deliverable is an editable Figma screen. For code from Figma, use `figma-implement-design`; use `figma-use` for Plugin API canvas operations.

## Required workflow

1. Confirm access to the target Figma file and tools. Do not infer access from repository links.
2. Read `docs/design/figma-ai-brief.md`, `docs/design/figma-ai-feature-brief.md`, `docs/design/frontend-handoff-map.md`, and the functional prototype brief. Inspect the current route and components if building from code.
3. Inventory the relevant screen sections, actions, evidence, entry points, and supported states before editing.
4. Inspect existing screens and published design-system components, variables, and styles first. Reuse them; do not draw substitutes or hardcode tokens before checking.
5. Build in small sections using existing component instances where available. Keep canvas mutations sequential and validate each meaningful milestone.
6. Review the screen against real implementation contracts and document unsupported states or unresolved questions instead of inventing behavior.
7. Return links to the actual frames and summarize visual decisions, assumptions, and prototype-only behavior.

## Wuxia-specific rules

- Cover the selected route's real behavior, including relevant loading, empty, failure, stale, offline, gated, pending, and confirmed states.
- Keep prototypes separate from production writes. Do not call gameplay APIs or portray simulated outcomes as persisted.
- Display only supplied or API-backed facts. Preserve event/person provenance; prose is not evidence.
- The Story Issue is read-only and bounded; do not add reactions, ranking controls, AI-selected stories, or unsupported source families.
- Historical-site expeditions must remain pending until an actual persisted outcome is returned. Do not invent site profiles, danger, artifacts, or resolver inputs.
- If no design system is present, propose a bounded token/component inventory and get owner approval before creating a library.

Use only sanitized example data. Keep current route coverage and unsupported features aligned with the feature brief; do not present future concepts as live.

See `figma/SKILL.md` for project references and shared constraints.
