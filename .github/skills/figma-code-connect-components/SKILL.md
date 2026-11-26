---
name: figma-code-connect-components
description: Map published Figma components to matching Wuxia frontend components using verified code and explicit owner approval.
---

# Figma Code Connect

Use only for Code Connect mapping work. Use `figma-use` for Plugin API canvas writes and `figma-implement-design` to implement missing code components.

## Preconditions

- Confirm a configured Code Connect MCP tool is available, the Figma file/node is accessible, and the selected component is published and eligible for mapping.
- Confirm any plan, organization, and permission requirements using current tool feedback. Do not assume Code Connect is enabled.
- If the user has not supplied a Figma URL or selected node, ask for the exact target before proceeding.

## Workflow

1. Fetch suggestions from the exact selected node and inspect component names, properties, and existing mappings.
2. Search `docs/design/frontend-handoff-map.md` and the frontend for the best corresponding implementation. Verify props and behavior in the source; do not map based on a similar name alone.
3. Present proposed mappings as `Figma component -> frontend component path`, including uncertain or unmatched cases.
4. Get the user's approval for the specific mappings before submitting them to Figma.
5. Submit only approved mappings through the configured tool. Report successes and per-component failures exactly as returned.

## Project constraints

- Match against existing shared components before feature-specific components.
- A mapping documents correspondence; it does not change application code, design tokens, or runtime behavior.
- Do not claim a mapping was created without success confirmation from the tool.
- Preserve the established React/TypeScript component API and do not invent props to make a mapping appear complete.

See `figma/SKILL.md` for project references and shared Figma access constraints.
