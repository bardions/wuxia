# Closed Alpha Recovery Implementation Plan

**Date**: 2026-09-23  
**Source**: `docs/package/26_CLOSED_ALPHA_ROOT_CAUSE_ANALYSIS_2026-09-21.md`  
**Objective**: Convert the closed-alpha findings into a deterministic, testable recovery sequence before the next player cohort.

---

## Executive Decision

Do not run another broad alpha yet. Run a focused recovery build first.

The recovery order is:

1. Make the first session causally complete.
2. Make the founding cast memorable.
3. Make each daily return anticipatory.
4. Make progression visible and impossible to dead-end.
5. Re-test with a small moderated cohort.
6. Only then expand retention and realm scope.

The primary success condition is not visual approval. It is comprehension:

> After 30 minutes, a new player can name two people, explain what changed today, identify their next action, and state why tomorrow may matter.

## Implementation Status (2026-09-23)

Phase 1 (First-Session Causal Loop), Phase 2 (Character Attachment and Social Meaning), Phase 3 (Daily Return and Anticipation), and Phase 4 (Progression and Navigation Stabilization) are implemented and locally verified:

- founding mission copy says `Choose Disciple to Train`
- selected disciple and training response are explicit
- post-action state presents a consequence panel and a next-chapter CTA
- founding completion is server-event driven rather than mutation-local
- the backend emits the full founding chapter progression through Chapter 6
- the completed founding sequence unlocks the broader realm before the Day 20 fallback
- deterministic founding cast identity fields (dilemma, fear, ambition, speech cue, social stake, opening line) provisioned in backend roster and traits
- character dossier & personal stakes cards render on agent profile and roster surfaces
- relationship surfaces present human-readable relationship direction (`Deepening Bond`, `Rising Tension`), source event link, and social meaning alongside diagnostic scores
- arrival letter and disciple selection surfaces display each character's distinct voice, dilemma, and personal stake
- daily chronicle pipeline deterministically projects structured facts (`what_changed`, `who_changed`, `why_it_matters`, `what_happens_next`, `future_pressure`, `unresolved_question`)
- fallback daily narrative concludes with a forward-looking hook and tomorrow's unresolved pressure
- broadsheet chronicle layout and morning dispatch hero feature an explicit "Tomorrow's Horizon • Anticipation & Future Stakes" section with countdown dispatch framing (`Next Dawn Dispatch • 06:00`)
- replaced day-only route gates with milestone predicates (`evaluateMilestones`) across People, Social Bonds, Lineage Tree, Decisions, Annals, and Realm
- locked route screens name the exact milestone required, the next action, and present a Founding Progress Rail checklist
- desktop sidebar features an explicit Founding Progress Rail displaying the current chapter, progress meter, and the next unlock condition
- completing Founding Chapter 6 immediately unlocks the full realm navigation and daily decisions

Verification:
- backend chronicle pipeline / founder roster / domain unit tests: 329 passed
- full Playwright route suite (covering new player, Chapter 3 player, and completed-founding player): 19 passed
- frontend typecheck: clean

Phase 5 is now in progress with two small visual hierarchy slices:

- the dashboard mandate removes the first-view diagnostic attention percentage and emphasizes one primary decision action
- alternate dashboard opportunities remain available as quieter inspection links
- People roster cards replace generic filler with canonical character summaries and opening lines
- the frontend theme now follows the audited prototype's light parchment, cream surface, sepia rule, editorial serif, and restrained jade-accent language
- the dashboard hero uses flatter editorial framing and a serif-led chronicle hierarchy instead of a heavy dark card treatment

The next Phase 5 slice is mobile and accessibility polish: verify the first viewport at 390px, 768px, and desktop widths, then address any clipped text, competing actions, focus-order issues, or touch-target regressions found by browser checks.

---

## Phase 0 — Baseline and Instrumentation

**Duration**: 1–2 days  
**Priority**: P0  
**Owner boundary**: Product + QA + Backend

### Work

- Create a baseline alpha cohort report from the existing telemetry.
- Track these events by player and session:
  - `arrival_letter_completed`
  - `decision_completed`
  - `relationship_history_loaded`
  - `chronicle_open`
  - `return_after_consequence`
  - `milestone_recalled`
  - `next_action_clicked`
- Add a player/session identifier to UI test evidence and cohort exports.
- Add a local time-advance/rehearsal fixture so Day 1, Day 2, and Day 7 behavior can be tested without waiting for wall-clock time.

### Acceptance criteria

- Admin metrics can distinguish first-session completion from later return.
- A deterministic test can create a player, complete a decision, advance simulated time, and verify a return signal.
- No new telemetry event is emitted from a background query unless its meaning is explicitly `*_loaded`.

### Gate

No UX changes are evaluated until the baseline and event vocabulary are stable.

---

## Phase 1 — First-Session Causal Loop

**Duration**: 3–5 days  
**Priority**: P0  
**Owner boundary**: Backend + Dashboard frontend

### Work

#### Backend

- Keep the founding sequence server-authoritative.
- Persist a canonical founding chapter event for every completed training response.
- Persist the next canonical scene in the same transaction when the next chapter exists.
- Return explicit mutation fields:
  - `chapter_completed`
  - `next_chapter`
  - `next_event_id`
  - `next_action_label`
  - `next_action_target`
- Ensure replaying the same idempotency key returns the same chapter result without duplicate scenes.

#### Frontend

- Replace the mission header with:
  - `Choose Disciple to Train`
  - `Founding Chapter N of 6`
- After success, show one consequence panel with:
  - what the disciple did
  - who reacted
  - what relationship changed
  - the next canonical scene
  - one primary `Proceed to Chapter N` action
- Remove duplicate consequence copies and contradictory labels.
- Do not use local mutation state to invent chapter progress.
- When Chapter 6 completes, show `Enter the Living Realm` and unlock the next surfaces from canonical state.

### Acceptance criteria

- A fresh player can complete Chapters 1–6 in one moderated session.
- Every action creates a visible canonical consequence within one response/refetch cycle.
- Refreshing the page never loses the current chapter.
- A failed mutation leaves Momentum and chapter state unchanged.
- The founding-flow Playwright test covers a full Chapter 1 → Chapter 2 transition and a Chapter 6 unlock state.

### Gate

Any dead-end after a successful action is a release blocker.

---

## Phase 2 — Character Attachment and Social Meaning

**Duration**: 1 week  
**Priority**: P0  
**Owner boundary**: Narrative-safe backend projections + frontend

### Work

#### Character identity

- Add deterministic founding-cast identity fields to the existing agent traits/memory model:
  - personal dilemma
  - fear or pressure
  - ambition
  - speech/behavior cue
  - current relationship stake
- Render these as concise dossier vignettes, not stat dumps.
- Ensure each founding character has one distinct opening line or reaction.

#### Action reactions

- Extend canonical action context with fact-grounded reaction fields:
  - `actor_reaction`
  - `witness_reaction`
  - `social_pressure`
  - `future_hook`
- Keep all values deterministic and authored by domain services.
- The AI storyteller may render these facts but may not invent them.

#### Relationship surfaces

- Replace raw `+18 bond` as the primary message with:
  - relationship direction
  - human-readable meaning
  - source event
  - future leverage or tension
- Keep numeric deltas as secondary diagnostic context.

### Acceptance criteria

- In a moderated test, players can answer who Mei, Li Shen, and Elder Ren are without opening raw stats.
- Every founding action shows at least one affected person’s reaction.
- Each relationship change names the social consequence and source event.
- Profile pages show one current milestone and one unresolved personal thread.

### Gate

If characters still feel interchangeable after 30 minutes, pause feature expansion and add more grounded reaction content.

---

## Phase 3 — Daily Return and Anticipation

**Duration**: 1 week  
**Priority**: P0  
**Owner boundary**: Simulation + chronicle pipeline + notifications

### Work

- Require every daily chronicle to contain:
  - `what_changed`
  - `who_changed`
  - `why_it_matters`
  - `what_happens_next`
  - one unresolved question or scheduled pressure
- Add a deterministic future-pressure projection for the next daily cycle:
  - rival arrival
  - disciple disagreement
  - training breakthrough attempt
  - unresolved treaty or landmark pressure
- Add visible countdown/return wording only when backed by `expected_return_at` or a scheduled canonical event.
- Fan out notifications only for meaningful discoveries, relationship shifts, or external pressure.

### Acceptance criteria

- A player can state a reason to return tomorrow after the first session.
- Every daily chronicle has one forward-looking hook.
- Notification content links back to a canonical event or scheduled action.
- No notification is emitted for a projection that the simulation has not written.

### Gate

No claim of retention improvement until a cohort sees and interacts with these hooks.

---

## Phase 4 — Progression and Navigation Stabilization

**Duration**: 3–4 days  
**Priority**: P0  
**Owner boundary**: Frontend shell + progression services

### Work

- Keep the full navigation hidden until the relevant canonical milestone exists.
- Never show a clickable route that only renders a generic locked page unless the route has a clear progress reason and next action.
- Replace day-only gates with milestone predicates:
  - People: available immediately
  - Relationships: first relationship event
  - Decisions: founding completion or explicit daily decision event
  - Annals: first seasonal snapshot
  - Realm: founding charter or recognition event
- Add an explicit progress rail showing:
  - current chapter
  - completed milestones
  - next unlock condition
  - current next action

### Acceptance criteria

- A new player sees no more than one unavailable surface in the first session.
- Every locked feature names the exact event or milestone required.
- Completing the founding sequence unlocks the next surface without waiting for Day 20.
- Navigation tests cover a new player, a Chapter 3 player, and a completed-founding player.

### Gate

A route is not considered shipped if a tester can click into it and cannot tell how to proceed.

---

## Phase 5 — Visual and Information Hierarchy Pass

**Duration**: 3–5 days  
**Priority**: P1  
**Owner boundary**: Principal UX/frontend

### Work

- Keep the current higher-contrast palette, but reduce visual density.
- Establish one primary action per screen.
- Reserve card emphasis for decisions, milestones, notifications, and individual dossiers.
- Remove raw percentages from first-view surfaces; move them into expandable detail.
- Use consistent labels and button hierarchy:
  - primary: one decisive action
  - secondary: inspect/recall
  - tertiary: export/filter
- Validate at 390px, 768px, and desktop widths.
- Add accessibility checks for focus order, contrast, labels, and touch targets.

### Acceptance criteria

- Five-second comprehension test identifies the primary action without explanation.
- No first viewport contains more than one competing primary CTA.
- No important text or button is clipped at mobile width.
- Automated Playwright + accessibility checks pass.

### Gate

Do not treat visual polish as complete unless comprehension metrics improve.

---

## Phase 6 — Moderated Alpha Re-test

**Duration**: 3–5 days  
**Priority**: P0  
**Owner boundary**: Product + QA

### Cohort

- 5 new players
- 5 returning players from the previous cohort
- desktop and mobile coverage
- moderated first session, then unmoderated Day 1/Day 2 return

### Tasks

1. Register and complete arrival.
2. Complete Chapter 1.
3. Explain what changed.
4. Identify the next action without assistance.
5. Name two characters and their current stakes.
6. Return after simulated next-day pressure.
7. Explain how the sect changed since the first session.

### Pass criteria

- 80% complete Chapter 1 without assistance.
- 80% identify the next action correctly.
- 70% name at least two characters and their stakes.
- 70% return for the next simulated day.
- 0% encounter a progression dead-end.
- Median first-session time-to-next-action is under 2 minutes.

---

## Risk Ownership and Release Gates

| Risk | Owner | Local evidence | External evidence | Release status |
|---|---|---|---|---|
| Founding progression dead-end | Backend + frontend | Chapter 1–6 Playwright flow | Moderated cohort | P0 |
| Character attachment | Product + narrative UX | Dossier/reaction tests | Player recall interviews | P0 |
| Daily return motivation | Simulation + chronicle | Forward-hook contract tests | D1/D3/D7 cohort data | P0 |
| Navigation confusion | Frontend | route gating Playwright tests | First-session observation | P0 |
| Visual density | UX | accessibility and viewport tests | 5-second comprehension test | P1 |
| Deployment contract | Platform | local readiness gate | Azure/staging rehearsal | P0 |
| Retention proof | Product analytics | deterministic cohort fixtures | real cohort telemetry | P0 |

## Definition of Done for the Next Alpha

The next alpha is ready only when:

- the local readiness gate is green
- the Chapter 1–6 flow is green
- the first-session moderated pass criteria are green
- no route dead-ends without an explicit reason and next action
- characters have visible, deterministic stakes and reactions
- each daily chronicle ends with an honest forward hook
- staging deployment and runtime smoke tests are green
- retention data is being collected from real players

## Explicit Non-Goals

- No new economy or currency.
- No AI gameplay authority.
- No irreversible class selection.
- No large visual redesign without a measured comprehension benefit.
- No public/open alpha before the cohort retention gate is satisfied.
