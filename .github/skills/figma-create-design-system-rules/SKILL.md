---
name: figma-create-design-system-rules
description: Define or revise project-specific rules for Figma-to-code work without duplicating Wuxia's existing Copilot instructions and frontend design skill.
---

# Figma Design-System Rules for Wuxia

Use when the user asks to establish or revise Figma-related implementation conventions. For ordinary Figma-to-code work, use `figma-implement-design`.

## Existing rule owners

- `.github/copilot-instructions.md` contains repository-wide AI and architecture constraints.
- `.github/skills/frontend-ui-designer/SKILL.md` owns frontend UI, accessibility, responsiveness, and visual direction.
- `.github/skills/figma-*/SKILL.md` own focused Figma workflows.
- `docs/design/frontend-handoff-map.md` records current routes, components, tokens, and API behavior.

Before adding another rule, check these sources and update the narrowest owning document. Do not create a new root `AGENTS.md`, `CLAUDE.md`, or duplicate rules file unless the user specifically asks for another agent's configuration.

## Project rules to preserve

- Use the existing Next.js/React/Tailwind patterns, shared components, and CSS custom properties.
- Keep design-to-code guidance subordinate to the functional brief, API contracts, auth boundaries, and canonical event evidence.
- Maintain accessible semantics, focus visibility, reduced motion, and mobile-first interaction sizing.
- Separate visual choices from behavior requirements; label prototype-only states.
- Keep Figma tool usage conditional on actual session availability and approved file access.

When rules conflict, report the conflict and use the owning source rather than silently duplicating or weakening it. Make focused edits and verify that links and references resolve.
