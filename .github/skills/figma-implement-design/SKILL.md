---
name: figma-implement-design
description: Implement an approved Figma component or screen in the Wuxia frontend while preserving its existing design system and server-authoritative behavior.
---

# Implementing Figma Designs in Code

Use this skill when the deliverable is frontend code based on an exact Figma frame or node. For canvas edits, use `figma-use`; for creating a screen in Figma, use `figma-generate-design`.

## Required inputs and sequence

1. Confirm the Figma URL or selected node and access to the relevant MCP tools. Extract the exact node ID; never invent one.
2. Read the corresponding feature in `docs/design/figma-ai-feature-brief.md` and `docs/design/frontend-handoff-map.md`. Inspect relevant source components and tokens.
3. Fetch structured design context and a screenshot for the exact node before implementation. If context is too large, inspect metadata and fetch only required child nodes.
4. Download only assets returned by the Figma tool. Use its provided asset source directly where available; do not add icon libraries for this task.
5. Translate the design into existing Next.js, React, Tailwind, and component conventions. Reuse shared components and map values to the CSS custom properties in `frontend/app/globals.css`.
6. Preserve supported routes, server data, accessibility, responsive behavior, and all existing API/auth/cache contracts. Implement only states supported by the product sources.
7. Compare the result against the screenshot at the specified viewport and run the narrowest relevant frontend tests.

## Design and behavior rules

- The Figma output is a design reference, not production-ready source code.
- Preserve the approved parchment/ink-green visual direction for the current V2 migration. An explicit, newer owner constraint may supersede it. Do not treat behavior briefs as visual prescriptions.
- Match layout and typography closely while respecting semantic HTML, keyboard/focus access, reduced motion, and minimum 44px primary touch targets.
- Keep loading, successful-empty, failed/stale, offline, pending, server-confirmed, and gated states distinct when relevant. Never make a local preview look committed.
- Do not invent actions, outcomes, evidence, identities, or unsupported product behavior to match a mockup. Record required design deviations and open questions.
- Keep shared shell, mobile navigation, route protection, query ownership, and API calls in their existing owners.

## Validation

- Prefer targeted Playwright coverage for the changed route or component.
- For the established Figma pilot, use `npm run test:figma:pilot` from `frontend/` when the work affects its covered flows.
- Run `npm run typecheck` and the relevant visual or behavior test; do not claim pixel parity without an actual comparison against the supplied Figma reference.

See `figma/SKILL.md` for the project sources of truth and Figma access requirements.
