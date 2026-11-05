# Figma AI Brief: Feature Coverage and Behavior

**Purpose:** Use Figma to document and prototype what *Chronicles of the Unknown* lets players do, what information each feature presents, and how actions change state. This brief defines behavior, not visual direction. Figma AI is free to propose the visual treatment; do not interpret behavior language here as styling requirements.

**Read together:** The [Game Vision for Figma AI](game-vision-for-figma-ai.md) explains the player fantasy and product purpose. The [Figma AI Feature Brief](figma-ai-feature-brief.md) is the player-facing feature inventory. The [Story Prioritization System](story-prioritization-system.md) proposes a bounded way to surface stories without changing simulation. The [Frontend Handoff Map](frontend-handoff-map.md) maps current routes to implemented components, APIs, and bounded or unavailable behavior. The [Functional Prototype Brief](../architecture/frontend-functional-prototype-brief.md) is the canonical product behavior source. Figma AI determines visual direction unless the owner explicitly supplies a reference as a constraint.

## Access Status

No approved Figma file URL, page link, frame/node IDs, or V2 exports have been supplied in this repository. This brief and the workspace MCP configuration do not grant Figma AI access to the codebase or connect a canvas to production APIs. Record missing access as missing; do not invent file IDs or claim to have edited a live Figma file.

Before work begins, the owner supplies the approved Figma file/page link and sanitized examples or screenshots that the tool cannot access. Record the approved revision, design owner, and actual frame links in the handoff.

## Feature Coverage

Cover all 21 current frontend routes. These groups describe product capabilities, not a required page layout:

| Feature group | Routes / capabilities |
| --- | --- |
| Account and entry | `/register`, `/login`, `/session-expired`, `/forgot-password` preview |
| Founding and daily play | Arrival, founding and returning Today, response submission, committed consequence, six-response recap |
| People and relationships | `/agents`, `/agents/[agentId]`, `/relationships`, `/gossip` |
| Chronicle and event evidence | `/chronicles`, `/story-chains`, `/story-chains/[eventId]` |
| Sect and decisions | `/decisions`, `/sect`, `/sect/evolution` |
| History and realm | `/archive`, `/diplomacy`, `/historical-sites` |
| Return and account controls | `/notifications`, `/settings` |
| Restricted operations | `/operations` for authorized operators only |

Use the Feature Brief for the per-feature goal, inputs, actions, evidence rules, and unsupported cases. Do not omit a route just because it is not part of the first prototype pilot. Label future concepts separately from these existing features.

## Required Feature Annotations

For each feature and each interactive state, record:

| Annotation | Required description |
| --- | --- |
| User goal | What the player/operator is trying to learn or do. |
| Entry condition | Route, navigation link, notification, event/person link, or real milestone that opens it. |
| Inputs | Data-backed values and user selections; identify which selections are local view state. |
| Action | The specific user-triggered operation, including cancel, back, retry, acknowledge, or dismiss where supported. |
| Evidence | Canonical record/source and returned person/event IDs that support the displayed facts. |
| State transition | Before action, pending, server-confirmed result, empty, unavailable, failed, stale, and offline behavior as applicable. |
| Result | What the server actually returns; do not infer a future result, relationship change, cost, ETA, or identity. |
| Destination | Actual route and return path. Use current routes from the Handoff Map. |
| Authority | Identify prototype-only transitions versus mutations that production sends to the server. |
| Open question | State unknown behavior as a question for the owner; do not fill gaps with invented requirements. |

## State and Interaction Contract

- Reads distinguish loading, records, successfully empty, failed, stale/cached, and unavailable states.
- Mutations distinguish available/review-only/unavailable, pending, server-confirmed success, and failure. A preview or selection is never a committed result.
- A failed mutation remains uncommitted and retryable when supported. A retry preserves the action identity/idempotency behavior defined by the implementation.
- Offline views are read-only. Disable writes and state that nothing was submitted; do not imply that work is queued for synchronization.
- Gated destinations name the real milestone and give a return route to Today.
- Evidence links point only to IDs returned by the source. Missing links or facts remain absent.
- A Figma prototype may simulate transitions for review, but annotate each simulation as prototype-only. It must not call production gameplay APIs or present simulated outcomes as persisted facts.

## Work Sequence

1. Inspect the owner-selected file and report exactly which files, pages, frames, and references are accessible.
2. Inventory every route and feature from the Feature Brief and Handoff Map. Identify omissions and mismatched or unsupported behavior before adding screens.
3. Pilot the verified Arrival, founding Today, returning Today, and founding recap. Cover response selection, submit, pending, retryable failure, committed consequence, and absent supporting data. Use sanitized synthetic records only. Returning Today now includes the initial relationship-tension Story Issue slice; keep unsupported issue source families clearly labeled as proposals.
4. After the owner reviews the behavior inventory, document remaining features in groups from Feature Coverage. Include each feature's route and all relevant success and non-success states.
5. Review every interaction against the feature and implementation sources. Return unresolved questions instead of silently designing a new rule.

The pilot is a bounded first review, not permission to omit other current features from the overall feature inventory. Story Issue frames must distinguish current relationship-thread behavior from unsupported proposal-only sources.

## Figma AI Prompt

```text
Use the attached Game Vision for Figma AI, Figma AI Brief, Figma AI Feature
Brief, Story Prioritization System, Frontend Handoff Map, and Functional
Prototype Brief to document the product's purpose, features, and behavior.
First confirm which supplied Figma pages, frames, files, and documents you can
actually access. Do not claim access to repository links that are not attached.

For every current route, record the user goal, entry condition, inputs, action,
canonical evidence, state transitions, server result, destination, and any
unsupported behavior. Cover all features, not only the first pilot. Begin by
reviewing Arrival, founding Today, returning Today, and founding recap, then
continue through the full route inventory. Use only sanitized supplied facts.

Treat the Story Prioritization System as the contract for post-founding Today.
The current implementation covers relationship-tension threads; other source
families remain proposals. Keep the issue separate from the verified founding
flow. Use an optional lead, no more than five
secondary stories, and no more than eight person-linked updates; never pad
empty tiers. Keep Background Life hidden, anchor the snapshot to the latest
committed simulation date, and
each synthetic claim traceable to supplied event/person IDs. Show quiet,
partial-evidence, and failed/stale states distinctly. Do not add story
reactions, ranking controls, gameplay actions, invented aggregates, or
AI-selected stories. Events are canonical; explicit Relationships and
Memories links may support claims, but prose does not create evidence.

Do not invent gameplay facts, APIs, outcomes, identity choices, source links,
or missing states. Distinguish local selection and prototype-only simulation
from server mutations and server-confirmed results. Preserve offline read-only,
loading, empty, failed, stale, pending, unavailable, and gated behavior where
applicable. Choose and propose the visual direction in Figma; the behavior
documents do not prescribe a style. Treat an owner-supplied reference as
binding only when the owner explicitly identifies it as a constraint. Return
actual Figma frame links, briefly state the visual rationale and assumptions,
and list unresolved product or access questions. Stop where required behavior
or evidence is not supplied.
```

## Acceptance

- All 21 routes and the capabilities listed above are represented in the feature inventory.
- Every mutation has an explicit pending, confirmed, and failure contract, or is marked unsupported.
- Every displayed canonical claim has a source in the functional or implementation handoff.
- Prototype simulations are labeled and cannot be mistaken for production writes.
- No unsupported feature is presented as live, and no existing feature is reclassified as future merely because it is outside the pilot.
- Handoff includes actual Figma links/revision and unresolved questions. If no file link or exports were provided, say so plainly.
