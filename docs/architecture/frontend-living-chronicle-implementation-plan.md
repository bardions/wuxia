# Living Chronicle Frontend Implementation Plan

> Canonical frontend behavior contract. For the prototype-derived visual language, page composition, and presentation slices, see [`frontend-prototype-audit-and-evolution-plan.md`](frontend-prototype-audit-and-evolution-plan.md). That document is subordinate to this one and must not change canonical data, reveal, or gameplay authority rules.

## Purpose

This is the implementation contract for turning the frontend into the product described by the project vision:

- Chronicle first
- Story first
- Relationship driven
- Identity driven
- History driven

The player should return because people changed, relationships sharpened, discoveries appeared, and the sect's history became more legible. The frontend must not lead with currencies, optimization, hoarding, dashboards, or hidden progression values.

## Product North Star

After five minutes, a new player can answer:

1. What happened today?
2. Who was involved?
3. What changed between them?
4. What can I respond to now?
5. What question should I carry into the next visit?

A successful alpha tester describes a living record of people and consequences, not an administrative control panel.

## Target Session Loop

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

## Information Architecture

### Day 1-2: Founding Era

Visible destinations:

- Today
- People

Today order:

1. Arrival Letter, only until completed
2. Chronicle of the Day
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
- Story Threads
- Gossip page
- Fog of War
- Annals
- halls, schools, traditions, affinity scores, reputation, loyalty, Qi, and Momentum as primary UI

### Day 3-4: Bonds

Visible destinations remain Today and People. Bonds appear inside People and inside relevant Chronicle entries. There is no Social destination.

### Day 5-9: Prose hints

Affinity and identity are expressed only through observed prose:

> Li Shen has begun showing unusual interest in sword practice.

No scores, meters, labels, DNA, or hidden-vector explanations are shown.

### Day 10-19: Annals

Annals becomes available as a living archive:

- Year 1
- Sect founded
- people who joined
- important events
- past chronicles
- discoveries as narrative omens

No hall readiness score or system dashboard is shown.

### Day 20+: Sect history

Sect becomes available as a historical interpretation surface:

- What this sect has become
- people who shaped it
- institutions that emerged from deeds
- traditions that survived repetition
- discoveries that changed its direction

Evolution is nested under Sect. The first hall is presented as:

```text
Narrative -> server discovery -> historical explanation -> player choice
```

It is never presented as a local client score.

## Next Implementation Slice: Authenticated Era-Gate Coverage & Discovery Enforcement

The highest-value validation passes have proven the product contract at the exact reveal boundaries and tied institution reveals to server discoveries:

Completed verification assertions:

- Day 1: `/` presents *Today* with human scene, disciple interaction, immediate consequence, and clean 44px touch targets without premature destinations
- Day 3: `/agents` shows people, social continuity, and lineage tree; dossier timeline and bonds deep-link directly into canonical `/story-chains/[eventId]`
- Day 10: `/archive` shows the living archive hero, epoch narrative, turning points, and remembered sect continuity; Sect history remains hidden
- Day 20: `/sect` and `/sect/evolution` show historical interpretation; Sanctuaries and Hall charters remain disabled until a specific server-declared discovery event is present in the sect's record
- Story Chains: `/story-chains/[eventId]` surfaces disciple memory traces, narrative scene tension, next question, linked relationship state transitions, and chronicle excerpt snapshots
- Martial Circuits & Tournaments: `/archive` presents seasonal tournament annals with match records, victor laurels, and direct links to duel story chains
- Dynamic Reading Time: Hero chronicles, daily accounts, and seasonal annals estimate reading length (e.g., `1 min read`, `2 min read`) to support comfortable reading rhythms
- Theme & Accessibility Contrast: Light/dark palettes enforce strict WCAG AA contrast for text-primary, text-secondary, jade, gold, and cinnabar tokens
- Delayed Missions: Day 20+ decisions and dashboard mandates render dynamic return countdowns and dawn timestamp projections (`expected_return_at`)
- Memorial Hall: Ancestor milestone plaques wire directly to historical epoch annals (`onSelectEra`)
- Gossip & Rumors: `/gossip` exclusively projects real relationship tension/admiration delta shifts and witnessed event tensions into grounded rumors linking back to `/story-chains/[eventId]`
- Diplomacy Chronicles: `/diplomacy` attaches narrative breach/fulfillment chronicles, impending expiration warnings, and provincial hegemony transition story threads to landmarks
- Offline Mode Indicator: [AppShell](frontend/components/layout/app-shell.tsx) displays an elegant status banner (*"Reading from Ancestral Memory"*) when disconnected, gracefully serving cached chronicles
- Admin Telemetry Deep-Links: Operational alerts on `/operations` link directly to chronicle and story queue pipeline traces
- Cost Minimization: Server-side engagement telemetry storage and log analytics ingestion are disabled by default (`ENABLE_SERVER_TELEMETRY=false`, `ENABLE_LOG_ANALYTICS=false`) to eliminate database write volume and monitoring spend until live release
- Offline PWA Reflection: Service worker caches historical chronicles, dossiers, relationship logs, and archive snapshots for offline reading rhythm
- Mobile (<380px): Viewports preserve 44px touch targets, readable scene layouts, and wrap without horizontal overflow

Required backend contract assertions:

- `sect_age` or `chronicle_day` remains the sole authority for reveal gates
- People surfaces read only canonical current thread and relationship continuity data
- Annals surfaces read only epoch narrative, major turning points, and remembered sect continuity
- Sect history surfaces read only institutions, traditions, and deeds that the server has already declared

Required product rule:

- if the server has not yet declared a discovery or institution, the UI must show a missing or not-yet-written state, never a guessed story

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
