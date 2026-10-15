# Living Chronicle Frontend Implementation Plan

> Canonical frontend behavior contract. For the prototype-derived visual language, page composition, and presentation slices, see [`frontend-prototype-audit-and-evolution-plan.md`](frontend-prototype-audit-and-evolution-plan.md). That document is subordinate to this one and must not change canonical data, reveal, or gameplay authority rules.

## Purpose

This is the implementation contract for turning the frontend into the product described by the project vision:

- Chronicle first
- Story first
- Relationship driven
- Identity driven
- History driven

## Prototype-Led Visual Migration

The product owner approved the Figma prototype's warm parchment, ink-green surfaces, restrained cinnabar accents, and literary character-first presentation. For the next frontend version, parchment is the primary theme and the existing dark palette is the alternate. This is a presentation decision only: this plan remains canonical for routes, data truth, reveal timing, server authority, and gameplay behavior. Use `docs/design/figma-ai-brief.md` for the V2 design handoff and staged target to migrate the current Next.js frontend by November 30, 2026. Reuse existing App Router routes, BFF/API contracts, auth, CSRF, and idempotency; do not present future site/expedition concepts as live before their server lifecycle exists.

The player should return because people changed, relationships sharpened, discoveries appeared, and the sect's history became more legible. The frontend must not lead with currencies, optimization, hoarding, dashboards, or hidden progression values.

## Product North Star

After five minutes, a new player can answer:

1. What happened today?
2. Who was involved?
3. What changed between them?
4. What can I respond to now?
5. What question should I carry into the next visit?
```text
Arrive
  -> read one concrete event
  -> meet the people involved
  -> understand the unresolved tension
  -> choose one human response
  -> see the canonical consequence
  -> follow the person or thread
  -> leave with an unanswered question
```

The first session is not a tour of systems. It is one witnessed moment in a community.

## Under-60-Second Interaction Constraint

Every core interaction must deliver useful value in under 60 seconds. A player should be able to open the game, answer “What happened to Mei?”, see the canonical status and source, and choose whether to follow up without committing to a long session.

- Optimize for a brief check-in, not an assumed multi-hour play session. Do not imply that meaningful progress requires the player to stay online, clear a checklist, or wait through a long sequence.
- Returning-player path: show what changed for a person, who else was involved, and one useful next action within 60 seconds of opening Today or Notices.
- New-player path: put one understandable person/conflict/choice on the first screen and keep the first response reachable within 60 seconds.
- Keep deeper chronicle reading, dossiers, archives, and system exploration available as optional continuations. The time constraint applies to reaching the core value, not to limiting a player's chosen session length.
- Do not use countdowns, streak pressure, forced waits, or urgency copy to meet the target. Simulation timing remains server-authoritative and the interface must state pending/quiet states honestly.

Acceptance is measured in moderated sessions: start timing when the route is usable; stop when a player can correctly name the person or event that changed and identify the source or next action. At least 80% of first-time and returning participants should reach that point within 60 seconds without moderator prompting. Record outliers and where time was spent; do not optimize only for a median that hides confused players.

## People-Before-Sect Opening Contract

The founding path must introduce people and their conflict before asking players to interpret the sect. The player responds to a person or relationship; the server records the action and canonical consequence; the UI makes the changed state visible and leaves one supported unresolved question.

- Do not ask the player to select a sect foundation, trait, philosophy, alignment, or tradition anywhere in the founding arc, including the former Chapter 5 “founding pillar” moment or Chapter 6 completion. Use people/relationship decisions during founding; show identity only as a later evidence-backed projection.
- At Chapter 6 completion, replace any identity prompt with a concise evidence recap and a way to continue.
- Sect identity and traditions remain derived from sustained behavior, existing deterministic evolution rules, and canonical discovery provenance. Never turn the reveal into a class selection.
- Do not present client-only establish/decline identity controls as gameplay choices. Identity status is read-only unless a canonical server mutation is deliberately designed, persisted, and validated.
- Use mixed story and status presentation: one concise human sentence paired with a compact status label that is derived from canonical event/relationship state or clearly marks data unavailable/not yet formed.
- A status label is a presentation of existing state, not a new score, prediction, or gameplay rule. Use icon, text, and color together; do not rely on color alone.
- Relationship before/after visuals must identify the actual characters and source event. Do not imply a player-character relationship unless that relation is persisted in the canonical model.
- Keep longer explanation optional, but do not hide essential story facts on mobile. The primary flow remains situation -> choice -> consequence.
- The immediate consequence is deterministic and never waits on AI. The existing storyteller may render a qualifying committed event under the one-call-per-sect-day budget; deterministic fallback remains complete and usable.
- When Chronicle provenance is available, label model-rendered prose only when `generation_mode` is `llm` and `used_fallback` is false; label fallback output deterministic. If older records lack provenance, use a neutral recorded-account label and never infer AI authorship.

See [`people-before-sect-sprint-plan.md`](people-before-sect-sprint-plan.md) for the four-week implementation sequence and playtest gate.

## Information Architecture

### Day 1-2: Founding Era

Visible destinations:

- Today
- People

Today order:

3. People in the account, or Founding Circle when no event participants exist
4. One response to the current human situation
5. Immediate consequence
6. Next unresolved question

Hidden:

- Decisions catalog
- Diplomacy
- Operations
- Evolution dashboards
- Sect dashboard
Affinity and identity are expressed only through observed prose:

> Li Shen has begun showing unusual interest in sword practice.

No scores, meters, labels, DNA, or hidden-vector explanations are shown.

### Day 10-19: Annals

Annals becomes available as a living archive:

Sect becomes available as a historical interpretation surface:

- What this sect has become
- people who shaped it
- institutions that emerged from deeds
- traditions that survived repetition
- discoveries that changed its direction
```

It is never presented as a local client score.

## Established Validation Baseline: Era Gates & Discovery Enforcement
The populated path is implemented and covered by a shared route fixture that follows one canonical event through Today, Chronicle, People, the person dossier, and its Story Thread. Chronicle detail resolves immediate event context by the persisted chronicle's `event_id`; People/profile and Story Thread assertions verify matching source links, relationship transitions, explicit memories, and chronicle excerpts.


Story Thread, Chronicle, and person-profile surfaces now distinguish pending and failed event/chronicle/relationship reads from successful empty results. Retry actions recover the projections, and already-loaded canonical event facts remain visible when optional reads fail. Coverage includes pending event detail, failed event read and retry, optional chronicle/relationship failures with recovery, Chronicle reader retry, and profile history retry.

## Established Slice: Route-State Consistency Audit

People roster, Sect overview/evolution, and Annals snapshots, dossier, and event timeline now distinguish pending, failed, successful-empty, and recovered reads. Retry controls preserve available records and empty-state copy is reserved for successful empty responses. The focused route matrix passed 10 tests, including existing Day 10/20 access behavior.

## Established Slice: Notifications and Diplomacy Read States

Notifications separates inbox and unread-summary pending/failure states and preserves a loaded inbox when the summary fails. Diplomacy independently reports treaty, rival, feed, landmark, and event query failures, preserves healthy sibling data, and does not show failed reads as authoritative zero/empty state. Focused coverage includes notification acknowledge/dismiss after recovery and treaty proposal availability during a failed treaty read; the focused route group passed 6 tests.

## Established Slice: Post-Mutation Projection Reconciliation

Notifications acknowledge/dismiss route tests verify server-backed unread count and row reconciliation, with dismiss removing only its target. Treaty proposal coverage verifies a server-confirmed treaty appears once and remains singular after tab changes. The treaty mutation hook now returns its Diplomacy query invalidation promise so async completion waits for active treaty projection reconciliation. The final focused Notifications/Diplomacy group passed 7 tests.

## Established Slice: Mutation Failure and Idempotent Retry

Notification acknowledge/dismiss and treaty proposal tests now simulate a failed write followed by a successful retry. They verify the original idempotency key is reused, pending controls block duplicate submissions, the server-backed projections settle to exactly one resulting state, and treaty proposal remains singular across tab changes. Notifications retains keys by event/action; Diplomacy retains a key for the unchanged proposal payload. The final focused route suite passed 9 tests and frontend typecheck passed.

## Established Slice: Mutation Recovery Audit

Founding decision recovery now retains its idempotency key for an unchanged target/response after failure, disables duplicate submission while pending, and awaits owning projection invalidations. Sect rename recovery is covered for failed PATCH, same-name retry, pending protection, and refreshed player state; PATCH remains repeatable without adding a backend idempotency contract. The combined mutation recovery audit passed 11 focused route tests; frontend typecheck and diagnostics passed.

## Established Slice: Arrival and Batch Mutation Recovery

Arrival Letter completion now stays visible after request failure, preserves local completion state until server success, reuses its idempotency key on retry, and disables its submit control while pending. Batch notification acknowledge/dismiss now preserves the idempotency key for the same action/event set; failure/retry tests verify stable selected IDs, one final state change, and the reconciled server projection. The combined mutation recovery matrix passed 13 tests; frontend typecheck passed.

## Established Slice: Durable Arrival and Notification Replay

Arrival Letter completion and notification acknowledge/dismiss single and batch mutations now require an idempotency key and persist a player-scoped request hash and response in the same transaction as the mutation. Same-key/same-payload replay returns the stored response; same-key/different-payload reuse returns 409. Notification batch IDs are normalized before hashing. Sect-action and Treaty replay tests also cover committed-response-lost retries; Treaty replay returns the same result and creates exactly one treaty, event, and outbox row.

The focused public API, sect-action, and Treaty route suites passed 23 tests. Three PostgreSQL replay integration tests pass, including concurrent replay and changed-payload conflict. A pristine PostgreSQL 16 database upgrades through migration head `2026_09_29_0030`; no missing runtime tables remain, though `alembic check` remains red on legacy type/constraint/index drift. Atomic refresh rotation, the run-specific chronicle status contract, 332 backend unit tests, frontend typecheck, and production build have passed. Replay cleanup/metrics are implemented. Azure staging is absent, so no active rehearsal report exists.

## Established Slice: Fresh-Player Correctness and Narrative Trust

The 2026-10-03 local playthrough exposed a clean-schema Notifications 500, Annals `undefined` during pending generation, role/name-based invented biographies, contradictory relationship wording, duplicate consequence copy, and a first-choice path that could bypass server-confirmed Arrival completion. Implemented fixes: notification event-type casts, server-confirmed Arrival gate, factual Annals pending/empty copy, explicit-only character vignette fields, relationship type/score distinction with reciprocal event deduplication, and one primary consequence presentation. Registration now flushes the seeded roster before persisting its deterministic opening event; PostgreSQL regression verifies five participants, server response options, and a future question. The fresh-player Notices regression and focused first-session browser tests pass.

AI cost policy is deterministic-first: `ai_llm_min_priority_score` now defaults to 55, routine events use deterministic prose, and pipeline tests verify no LLM call below threshold and one call for a high-value day. Token savings have not yet been measured in production.

## Established Slice: Canonical Opening Scene

Registration persists one deterministic founding scene after flushing the five seeded people, including participant links, tension, response options, and a future question. This bounded opening content requires no LLM call.

**Acceptance**: PostgreSQL registration regression verifies the persisted opening event, all five participant links, server response options, and future question. Arrival/founding browser regressions, 333 backend unit tests, and 64 Chromium E2E tests pass; preserve the Arrival Letter completion gate and migration/data ownership contracts.

## Next Implementation Slice: Moderated First-Session Validation

Run 5-10 moderated mobile/desktop sessions against the persisted opening scene. Measure recall of the primary person, comprehension of the chosen consequence, attribution of cause to the player's choice, and the specificity of the future expectation. Capture confusion and abandonment verbatim. Do not add feature breadth until the acceptance thresholds in `frontend-prototype-audit-and-evolution-plan.md` pass. Remaining release gates include legacy Alembic type/constraint/index drift and a real Azure staging rehearsal.

## Implementation Phases

### Phase 0: Contract and measurement
Files and surfaces:

- `frontend/lib/early-game.ts`
- `frontend/lib/types.ts`
- `frontend/lib/query-keys.ts`
- `frontend/tests/e2e/`
- FastAPI player/sect read projection

Work:

- Add one server-authoritative `chronicle_day` or `sect_age` field to the existing player/sect projection.
- Keep missing age as Day 1.
- Create a single reveal-policy helper used by shell, Today, People, Annals, and Sect.
- Add browser fixtures for Day 1, Day 3, Day 10, and Day 20.
- Add browser coverage for selecting a person, selecting a server-provided response, submitting it,
  and seeing personal plus relational consequence in Today.
- Add product telemetry around chronicle read, person profile open, first response, consequence read, and follow-up link open.
- Record a deterministic founding scene event with the seeded cast at registration so Day 1 starts
  from canonical scene, tension, participants, response options, and a next question.

Acceptance:

- The client never derives age from unrelated timestamps.
- Hidden DNA is never queried or rendered before its era.
- Query keys remain centralized.
- Day-gated direct URLs render a short not-yet-written state.
- Day 1 Today reads its opening scene from the founding event rather than client-authored fallback prose.

### Phase 1: Today causal loop

Primary files:

- `frontend/components/dashboard/dashboard-screen.tsx`
- `frontend/components/chronicles/interactive-narrative.tsx`
- `frontend/app/chronicles/page.tsx`
- `frontend/lib/api.ts`
- `frontend/lib/hooks.ts`

Work:

- Replace generic fallback prose with persisted Arrival or Chronicle data.
- Distinguish canonical event participants from roster fallback.
- Put one concrete human scene above the response choice.
- Generate response options from the event's involved people and context.
- Separate person selection from response selection. The player first chooses who to meet, then
  explicitly chooses how to meet them. Remove generic three-card selection where all options say
  the same thing. Founding responses use
  deterministic response kinds: `stay_with_them`, `ask_what_they_saw`, and
  `invite_them_to_speak`.
- Render `What changed`, `Who noticed`, and `What may come next` after resolution.
- Keep immediate event facts distinct from later storyteller prose.
- Refetch canonical events and chronicles after mutations.
- Promote the immediate canonical consequence into Today’s primary Chronicle surface and render
  the same persisted event context in the selected person's timeline.

Acceptance:

- The first response is a reaction to a concrete event, not an isolated catalog action.
- The player can name the involved people and the tension between them.
- The player can explain both who they chose and how they chose to meet them.
- The response changes a canonical event and returns a server-authored consequence.
- The selected response kind is included in the idempotency hash and canonical event context.
- Today renders response labels and descriptions from the event's `response_options` projection;
  React does not own the founding response catalog.
- A founding response also applies one existing deterministic relationship interaction with the
  founding elder. The result is exposed as prose and a canonical relationship event reference;
  relationship scores remain hidden from the player.
- Today and Chronicles show that consequence without duplicate or contradictory prose.
- The selected person's timeline shows the same persisted consequence instead of generic event copy.
- The player leaves with an unresolved question.
- The immediate result explains how the response changed the selected person's social story.
- The founding response browser test covers the full interaction loop in demo mode.

### Phase 2: Arrival and founding cast

Primary files:

- `frontend/components/dashboard/dashboard-screen.tsx`
- `frontend/components/agents/agent-profile-screen.tsx`
- `frontend/app/agents/page.tsx`
- registration/onboarding API projections

Work:

- Reduce Arrival Letter to a short arrival scene, five names, and one unresolved tension.
- Introduce full cast context progressively instead of giving five equal biographies.
- Give each founding person an observed behavior, current desire, and human tension.
- Persist Arrival Letter completion server-side.
- Use local storage only as demo/offline fallback.

Acceptance:

- A player remembers at least two names after the first session.
- Every founding person is grounded in behavior or canonical fact.
- No client-authored character history is presented as fact.
- The player understands their role as founder/keeper/steward.

### Phase 3: People and relationships

Primary files:

- `frontend/app/agents/page.tsx`
- `frontend/components/agents/agent-profile-screen.tsx`
- relationship read projections

Work:

- Replace roster language with People language.
- Remove loyalty, Qi, affinity, trait-count, and goal-count badges from primary views.
- Show current activity, deeds, memories, bonds, rivalries, and aspirations as prose.
- Replace invented vow/insight cards with a canonical current thread built from the person&apos;s
  event scene, consequence, and next question.
- Put relationship history inside People and relevant Chronicle entries.
- Keep relationship meaning in prose; do not show score deltas in the primary People surface.
- Gate Bonds inside People at Day 3; before then show a short not-yet-written state.
- Do not derive lineage, vows, insights, aspirations, or deeds locally from traits or names.
- Surface one relationship tension before exposing broad relationship navigation.

Acceptance:

- People profiles answer: who are they, what happened to them, who do they care about, and what might they do next?
- Relationship values are never required to understand a relationship.
- A new player can follow a person directly from a Chronicle consequence.

### Phase 4: Annals and Sect history

Primary files:

- `frontend/components/archive/archive-screen.tsx`
- `frontend/components/sect/sect-overview-screen.tsx`
- `frontend/components/sect-evolution/sect-evolution-screen.tsx`

Work:

- Rebuild Annals as a living archive rather than a snapshot dashboard.
- Present epoch continuity, turning points, people, and sect legacy records; do not lead with
  seasonal counts, prestige rankings, ruins totals, or tournament totals.
- Rebuild Sect as historical interpretation rather than KPI presentation.
- Replace identity scores with discoveries, provenance, people, and repeated deeds.
- Make hall discovery a narrative consequence of a server event.
- Remove reputation stars, affinity percentages, and inspect/DNA language.

Acceptance:

- The player can explain what the sect has become using events and people.
- No identity is shown before the server declares a discovery.
- Institutions are understood as consequences of history, not upgrade choices.

### Phase 5: Mobile and return experience

Primary files:

- `frontend/components/layout/app-shell.tsx`
- Today and People screens
- notification integration

Work:

- Day 1-2 mobile navigation contains only Today and People.
- Hide global notification navigation until it carries story-critical material.
- Remove Momentum from the persistent Founding Era shell.
- Add explicit selected-person text, not color-only selection.
- Maintain 44px targets and preserve reading rhythm on narrow screens.
- Add a compact “In motion” or “Next question” state only when backed by canonical lifecycle data.

Acceptance:

- The first screen is readable without a long tutorial scroll.
- The player always knows the current story, current person, current response, and next return question.
- No primary mobile surface is dominated by resource state.

## Product Language Rules

Never use as primary player-facing language:

- Inspect
- DNA
- Canonical
- Operational Pulse
- Daily Energy Budget
- Fog of War
- Roster View
- Affinity Converged
- Specialized Preview Required
- Acknowledge
- Simulation

Prefer:

- Read
- Open
- Set Aside
- Reflect
- Investigate
- Follow
- Listen
- What changed
- Who noticed
- What may come next

## Backend Contracts Required

The frontend must remain presentation-only. Required server projections are:

- `chronicle_day` or `sect_age` on the existing player/sect read model
- event participants and event context sufficient to identify the human scene
- person-targeted response action with ownership validation
- immediate canonical event and consequence for Founding Era
- lifecycle projection with server-owned expected return time
- stable future event identity for delayed actions
- chronicle state distinguishing no event, event pending prose, and load failure
- server-authored discovery event before hall or identity reveal

No client code may calculate reputation, identity, hall readiness, affinity, action resolution, or story causality.

## Verification Plan

Required frontend checks:

```bash
cd frontend
npm run typecheck
npm run build
npm run test:e2e
```

Required backend checks for shared contracts:

```bash
source .venv/bin/activate
pytest -q
alembic heads
```

Focused browser assertions:

- Day 1 shows Today and People only.
- Day 1 hides Diplomacy, Operations, Sect, Evolution, Story Threads, Annals, and decision catalogs.
- Day 1 direct deep links show not-yet-written state.
- Day 3 shows bonds inside People and no Social destination.
- Day 10 shows Annals but not Sect.
- Day 20 shows Sect and nested evolution.
- First response is tied to a named person and canonical event.
- Consequence appears in Today and Chronicles.
- Resource percentages are not primary Founding Era content.

## Definition Of Done

The redesign is complete when:

- a new player understands the first human situation in under two minutes
- a new player can name two founding people after five minutes
- the first choice is a response to a witnessed event
- the first consequence is immediate, canonical, and person-specific
- the player has a clear reason to follow one person
- the first viewport is primarily chronicle and character content
- later systems reveal through history rather than navigation clutter
- testers describe the product as a living record rather than a dashboard
