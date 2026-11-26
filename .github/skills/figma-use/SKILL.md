---
name: figma-use
description: Use when creating, editing, deleting, or inspecting Figma canvas nodes programmatically with the Figma Plugin API.
---

# Figma Canvas Operations

Use only a configured Figma MCP tool that is present in the current session. Before writing, confirm the target file, page, node, requested changes, and whether existing content may be changed. Do not guess node IDs or claim an operation succeeded without tool confirmation.

## Safe operating rules

- Read the current file structure before changing it. Keep operations small and sequential; do not run concurrent canvas mutations.
- When a tool call accepts a skill identifier, pass `figma-use` as requested by that tool.
- Use the tool's documented JavaScript format and return data through its supported output channel. Await asynchronous operations.
- In the Figma Plugin API, load fonts before text edits, use normalized 0–1 RGB values, clone and reassign read-only paint arrays, and reassign new paints returned by variable-binding APIs.
- Set page context explicitly at the beginning of each call when needed; page selection may reset between calls.
- Return all created and changed node IDs. Validate the structure and appearance before proceeding.
- On a tool error, inspect the reported cause and correct the call before retrying; do not blindly repeat it.
- Never use undocumented APIs or assume unsupported plugin methods work. Consult the connected tool's current documentation for exact behavior.
- Do not delete, overwrite, publish, or bulk-edit existing Figma content without explicit user approval.

## Project guardrails

- Keep visual edits separate from application behavior. The functional brief and current implementation govern what the interface can claim or submit.
- Prefer the existing Wuxia visual language and design tokens where relevant; do not introduce runtime token changes as a side effect of canvas work.
- Label prototype-only transitions clearly and use only sanitized supplied facts.
- If Figma MCP tools, the approved file, or needed permissions are unavailable, stop and report what is missing rather than simulating a canvas operation.

See `figma/SKILL.md` for project references and workflow routing.
