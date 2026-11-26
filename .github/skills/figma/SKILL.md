---
name: figma
description: Use when a task involves Figma URLs, design context, visual references, Figma MCP setup, or choosing a Figma workflow for Chronicles of the Unknown.
---

# Figma Workflow Router

Use the Figma MCP only when its tools are actually available in the current session. A Figma URL alone does not grant access. If the required tool or approved file is unavailable, state the blocker and do not claim to have inspected or changed a Figma file.

## Project sources of truth

- Read `docs/ai/wuxia-ai-operating-contract.md` for AI authority and evidence boundaries.
- Read `docs/design/figma-ai-brief.md`, `docs/design/figma-ai-feature-brief.md`, and `docs/design/frontend-handoff-map.md` for feature behavior, supported routes, and implementation facts.
- Read `frontend/app/globals.css`, the current components, and `frontend/tailwind.config.ts` when mapping designs to code.
- The Figma briefs do not grant access to a canvas. Record missing links, IDs, exports, or permissions as missing; never invent them.

## Choose the focused workflow

- Figma context, assets, or general MCP setup: this skill.
- Reading or writing Figma canvas nodes with the Plugin API: `figma-use`.
- Implementing application code from a Figma node: `figma-implement-design`.
- Creating or updating a screen in Figma from the app or a description: `figma-generate-design`.
- Building or reconciling Figma variables and a component library: `figma-generate-library`.
- Establishing project Figma-to-code conventions: `figma-create-design-system-rules`.
- Mapping published Figma components to code: `figma-code-connect-components`.

## Shared constraints

- Figma is a visual reference, not authority for gameplay behavior, API contracts, permissions, or persisted facts.
- Preserve server-authoritative behavior, canonical evidence provenance, loading/empty/error/offline/pending states, and existing auth, CSRF, and idempotency contracts.
- Do not imply that a preview or prototype simulation is a committed result. Synthetic data must be labeled and traceable to supplied event/person IDs where it represents canonical facts.
- Reuse the existing frontend components and token bridge. Do not copy generated code directly or add an icon package just to match a frame.
- Treat Figma edits, Code Connect submissions, and other external writes as side effects: confirm the exact scope with the owner before acting.

This project adaptation is informed by the [OpenAI curated Figma skills](https://github.com/openai/skills/tree/main/skills/.curated).
