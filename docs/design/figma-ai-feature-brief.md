# Figma AI Feature Brief: Chronicles of the Unknown

**Purpose:** Describe what the product lets a player do and what each feature must communicate. This is a behavior and feature-coverage brief, not a source of visual direction. Figma AI should choose and propose the visual treatment; use this document for emotional, behavioral, and evidence constraints only.

**For Figma AI:** Pair this file with the [Game Vision for Figma AI](game-vision-for-figma-ai.md) for the player fantasy and product purpose, the [Story Prioritization System](story-prioritization-system.md) for the persistent-thread contract, the [Frontend Functional Prototype Brief](../architecture/frontend-functional-prototype-brief.md) for product behavior, and the [Frontend Handoff Map](frontend-handoff-map.md) for current routes, components, API reads, mutations, and unsupported states. Current Story Issue sources are explicit relationship-tension threads and successful artifact-recovery expedition outcomes; pending/failed expeditions and generic site/discovery events remain unsupported. Visual direction is yours to determine unless the owner explicitly supplies a reference as a constraint. Do not assume a repository link grants Figma AI access to the codebase or Figma file.

## Feature Rules

- Simulation, identity, relationships, resources, timing, ownership, and event creation are server-authoritative and deterministic. The interface may show only returned canonical facts.
- Selecting a tab, person, or response is local UI state. It is not a committed game action. A mutation becomes committed only after its successful server response.
- Preserve source event, participant, relationship, memory, Chronicle, and journal links exactly when returned. Never infer a cause or person from prose alone.
- Distinguish loading, available, successfully empty, failed/stale, unavailable, and offline states. A failed read is never presented as an empty successful result.
- Offline behavior is read-only. Disable writes, state that nothing was submitted, and do not queue work for later synchronization.
- Keep auth, ownership, CSRF, idempotency, routes, API contracts, and TanStack Query ownership unchanged.

## Today Story Issue

The [Story Prioritization System](story-prioritization-system.md) defines a persistent-thread read model for post-founding Today. Relationship tensions and successful artifact-recovery expeditions are currently supported sources; it does not replace Arrival, founding Today, or the six-response recap. Other issue sources remain unavailable until their canonical producers are explicitly wired. See the verified [Frontend Handoff Map](frontend-handoff-map.md) for the current boundary.

For Story Issue frames, use an optional Main Story, zero to five Secondary Stories, and zero to eight Character Updates. Never add filler. Keep Background Life out of the visible feed and do not invent aggregates. Preserve Events as canonical and keep every claim linked to returned event/person IDs; use Relationships and Memories only when their explicit structured links support the claim. The snapshot is anchored to the latest committed simulation date while each thread persists across dates. Label synthetic transition data as prototype-only.

Represent successful quiet, partial evidence, stale/read failure, and populated states distinctly. Keep the same bounded hierarchy at 5, 50, and 500 members. Stories are read-only: do not add reactions, ranking controls, story mutations, or AI selection. See the system proposal for the full selection and evidence rules.

## Current Feature Inventory

| Feature / route | Player goal and behavior | State and evidence requirements |
| --- | --- | --- |
| Sign-in `/login` | Authenticate and return to a validated same-origin destination. | Pending and friendly error states; never expose tokens or accept external return URLs. |
| Registration `/register` | Create the player account, named sect, and persisted founding roster. | Show server errors; do not imply creation until success. |
| Session expired `/session-expired` | Re-authenticate and optionally return to the prior same-origin route. | Explain expiry; do not clear or expose another account's data. |
| Recovery `/forgot-password` | Preview the future account-recovery entry point. | Current page validates locally only; no reset request is sent. Mark unavailable; never claim an email was sent. |
| Arrival `/` | Read the server-provisioned founding cast; complete Arrival before opening the first Today response. | Completion is server-confirmed and idempotent. Failure remains retryable; offline completion is disabled. |
| Today: founding `/` | Understand the canonical scene, involved people, their recorded concerns, one unresolved question, and available responses. Select a person/response, then submit. | Response options and facts come from the event record. Selection is not commitment. Show pending, retryable failure, and only the server-confirmed consequence. No identity/foundation choice. |
| Today: returning `/` | Review the relationship-tension Story Issue projection alongside the latest Chronicle/event and choose a useful next step. | Keep current relationship-thread behavior distinct from unsupported future issue sources. Distinguish loading, quiet, stale/failed, and offline states; source links use returned event/person IDs. Orientation can be dismissed/restored. |
| Founding recap `/` | Review completed responses, participating people, recorded relationship changes, and the final supported question after Chapter 6. | Count only canonical completed founding responses. Link only returned people/events. Missing support stays missing/unavailable. |
| People `/agents` | Browse sect members and open a person record. | Use persisted roles and facts. Do not infer biography, hierarchy, or bonds from names or roster order. |
| Person dossier `/agents/[agentId]` | Review authored profile details, bounded memories, event history, relationships, and source threads. | Missing memories or source links remain explicit. Do not imply the bounded memory page is a complete lifetime archive. |
| Relationships `/relationships` | Inspect recorded pairwise relationships and supported changes. | Show counterpart, before/after type, source, and recorded hook when available. No player-to-agent bond unless the model records one. |
| Whispers `/gossip` | Review lower-certainty interpretations of recorded tensions and changes. | Rumor is not canonical fact or a committed action. Link to available source records; do not create rumors. |
| Chronicle `/chronicles` | Read persisted daily prose, journals, and source events. | Label narrator provenance from persisted fields only. Missing, empty, stale, and failed states stay distinct. |
| Story Threads `/story-chains` | Browse canonical events and open one thread. | Show materialized events and returned consequences only. Scheduled future steps are not outcomes unless exposed by the API. |
| Story Thread detail `/story-chains/[eventId]` | Inspect a canonical event, participants, relationship changes, memories, journals, and Chronicles tied to it. | Preserve source IDs and participant roles. Failed lookup is unavailable, not “no consequences.” Narrative context is not additional evidence. |
| Decisions `/decisions` | Review server-backed actions, preview their cost/availability/risks/ETA, then confirm a supported action. Research may optionally name its actor. | Preview is not commitment. Show pending, insufficient-resource, offline, failure/retry, and server-confirmed result. Preserve actor and idempotency key on retry. Unsupported actions are review-only/unavailable. |
| Sect `/sect` | Review sect name, roster, history, and supported summary; rename when online. | Rename is a server mutation. Show success only after response; preserve failure and offline states. |
| Sect Evolution `/sect/evolution` | Read the server-declared, bounded interpretation of canonical history and its evidence. | Read-only. Show provenance and contested/none/absent states; unsupported profile domains are unavailable, not zero. Never let the player choose an identity. |
| Annals / Archive `/archive` | Browse canonical events, seasonal snapshots, epoch summaries, public dossier, and memorial records where supported. | URL tabs/filters are view state. The live Memorial Hall has no canonical ancestor API; do not show sample ancestors, local tribute counts, or gameplay bonuses as player facts. |
| Diplomacy `/diplomacy` | Inspect server-backed treaties, rival sects, landmarks, and realm feed; propose a supported treaty. | Proposal is a mutation; show pending/failure/success only from the response. Keep unsupported diplomacy actions unavailable. Filters are view state. |
| Notices `/notifications` | Review a paged inbox and acknowledge/dismiss individual or current-page items. | Preserve unread summary, pagination, event deep links, retry, and offline disabled-write states. Mutations are idempotent. |
| Settings `/settings` | Restore orientation or sign out. | Sign-out uses the auth boundary and clears user-scoped client/cache data. No unsupported preferences. |
| Operations `/operations` | Authorized operators review date-scoped operational health. | Admin-only. Never expose this surface as a player feature or bypass authorization. |
| Historical Sites `/historical-sites` | Review owner-visible sites; select a valid leader/roster/strategy and submit an expedition to an existing eligible site. | Active alpha feature. Site origin facts come from API; no invented names, region names, profile contents, artifacts, danger, or bonuses. Submission is pending, not an outcome; show returned blockers/resolution only. Online-only and uncached. |

## Feature State Transitions

For each interactive feature, annotate these transitions using the feature's actual server boundary:

| Interaction type | Required sequence |
| --- | --- |
| Read | loading -> records or genuine empty; on refresh failure show cached/stale records or unavailable with retry. |
| Selection/navigation | idle -> selected view; preserve shareable state in the URL when the route supports it. No gameplay mutation. |
| Mutation | available/review -> pending -> server-confirmed result; on failure remain uncommitted and retryable. |
| Offline mutation | disabled -> explain that nothing was submitted. Never queue for later. |
| Gated destination | explain the real milestone and give a return path to Today. |
| Evidence link | navigate to the exact returned person/event/source ID; absent IDs do not get fabricated links. |

## Unsupported or Future Features

Do not present these as live player functionality: password reset submission, manual sect identity/foundation selection, non-contract promotion/mentorship/investigation actions, site-profile contents not returned by the API, private evidence offline, Fragments, rediscovery, scars, contested/legendary discovery systems, world-history generation, or a completed expedition outcome that the worker/API has not returned. Keep future concepts out of live navigation and mutation flows.

## Figma Handoff Output

This feature brief intentionally does not specify appearance. For the selected V2 frames, return an editable feature inventory containing:

- Feature name and route.
- User goal and entry condition.
- Inputs and user-triggered actions.
- Source data and canonical evidence links.
- State transitions, including loading/empty/error/offline/pending/committed/gated.
- Prototype-only interactions explicitly distinguished from real server mutations.
- Existing component/API owner from the Frontend Handoff Map.
- Unresolved requirements as questions, not invented defaults.
- For Story Issue frames, identify the implemented relationship-thread source separately from unimplemented source families; include populated, quiet, partial, unavailable/stale, and sparse/large-roster examples; provide the source event/person IDs used by each synthetic claim.

Visual decisions are Figma AI's to make and should be documented separately from this behavior contract. The first code pilot remains Arrival, founding Today, returning Today, and founding recap, with behavior verified by `npm run test:figma:pilot` in `frontend/`.
