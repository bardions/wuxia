# Frontend Prototype Audit and Evolution Plan

**Date**: 2026-09-24  
**Last reviewed**: 2026-09-28
**Reference prototype**: `https://chronicles-of-the-unknown-ui.v0.build/`  
**Product source of truth**: `docs/package/01_PROJECT_VISION.md` and `docs/architecture/frontend-living-chronicle-implementation-plan.md`

**Document role**: Companion visual and interaction plan. The living-chronicle implementation plan is the canonical contract for product behavior, reveal timing, data boundaries, and route acceptance. This document explains how the audited prototype should influence presentation and frontend composition without overriding that contract.

## Executive Decision

Adopt the prototype's **editorial living-record structure** as the frontend direction, while keeping Wuxia's server-authoritative event, reveal, relationship, and chronicle contracts intact.

The prototype succeeds because it makes the player feel they are reading a young sect's history rather than operating a dashboard. We should borrow its information hierarchy, navigation rhythm, typography, and page composition. We should not copy its static facts, invented cast history, fixed day labels, or unverified future claims.

The target frontend question remains:

> What happened today, who changed, what does it mean, and what can I carry into tomorrow?

## Current Implementation State

Reviewed 2026-09-28. The presentation roadmap slices are implemented across Today, Chronicle, People, Annals, Sect, and the shared navigation shell:

- Today and Chronicle use shared editorial framing, server-backed event/chronicle text, and explicit missing-record states instead of invented scene details.
- People is role-grouped and behavior-led; event-derived behavior links to its source thread, with deterministic authored identity vignettes used only when no event behavior exists.
- Annals presents a chronological event timeline while retaining seasonal snapshots, epoch summaries, tournament annals, memorial navigation, and exports.
- Sect is an interpretation surface for identity, people, traditions, institutions, reputation, and milestones; missing values are presented as not recorded rather than inferred lore.
- Mobile navigation uses Today, Chronicle, Sect, People, and Annals when unlocked. Active destinations expose `aria-current="page"`; reveal gating remains milestone-aware.
- Narrative QA removed unsupported regions, omens, prices, obligations, and external reputation claims from short-read fallbacks. Canonical event, dossier, evolution, and deterministic identity sources remain authoritative.
- Short-read contract regression coverage now verifies factual empty states on Today, Chronicle, and Sect; desktop/mobile current-page semantics; Day 1 hiding Annals and Decisions; and mobile content clearance below the fixed navigation.
- The empty-dossier regression exposed a client-derived Sect historical title. `/sect` now shows `No historical title recorded` unless the public dossier supplies a title.
- People and Story Thread provenance coverage now verifies latest participant-event behavior and exact source-thread targets, selected-event relationship/chronicle association, and explicit-memory-only rendering.
- Removed invented Story Thread memories derived from participant roles and fixed event-type prose from People timelines; when canonical memory or event narrative is absent, the UI uses a factual empty state.
- Cross-surface event parity now has a shared route fixture that follows one event across Today, Chronicle, People, the person dossier, and Story Thread, checking its consequence, unresolved question, relationship hook, chronicle text, and event-ID links.
- Chronicle detail now selects the event matching the persisted chronicle's `event_id` before rendering immediate event context, preventing a newer unrelated event from being paired with that chronicle.
- Missing-projection resilience now has independent route coverage for absent explicit memories, absent chronicles, and absent relationship transitions. Tests assert that event scene/consequence and any still-present projections remain visible, while the missing section uses a neutral absence state.
- The relationship-absence case also covers the person dossier: its event timeline remains visible while the relationship panel reports that no relationship has entered the story.
- Loading/read-failure semantics now distinguish pending and failed event, chronicle, and relationship reads from authoritative empty states on Story Thread, the Chronicle reader, and person dossiers.
- Story Thread detail and index, Chronicle, and profile surfaces expose retry actions; already-loaded canonical facts/projections remain visible during a refresh failure, and empty cached data is not mislabeled as authoritative absence.
- Route-state consistency now extends to People roster, Sect overview/evolution, and Annals snapshots, public dossier, event timeline, and participant names. Pending, failure, successful-empty, and recovered states are distinct; retry preserves available canonical roster/archive data.
- Notifications now separates unread-summary and inbox-page failures from a quiet inbox, offers independent retries, and retains successfully loaded notifications when the summary fails.
- Diplomacy now reports treaty, rival, realm-feed, landmark, and source-event read failures independently; failed reads do not become empty-record claims, available sibling projections remain visible, and tab counts use loading/unavailable markers instead of false zeroes.
- Recovery coverage confirms notification acknowledge and dismiss mutations still execute after query recovery and treaty proposal remains available during treaty-read failure.
- Post-mutation reconciliation tests verify acknowledge updates unread count, dismiss removes only its target row, and treaty proposal returns one server-confirmed treaty that remains singular after tab navigation.
- Treaty proposal mutation awaits Diplomacy query invalidation so async completion includes active treaty projection reconciliation.

Recorded verification includes frontend typecheck, the earlier 19-test route baseline, focused founding-flow and People/profile tests, and the Chronicle responsive check at 390px and 768px. The People/Sect/Annals route-state matrix passed 10 tests. The final Notifications/Diplomacy group passed 7 tests, including BFF and breach/expiration coverage, independent sibling-query failures, and post-mutation reconciliation checks. Playwright continues to log backend `ECONNREFUSED 127.0.0.1:18000` from the frontend server while route fixtures intercept data; these logs have not represented route-test failures.

## Next Roadmap Slice: Mutation Failure and Idempotent Retry

Successful writes now reconcile against server-backed read projections. Next, verify recoverable write failures and retry behavior without duplicate notification actions or treaty proposals.

- Simulate a failed acknowledge/dismiss response followed by a successful retry; verify the same event receives one effective state change and the mutation error remains distinct from query errors.
- Simulate a failed treaty proposal followed by a retry using the same idempotency key; verify at most one canonical treaty appears after projection refresh.
- Confirm pending controls prevent accidental duplicate submissions while retrying.
- Retain all route-state, event-parity, missing-projection, era-gate, and responsive Chronicle tests.

**Acceptance**: retrying a failed write with its original idempotency key produces one authoritative state change and one reflected record, with mutation failures clearly distinct from read failures. No simulation, event projection, or gameplay behavior changes are in scope.

## Prototype Audit

### Today / Chronicle of the Day

The prototype's first screen contains:

1. A restrained masthead: sect identity, living-chronicle subtitle, theme toggle, settings.
2. A temporal kicker: `Third Dawn · Year One`.
3. One editorial headline: `Chronicle of the Day`.
4. A lead narrative paragraph with a drop cap.
5. `The Situation Now`: one concrete social situation with named people.
6. `Those Present`: compact person links with role labels.
7. `One Decision`: three human responses with short descriptions.
8. `Looking Ahead`: several explicit future pressures.
9. A fixed five-item mobile navigation: Today, People, Annals, Sect, Notices.

**Why it works**: it mirrors the product vision's required session loop: arrive, understand one event, meet the people, choose a response, and leave with an unanswered question.

**Wuxia adaptation**:

- `Chronicle of the Day` reads persisted chronicle output and canonical event context.
- `The Situation Now` reads `scene`, `what_changed`, `why_it_matters`, and relationship context.
- `Those Present` reads event participants first, with roster fallback only when no participants exist.
- `One Decision` reads server-projected `response_options`; the client never owns response catalogs.
- `Looking Ahead` reads `future_hook`, `what_happens_next`, scheduled event pressure, and `next_question`.
- Every person and story link must resolve to `/agents/{id}` or `/story-chains/{eventId}`.

### People / The People

The prototype groups the roster into human roles:

- who holds the sect together: master/founder
- who keeps its standards: elders
- who will inherit it: disciples

Each person is represented by a name, role, and observed behavior rather than a stat block. The page closes with a continuity sentence: the sect is young and the names will fill volumes.

**Why it works**: it makes the cast memorable through witnessed behavior. This directly supports the 30-minute cultivator test and the vision's emotional-attachment goal.

**Wuxia adaptation**:

- Keep deterministic character vignettes from `frontend/lib/agent-identity.ts`.
- Prefer current canonical behavior, event consequence, goal, memory, and relationship hook over generic archetype copy when projections exist.
- Keep loyalty, affinity, and bond scores secondary or expandable.
- Keep unavailable memories, skills, and active story chains honest and visibly unavailable.

### Annals / The Living Archive

The prototype presents a chronological historical record:

- epoch heading and year
- dated turning-point entries
- event category such as Arrival, Tradition, Discovery, or Rivalry
- a prose explanation
- linked people involved
- a closing line that the next page waits for tomorrow

**Why it works**: history is presented as accumulated meaning, not a list of database rows. Traditions emerge from events and are explained in human language.

**Wuxia adaptation**:

- Use the existing `/archive` route and canonical seasonal/epoch projections.
- Render only server-declared milestones, discoveries, institutions, and tournament annals.
- Link each milestone to its people, source event, chronicle, or story chain.
- Keep future historical entries out of the UI until their canonical event exists.
- Preserve the reveal policy: Annals at the first seasonal snapshot or its existing authoritative milestone.

### Sect / What We Have Become

The prototype treats the sect as an interpretation surface rather than a management dashboard:

- identity name and founding place
- a short statement of character
- founders
- traditions and why they began
- institutions and their practical meaning
- how external groups speak about the sect
- historical milestones
- a cautious `What We Are Becoming` closing interpretation

**Why it works**: it fulfills the vision's promise of emergent identity. The sect is described as the history of repeated deeds, not as a menu selection or hidden DNA meter.

**Wuxia adaptation**:

- Use server-declared `identity_summary`, mastery discoveries, institutions, traditions, reputation events, and historical milestones.
- Render a missing-state explanation when no canonical identity or institution exists.
- Never expose hidden affinity vectors as the primary experience.
- Treat `What We Are Becoming` as a deterministic projection of existing evolution state, not a client prediction.

### Notices / Notifications

The prototype uses `Notices` as a compact daily-return destination with an unread count in navigation.

**Wuxia adaptation**:

- Keep the existing notification read-state and event links.
- Prioritize meaningful discovery, relationship shift, external pressure, and scheduled-event notices.
- Do not emit or display a notice for an unmaterialized projection.
- Use the notice headline as a return invitation, with the source event and story chain one step away.

## Product Vision Comparison

| Prototype strength | Vision alignment | Required guardrail |
|---|---|---|
| Chronicle-first landing page | Directly matches the product hierarchy | Never lead with Momentum, Qi, or management rows |
| One concrete situation | Supports emotional legibility | Situation must come from canonical event context |
| Named people in every important scene | Supports Agents and Relationships attachment | Names must come from event participants or read projections |
| One decision with three human responses | Supports the daily retention loop | Options must be server-authored and idempotent |
| Looking Ahead section | Supports daily return and anticipation | Future pressure must be scheduled or canonically projected |
| Behavior-led People page | Supports the 30-minute cultivator test | No invented history or inferred hidden causes |
| Narrative Annals | Supports memory, legacy, and institutional history | Only render server-declared milestones |
| Sect identity interpretation | Supports emergent sect identity | Never turn hidden DNA into a player-facing stat screen |
| Five-item mobile nav | Supports mobile-first comprehension | Items must be milestone-aware and route-safe |
| Warm editorial visual language | Helps the game feel like a living chronicle | Preserve contrast, touch targets, and reduced-motion behavior |

## Frontend Implementation Plan

### Slice 1: Chronicle Shell Alignment

**Goal**: Make Today read like the prototype's `Chronicle of the Day` while preserving the current founding loop.

**Work**:

- Add a shared `ChronicleMasthead` with sect identity, era/day kicker, theme control, and settings action.
- Add a shared `ChronicleSection` primitive for eyebrow, serif heading, rule, and narrative body.
- Recompose Today into: situation, people present, one decision, immediate consequence, looking ahead.
- Move duplicate dashboard opportunity cards below the primary human response or into a secondary destination.
- Keep one primary CTA per viewport.

**Owner surfaces**: `frontend/components/dashboard/dashboard-screen.tsx`, `frontend/components/chronicles/newspaper-layout.tsx`, `frontend/components/layout/app-shell.tsx`.

**Acceptance**:

- A new player can identify the current situation and primary response within five seconds.
- The first viewport contains one primary CTA.
- No client-authored narrative is introduced.

### Slice 2: Shared Editorial Design Tokens

**Goal**: Make the prototype language consistent across routes rather than only on Today.

**Work**:

- Centralize parchment, cream, ink, sepia-rule, jade, cinnabar, and muted-gold tokens.
- Add shared classes for editorial rules, narrative lead, compact person link, milestone entry, and future-pressure callout.
- Standardize border radius and shadow use: flatter page sections, framed cards only for decisions, milestones, notifications, and dossiers.
- Validate light and dark themes separately; the prototype-inspired light theme is the default, not a removal of dark mode.

**Owner surfaces**: `frontend/app/globals.css`, `frontend/app/layout.tsx`, shared layout/components.

**Acceptance**:

- The same visual language is recognizable on Today, People, Annals, and Sect.
- Text-primary, text-secondary, jade, gold, and cinnabar retain WCAG AA contrast.
- Reduced-motion behavior remains intact.

### Slice 3: People as a Living Cast

**Goal**: Make the roster a set of memorable observed people, not a grid of stats.

**Work**:

- Group agents by canonical role and relationship relevance.
- Show one observed behavior or current thread per person.
- Keep the current vignette, dilemma, ambition, and opening line on the profile, but lead with the latest canonical behavior when available.
- Add compact links from people cards to the source event or active thread.
- Move raw percentages behind a detail affordance or below the narrative identity.

**Owner surfaces**: `frontend/app/agents/page.tsx`, `frontend/components/agents/agent-profile-screen.tsx`, `frontend/components/agents/lineage-map.tsx`.

**Acceptance**:

- A player can answer who two founding characters are without opening raw stats.
- Every displayed behavior has a canonical event, memory, goal, or authored deterministic identity source.
- Empty states explain what has not yet entered the record.

### Slice 4: Annals as a Timeline of Meaning

**Goal**: Make archive history feel like a living lineage book.

**Work**:

- Use an epoch header, dated milestone entries, categories, prose, participants, and source links.
- Add event-type visual markers without encoding meaning only by color.
- Make seasonal/tournament annals use the same milestone primitive.
- Add a clear end-of-record state: `The next page waits for the next canonical event.`

**Owner surfaces**: `frontend/app/archive/page.tsx`, archive/annals components, story-chain links.

**Acceptance**:

- Annals answer what the sect remembers and why it mattered.
- No institution, tradition, or discovery appears before its server event.
- Every milestone can be traced to a source event or canonical archive projection.

### Slice 5: Sect as Interpretation, Not Administration

**Goal**: Make `/sect` explain what the sect has become and what it may become next.

**Work**:

- Add sections for character, founders, traditions, institutions, reputation, historical milestones, and becoming.
- Replace repeated meters and raw identity values in the first viewport with prose interpretation.
- Keep detailed evolution diagnostics available as secondary inspection content.
- Use explicit not-yet-written states for missing identity, traditions, or institutions.

**Owner surfaces**: `frontend/app/sect/page.tsx`, `frontend/app/sect/evolution/page.tsx`.

**Acceptance**:

- A player can describe the sect's current identity in human terms.
- The first hall is presented as discovery -> explanation -> choice.
- No local score or guessed future is presented as a canonical fact.

### Slice 6: Navigation and Mobile Rhythm (Implemented)

**Goal**: Match the prototype's calm five-item mobile navigation while preserving Wuxia's milestone gates.

**Work**:

- Use Today, Chronicle, Sect, People, and Annals as the primary mobile destinations when each route is available.
- Keep notifications reachable from the shared header and desktop navigation; show unread state there rather than displacing a core mobile reading destination.
- Keep route labels short and stable; use badges only for unread notifications.
- Keep locked destinations hidden or replace them with one clear progress reason, never a dead clickable page.
- Validate 390px, 768px, and desktop layouts with screenshots and no-horizontal-overflow checks.
- Validate keyboard order, visible focus, 44px minimum touch targets, and meaningful accessible names.

**Owner surfaces**: `frontend/components/layout/app-shell.tsx`, route pages, Playwright fixtures.

**Acceptance**:

- Five-second comprehension identifies Today as the primary destination and the current action.
- Mobile navigation does not obscure content or compete with the primary response.
- Direct URLs remain milestone-safe.

## What Not To Copy

- Static names, facts, dates, and prose from the prototype.
- Prototype-only future events that have not been materialized by simulation.
- Fixed day labels such as `Third Dawn` when the server has not declared the current chronicle day.
- Decorative texture that reduces contrast or creates motion/performance problems.
- A sect identity that is selected or implied before the evolution system declares it.
- A purely visual `Notices` badge without a real notification event and read state.

## Verification Plan

For every slice:

1. Run frontend typecheck.
2. Run the narrow route test for the touched surface.
3. Run mobile viewport checks at 390px and 768px.
4. Run desktop route checks.
5. Verify no horizontal overflow and no clipped primary action.
6. Verify keyboard focus order and accessible names.
7. Run the full route suite before marking the slice complete.

The prototype audit is successful only when the style improves comprehension without weakening canonical data boundaries.
