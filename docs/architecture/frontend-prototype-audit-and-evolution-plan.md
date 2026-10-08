# Frontend Prototype Audit and Evolution Plan

**Date**: 2026-09-24  
**Last reviewed**: 2026-10-03
**Reference prototype**: `https://chronicles-of-the-unknown-ui.v0.build/`  
**Product source of truth**: `docs/package/01_PROJECT_VISION.md` and `docs/architecture/frontend-living-chronicle-implementation-plan.md`

**Document role**: Companion visual and interaction plan. The living-chronicle implementation plan is the canonical contract for product behavior, reveal timing, data boundaries, and route acceptance. This document explains how the audited prototype should influence presentation and frontend composition without overriding that contract.

## Executive Decision

Adopt the prototype's **editorial living-record structure** as the frontend direction, while keeping Wuxia's server-authoritative event, reveal, relationship, and chronicle contracts intact.

The prototype succeeds because it makes the player feel they are reading a young sect's history rather than operating a dashboard. We should borrow its information hierarchy, navigation rhythm, typography, and page composition. We should not copy its static facts, invented cast history, fixed day labels, or unverified future claims.

The target frontend question remains:

> What happened today, who changed, what does it mean, and what can I carry into tomorrow?

## Current Implementation State

Reviewed against a fresh local player journey on 2026-10-03. The presentation roadmap slices are implemented across Today, Chronicle, People, Annals, Sect, and the shared navigation shell, but the first-player path still has release-significant correctness and trust defects.

- Short-read copy and missing-data states remain grounded in canonical event, dossier, evolution, or deterministic identity sources.
- Navigation exposes milestone-aware destinations and `aria-current="page"`; responsive Chronicle coverage remains at 390px and 768px.
- People and Story Thread preserve event provenance, source links, relationship transitions, chronicle excerpts, and explicit memories; participation alone does not fabricate memory.
- Cross-surface event parity binds Chronicle context to `chronicle.event_id` and follows one event through Today, Chronicle, People, profile, and Story Thread.
- Pending, failed, successful-empty, and recovered reads are distinguished across Story Thread, Chronicle, People, Sect/evolution, Annals, Notifications, and Diplomacy; retries preserve available sibling projections.
- Mutation recovery now covers founding decisions, Sect rename, individual and batch notification actions, treaty proposal, and Arrival Letter completion.
- Notification and founding retries preserve idempotency keys per event/action or unchanged response payload; treaty proposal keys persist for unchanged payloads; Arrival Letter completion reuses its key and waits for server success before changing local completion state.
- Successful notification/treaty mutations reconcile server projections; treaty proposals and batch/single notification actions are covered against duplicate rows/effects.
- Durable, player-scoped server replay now covers Arrival Letter completion and notification acknowledge/dismiss single and batch mutations. Same-key/same-payload retries return the stored response; changed-payload reuse conflicts. The migration and ORM are registered, and frontend mutations forward stable keys.
- Sect-action and Treaty replay tests cover committed-response-lost retries; Treaty replay returns the same result with exactly one treaty, event, and outbox record. PostgreSQL 16 integration now passes for sequential sect-action replay and concurrent Arrival Letter replay, with one durable replay row and matching responses.
- Fresh-player local playthrough on PostgreSQL 16 initially exposed a missing opening event caused by registration querying unflushed seeded agents. Registration now explicitly flushes the deterministic roster before writing the founding scene; PostgreSQL regression verifies the event, five participants, tension/question, and server response options. Today/Arrival are server-gated, unsupported biography inference is removed, relationship rows/labels are reconciled, and the consequence is shown once.
- Annals displayed literal `undefined` while also showing `chronicle is gathering`; Notices returned HTTP 500 on a fresh account because its event-type predicate compared the migration-created `VARCHAR` column to a PostgreSQL enum bind. The API error was reproduced immediately after fresh registration.
- At 390px, the page had no horizontal overflow, but Today exceeded 5,000px of document height and repeated the same consequence in multiple sections. The shared mobile header also showed weak sect-name contrast in the tested light theme. The Next.js dev badge overlapped the bottom navigation during local development; verify production separately before treating that as a release defect.

Verification: the focused public API, sect-action, and Treaty route suites passed (23 tests); all three replay Postgres tests and the sequential/concurrent refresh Postgres tests passed. A pristine PostgreSQL 16 database upgrades through `2026_09_29_0029`; no missing runtime tables remain. The forward-only checker passes with one head. `alembic check` still reports legacy type/constraint/index drift, so the CI drift gate remains open. The historical `0019` correction is a deliberate exception to append-only practice because its missing prerequisite prevented any later corrective revision from running; `0025` preserves the already-stamped upgrade path. The simulation status now exposes a run-specific persisted `chronicle_id`, and production smoke requires `completed` plus that ID. Backend unit tests (332), frontend typecheck, focused simulation tests, compilation, and whitespace checks passed. Azure preflight found no `wuxia-api-staging` app, so no active rehearsal report exists.

## Fresh-Player Remediation Roadmap (2026-10-03)

### Next Product Sprint: People Before Sect (2026-10-06)

Five new players reported weak choice meaning, text-heavy screens, a premature sect-foundation decision at founding completion, insufficient character attachment, and a management-game feel after the tutorial. Treat this as directional qualitative evidence, not a retention estimate. The next four-week implementation plan is [`people-before-sect-sprint-plan.md`](people-before-sect-sprint-plan.md).

**Interaction constraint:** Every core interaction must deliver useful value in under 60 seconds. A return visit should answer “What happened to Mei?” with a person-specific status and source; deeper reading is optional, not required to understand the change. The timed acceptance protocol is defined in `frontend-living-chronicle-implementation-plan.md` and the sprint plan.

The sprint changes the founding finish from identity selection to an evidence-backed recap, and makes concise status indicators accompany story text across the first-session flow. Status must summarize canonical state, not invent scores or outcomes. Priority order: one relationship-first opening and visible consequence; two deterministic persisted cast variants; then early chronicle rendering and Playtest #3. Do not build scenario breadth before the first complete slice passes comprehension testing.

**Implementation update (2026-10-07):** The planned People Before Sect implementation slices are now in place: relationship-first founding choices and Chapter 5 representation conflict, evidence-backed Chapter 6 recap, deterministic persisted cast variation, concise story/status presentation, early chronicle eligibility/provenance, and cross-surface relationship status. Focused unit, Playwright, typecheck, and isolated PostgreSQL replay checks pass; detailed evidence is tracked in [`people-before-sect-sprint-plan.md`](people-before-sect-sprint-plan.md). The next product gate is Playtest #3 with 8-12 participants across two persisted cast variants. Its facilitator guide and capture sheet are prepared in [`people-before-sect-playtest-protocol.md`](people-before-sect-playtest-protocol.md), but recruitment, sessions, and results are outstanding. Do not treat implementation or mocked route tests as player validation.

**Opening scenario update (2026-10-06):** The persisted founding event now stages a disagreement between the elder and disciple, identifies a watching disciple, states the participants' competing concerns, and offers three distinct social responses. The first-step server outcomes now reflect private solidarity, hearing the elder's concern, or inviting the disciple to answer. Response-specific backend unit tests, focused browser routes, and frontend typecheck pass. The PostgreSQL registration regression was updated but skipped because this environment has no integration database configured.

**Status UI update (2026-10-06):** Added a shared icon + label + tone `StoryStatus` component and used it for recorded relationship state on Today, People cards, and person dossiers. Relationship prose and event links remain available, while primary status is easier to scan and negative movement has a distinct warning tone. Typecheck and three focused Today/People/profile Playwright tests pass.

**Chapter 6 recap update (2026-10-06):** Completed founding now has a persistent dashboard recap of canonical response count, linked participants, earlier relationship transitions, and the last recorded question. The resolved opening-scene question is no longer shown as active future pressure. Chapter 6 now records distinct response-specific final consequences/questions. Six backend response cases, the Chapter 6 browser test, frontend typecheck, and diff check pass; PostgreSQL registration remains unverified here because its integration database is unavailable.

**Founding cast update (2026-10-06):** Registration now composes five unique named characters deterministically from the persisted sect UUID, curated names, role coverage, and authored personality/conflict profiles. The chosen generation version and seed are persisted in character traits; repeat provisioning preserves the existing cast. The lead disciple profile selects a matching opening conflict template. Unit coverage verifies same-seed stability, cross-seed name variation, uniqueness, required role/data fields, and idempotency. Sixteen scoped backend unit tests, typecheck, and focused Today/People/Chapter 6 browser tests pass. The PostgreSQL registration integration remains skipped because no integration DB is configured in this environment.

**Cast sampling update (2026-10-07):** Automated coverage now samples 256 sect seeds, checking per-cast name uniqueness, role/order and profile completeness, stable metadata, valid opening-scene interpolation, and variation across casts/scenarios. Seventeen affected backend unit tests pass. This establishes generator consistency only; comparative player attachment and replay preference remain unvalidated.

**Role provenance update (2026-10-07):** Today, People, and Sect now use persisted role metadata only; role-like personal names no longer imply elder/master status. Missing role metadata is presented neutrally as Cultivator. Focused name-collision/missing-role tests, Today/People routes, typecheck, and whitespace validation pass.

**Concise first-session update (2026-10-06):** Day 1 now keeps the scene, response-needed status, tension, unresolved question, and choice visible, while moving explanatory reactions and secondary event facts into a native disclosure. The key consequence and relationship status remain visible after submission. The 390px opening regression verifies the primary flow and disclosure behavior; related route tests and typecheck pass.

**Early chronicle update (2026-10-06):** The canonical Chapter 1 scene and first committed response can now meet the existing storyteller priority threshold through a bounded narrative-only bonus. A regression verifies both can qualify, routine training remains below threshold, and the pipeline makes one call for the day. This proves eligibility and call budgeting only; actual AI availability, latency, quality, fallbacks, and token cost still require a configured provider environment.

**Inline Chronicle update (2026-10-06):** When a persisted chronicle is available, the Day 1 Today scene offers it inline behind a collapsed disclosure; empty state stays free of decorative Chronicle prose. Deterministic situation/consequence remains primary and is not gated on generation. Populated and empty route regressions pass. The current Chronicle API does not expose generation mode, so the UI calls this a recorded account and does not claim it is necessarily AI-written.

**Chronicle provenance update (2026-10-06):** The Chronicle API now returns its stored `generation_mode` and `used_fallback`. Today distinguishes verified storyteller rendering from deterministic fallback and retains a neutral recorded-account label for old records without those fields. API serialization, both UI provenance cases, frontend typecheck, and scoped route tests pass.
**Decision**: pause feature expansion. Fix fresh-account correctness and canonical character trust before adding more simulation breadth. The local playthrough used a disposable PostgreSQL database and synthetic accounts; Azure staging was unavailable, so these findings are verified locally, not in production.

### P0: Make the fresh-player path work

1. **Completed: Notifications clean-schema query.** `src/wuxia/api/public.py` casts the persisted event type to text before comparing with the discovery value.
	- Verified: PostgreSQL integration covers fresh-account inbox and summary reads after a clean migration; unit route suite remains green.
2. **Completed: Arrival Letter gate.** Today and founding choices remain locked until server completion is known; successful completion unlocks the current session and re-login restores the persisted timestamp.
	- Verified: Arrival failure/retry, Today entry, and founding-consequence browser regressions pass.
3. **Completed: Annals missing-field and pending-state fix.** Missing consequence text cannot render as `undefined`; empty event history is distinguished from events waiting on chronicle prose.
	- Verified: factual Today/Chronicle empty-state browser test passes.

### P1: Restore narrative trust and causal readability

4. **Completed: Remove unsupported character biography inference.** `frontend/lib/agent-identity.ts` now returns only explicit persisted vignette fields and role labels; profile and Arrival surfaces show an honest no-history state when fields are absent.
	- Exit: test all five clean founding agents; every displayed biographical claim traces to a persisted authored field or canonical event/memory/goal; no name-only archetype inference remains.
5. **Completed: Relationship labels and reciprocity.** Copy separates bond-score movement from type transition, hides raw scores from primary narrative UI, and deduplicates reciprocal rows for one event/pair.
	- Exit: tests cover positive/negative score change with unchanged type, type transition, reciprocal records, and missing history; copy states the actual change.
6. **Completed: Single primary consequence.** Today leads with scene/tension and renders the committed consequence once in the outcome section.
	- Exit: one canonical event has one primary consequence statement; all secondary details reference the same event; first viewport shows scene, actor, choice/next action, and one CTA.

### P2: Improve the reading experience after truth is reliable

7. **Compress Today for mobile.** Reduce repeated sections and long vertical scroll; preserve the full story for readers who want it. Target a first-screen comprehension pass, not a fixed page-height quota.
8. **Fix light-theme header contrast.** Verify sect identity, navigation, and focus states against WCAG AA; distinguish this from the local Next.js dev indicator, which must be retested in a production build before filing as a product defect.
9. **Make People and Annals reward return visits.** Show current concern, latest canonical deed, relationship change, and unresolved hook; Annals should foreground turning points and people, not empty placeholders or raw rows.
> **Status (2026-10-04):** Items 7–9 implemented. Header background is now a themed `--header-bg` token (it was hardcoded near-black, causing dark-on-dark text in light theme); light-theme `--text-muted` (4.54:1), `--gold` (5.00:1), and `--jade` (5.08:1) were darkened to meet AA on the page background. Today hides the secondary mandate card and Living Continuity panel below the `sm` breakpoint so one choice leads on mobile. People cards surface each person&apos;s latest recorded bond change and unresolved event hook; Annals leads with the newest canonical turning point and links named participants to their dossiers. Empty Annals now explicitly says when no canonical turning points are recorded. Typecheck and all 64 Chromium tests pass, including focused People and Annals return-visit regressions.

### Delivery Sequence

| Window | Work | Required evidence |
|---|---|---|
| Completed 2026-10-03 | Fix Notifications type mismatch; fix Annals `undefined`/pending state; add clean-schema route regression. | PostgreSQL fresh-account inbox/summary test and factual empty-state browser regression pass. |
| Completed 2026-10-03 | Gate Today/founding action on server-confirmed Arrival Letter completion. | Today entry and Arrival failure/retry browser regressions pass; founding action test uses persisted-completion fixture. |
| Completed 2026-10-03 | Remove unsupported identity inference; correct relationship labels; deduplicate reciprocal rows and consequence copy. | Identity helper tests and founding consequence browser test pass; frontend typecheck passes. |
| Completed 2026-10-03 | Persist a deterministic founding scene during registration after flushing the seeded roster. | PostgreSQL regression verifies one canonical event, five participant links, server-authored response options, and future question; the opening scene requires no AI call. |
| Completed 2026-10-03 | Run full backend/frontend suites after the first remediation pass. | 333 backend unit tests and 64 Chromium E2E tests pass; frontend typecheck, clean PostgreSQL Notices/opening-scene regressions, forward-only check, and single-head check pass. |
| Next | Conduct 5-10 moderated mobile/desktop playtests against the persisted opening scene. | Clean account completes onboarding and follows scene→choice→consequence→hook; record recall, causality, and expectation results verbatim. |
| After comprehension pass | Restore staging API/worker, clear migration drift, run active cohort rehearsal. | Clean upgrade and `alembic check` green or explicitly approved; archived staging samples/report; no cohort expansion on local-only evidence. |

### Playtest Exit Metrics

- At least 80% can name the primary character after the opening session.
- At least 70% can explain what changed and which choice caused it.
- At least 70% can distinguish authored starting identity from later simulation-earned facts.
- At least 60% can state a specific unresolved future question.
- No fresh-player P0 route failure, misleading relationship label, or unsupported biography claim.

Do not add diplomacy breadth, PvP, more progression systems, or new AI-generated identity until these checks pass. Replay cleanup/metrics remain operational maintenance; they are not the next player-value milestone.

**Acceptance**: clean account can register, complete Arrival Letter, make a consequential choice, return without apparent rewind, read a valid People dossier and Annals state, and use Notices without server error. Every character claim has provenance, and the primary consequence is singular and causally legible.

### AI Cost Optimization Update

The chronicle pipeline's default `ai_llm_min_priority_score` is now 55 instead of 30. Routine training and low-priority days remain deterministic; high-priority events can still request one sect-day synthesis call. Pipeline tests assert zero calls below threshold and exactly one call for a high-value event. Expected call volume is lower, but actual spend savings remain unmeasured until token telemetry is enabled in a controlled environment. Registration's opening scene is deterministic and does not call AI. No AI-generated character biography was added; unsupported identity fallbacks were removed.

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
