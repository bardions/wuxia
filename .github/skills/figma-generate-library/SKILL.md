---
name: figma-generate-library
description: Build or reconcile a Figma design-system library against the Wuxia frontend's existing CSS tokens, typography, and shared components.
---

# Figma Design-System Library

Use when the requested deliverable is a Figma library of variables, styles, or reusable components. Load `figma-use` before any Plugin API call. This work does not by itself authorize edits to the frontend token implementation.

## Discovery before changes

1. Read `frontend/app/globals.css`, `frontend/tailwind.config.ts`, `frontend/app/layout.tsx`, and `docs/design/frontend-handoff-map.md`.
2. Inspect the target Figma file and linked libraries for existing foundations and components. A local-variable query alone does not establish that linked-library variables are absent.
3. Produce a small mapping proposal: existing CSS token or component, intended Figma variable/style/component, and any unresolved mismatch.
4. Obtain owner approval for the scope before making library-wide or destructive changes.

## Token and component rules

- The CSS custom properties in `globals.css` and existing shared components are the runtime reference. Use current names and values; do not infer new semantics from screenshots.
- Preserve light/dark theme behavior and the ink-surface mapping. Keep typography aligned with `--font-interface`, `--font-narrative`, and `--font-mono`.
- Prefer semantic variables aliased to primitives where supported. Assign explicit property scopes and code syntax; do not leave broad default scopes when the API supports scoped variables.
- Build foundations before components. Bind component fills, strokes, spacing, radii, and text to approved variables where supported.
- Keep variant matrices manageable; use instance-swap properties for interchangeable icons when appropriate.
- Use deterministic names and returned IDs for resumability. Check for existing objects before creating them. Never clean up by guessed IDs or broad name matching.
- Work incrementally: inspect, propose, create one foundation/component slice, validate metadata and screenshots, then proceed after owner review.

## Completion

Report created or changed object IDs, unresolved token mismatches, and validation status. Do not claim that Figma and code are synchronized unless both were actually inspected. Do not change CSS values or application behavior unless explicitly requested as a separate code task.

See `figma/SKILL.md` for access requirements and project references.
