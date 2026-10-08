# People Before Sect: Sprint and Next-Month Plan

**Planning window:** 2026-10-06 to 2026-11-06  
**Product evidence:** five new players tested the latest version and reported weak choice meaning, text-heavy screens, premature sect foundation selection at founding completion, insufficient character attachment, and a management-game feel after the tutorial.

## Implementation Status (2026-10-06)

**Week 1 identity/status slice: implemented.** Removed the client-only establish/decline hall picker from Sect Evolution and the duplicate Today sanctuary nudge. Sect Evolution now reports `No tradition has formed yet` without canonical discovery, or shows an evidence-backed pattern with a source-thread link when discovery exists. Today shows a compact pattern/not-yet-formed status and links to the history. Sect Evolution copy no longer promises a charter choice. Frontend typecheck and three focused Playwright regressions pass.

**Week 2 first interaction slice: implemented, with player validation outstanding.** The persisted opening scene now stages a disagreement between the founding elder and a disciple, includes a watching disciple, names both sides&apos; stated concerns, and leaves an unresolved question. Its three server-authored responses mean private solidarity, hearing the elder&apos;s concern, or inviting the disciple to answer publicly. The first action&apos;s deterministic event consequence reflects the selected response. The founding choice area uses person-first prompts (`Who will you stand with?`, `How will you respond?`, `Respond to [person]`). After commit, it matches `relationship_event_id` to persisted relationship history and displays named people, actual old/new relationship types, the canonical hook, and a source-thread link. If history is pending or fails, it does not invent a transition and offers an in-place retry. A shared `StoryStatus` chip presents relationship state on Today, People, and person dossiers. Six response-specific backend unit cases, frontend typecheck, and focused Today/People/profile/founding idempotency/recovery Playwright tests pass. The PostgreSQL registration regression was not included in the isolated run. The full sect-action idempotency PostgreSQL integration file passed all 4 tests against a fresh disposable compose database on 2026-10-07, including Chapter 5 consequence replay and single-write assertions. Still open: Playtest #3.

**Chapter 5 identity-picker removal: implemented.** Replaced the Sword/Scholar/Alchemy “founding pillar” choice and heritage-claiming consequences with a scene about who should represent the circle as it opens the gate. The three options now let the player hear the disciple privately, ask the elder's concern, or invite the disciple to answer the circle. The next-scene and action consequence remain event-backed; no sect specialization or tradition is selected. Backend response cases and the Chapter 5 route test verify all three social choices and absence of identity-picker copy.

**Chapter 5 replay regression: implemented and verified against PostgreSQL.** The same-key retry test submits the public-speaking response and verifies the exact social consequence is replayed, with one momentum spend, Chapter 5 action event, Chapter 6 scene, relationship event, and two reciprocal relationship-history rows. The complete sect-action idempotency PostgreSQL integration file passes all 4 tests against an isolated database.

**Chapter 6 recap slice: implemented.** After six committed founding actions, the main dashboard now shows a compact recap with recorded response count, linked founding participants, up to two canonical relationship transitions with event links, and the final recorded future hook. The resolved opening-scene question is no longer promoted as active future pressure. Final-step response variants now record distinct Chapter 6 consequences and forward-looking questions. Six action-service parameter cases and the Chapter 6 browser recap regression pass. The PostgreSQL opening-scene test remains skipped in this environment; Playtest #3 remains open.

**Founding cast composer slice: implemented.** New rosters are selected deterministically from curated names and authored master/elder/disciple profiles using the persisted sect UUID as the seed. Each character persists `cast_generation_version`, `cast_seed`, role/order, affinity where applicable, and authored desire/fear/habit/relationship stake. The three disciple profiles are sampled without replacement; the lead profile supplies its own opening conflict, tension, and question templates. Existing rosters remain unchanged on repeated provisioning. Unit coverage confirms same-seed stability, cross-seed name variation, five unique names, fixed role coverage, rich authored fields, and idempotent provisioning. Sixteen scoped backend unit tests, frontend typecheck, and Today/People/Chapter 6 browser tests pass. The clean-registration PostgreSQL integration test was skipped because the integration database is unavailable here.

**Cast composer validation slice: implemented.** A 256-seed sampling test now checks unique names per cast, stable role/order coverage, persisted generation metadata, required authored profile fields, three distinct disciple temperaments, valid conflict-template interpolation with generated names, and variation across sampled casts/scenes. The roster and action unit modules pass (17 tests). The PostgreSQL registration integration test remains skipped because this environment has no integration database; these automated variation checks are not a substitute for comparing casts with players.

**Concise story/status slice: implemented.** Day 1 now leads with an actionable status, the conflict scene, one visible tension statement, one unresolved question, and the response choices. Repeated “what changed/what happens next” cards and witness/actor/social context are behind the native `More from this account` disclosure. The consequence status remains visible after submission. The 390px route regression asserts the supporting reaction is hidden until expanded; locked desktop-only navigation is checked for visibility rather than DOM absence. Focused mobile Day 1, consequence, Chapter 6, and People routes plus typecheck pass.

**Role provenance slice: implemented.** Today, People, and Sect now derive master/elder labels and grouping only from persisted role metadata. Names containing words such as “Elder” or “Master” no longer determine office; absent metadata displays the neutral `Cultivator` label. Regressions cover a disciple named “Elder Mei” and a profile with no role metadata. Typecheck, focused identity tests, People/Today routes, and `git diff --check` pass.

**Cross-surface relationship status slice: implemented.** People cards and person dossiers now expose the same canonical relationship transition with both prior and current relationship types, the named counterpart, and a link to the relationship event's story thread. The parity route regression verifies the transition across People, Mei's dossier, and Story Thread. Player comprehension remains for Playtest #3.

**Early chronicle eligibility slice: implemented.** The canonical Chapter 1 founding scene and first committed response receive a deterministic +25 narrative-priority bonus, without changing event severity or gameplay. Both qualify at the existing score threshold; routine training remains below it. A call-count regression covers both founding facts plus routine training and verifies exactly one storyteller call for the sect-day. Immediate consequence remains available before AI generation, with deterministic fallback unchanged. Provider-backed latency, prose quality, fallback rate, and token spend remain to be measured in an enabled environment.

**Inline chronicle visibility slice: implemented.** When a persisted daily chronicle is available during the founding flow, Today now offers it in a collapsed `Read today's Chronicle` disclosure with a neutral `Recorded account` status. The immediate canonical scene, response, and consequence remain primary and do not wait on the chronicle. Empty chronicle state adds no decorative placeholder. Focused populated/empty route tests and frontend typecheck pass. The UI does not claim that every account is AI-generated because the API does not expose the generation mode; model visibility/quality telemetry remains unvalidated.

**Chronicle provenance slice: implemented.** The Chronicle read projection now includes optional persisted `generation_mode` and `used_fallback` fields. Today labels output `Storyteller-rendered` only for `generation_mode=llm` with `used_fallback=false`, `Deterministic account` for fallback output, and `Recorded account` when legacy records lack provenance. API serialization coverage and both frontend provenance route cases pass. This is presentation metadata only; no generation policy or gameplay authority changed.

## Sprint Goal

Prove that players care about a person before they care about the sect. The first session should let a player meet a specific person, understand a human conflict, make a response, see a canonical relationship consequence, and leave curious about what happens next.

### Interaction Time Budget

Every core interaction must work in under 60 seconds. The expected mobile behavior is “Let me check what happened to Mei,” not “Tonight I will spend two hours.” A returning player must be able to find one person-specific change, understand its status/source, and choose a follow-up within one minute. New players must reach the first understandable choice within one minute as well.

This is a time-to-value target, not a session-length limit. Dossiers, chronicles, and archives may support longer voluntary reading, but cannot be prerequisites for understanding the immediate change. Do not add timers, streaks, forced waits, or urgency mechanics to hit the target.

Success is player comprehension and attachment, not more systems or progression:

- Players remember a character and can name a distinguishing behavior or stake.
- Players explain what changed and how their choice contributed.
- Players can find the changed relationship again without rereading the whole event.
- Players can say what they expect to happen next.

## Product Decisions

1. Remove the binding sect-foundation, trait, philosophy, tradition, or alignment selection from the founding-chapter completion moment. Do not replace it with another identity picker.
2. Replace that choice with a short, factual founding recap: people involved, recorded relationship changes, repeated behavior if supported, and unresolved pressure. Label absent evidence as not yet formed.
3. Preserve deterministic sect-evolution scoring and canonical discovery provenance. Identity remains an interpretation of sustained history, not a chapter reward or player-selected class.
4. Treat mixed text and status as a primary UX requirement. Pair a concise human sentence with a compact, accessible status indicator that summarizes canonical state; never turn status into a new score or hidden mechanic.
5. Prioritize one complete relationship-first scenario and two persisted cast variants. The three-scenario catalog is a later expansion, conditional on the first scenario working in playtests.
6. AI may render committed events. It may not generate gameplay state, private motives, relationship changes, secrets, or rumors. A deterministic fallback must always provide the immediate result.

## Status-First Story UI

Use a repeatable card structure across Today, People, and the founding recap:

1. **Person:** name, portrait/initial, authored role when available.
2. **Status:** one or two compact labels such as `Tension unresolved`, `Bond changed`, or `Recorded`. Each label must map to a canonical event, relationship transition, or explicit missing-data state.
3. **Story:** one short sentence that explains what happened or why the status matters.
4. **Action:** one clear response or a link to the source person/thread.

Visual requirements:

- Use icon + label + color for status; color alone is never the signal.
- Show relationship transitions as named people connected by a simple before/after line, with a restrained motion/highlight on change. Respect reduced-motion settings.
- Keep numerical bond scores, affinity vectors, and progression bars out of the primary first-session path.
- Put longer prose behind an explicit “Read the account” or equivalent disclosure; do not remove useful context on mobile.
- Keep the primary screen order `Situation -> Choice -> Consequence`; status supports those beats rather than adding another dashboard row.
- Every consequence status must link to its source event and affected characters. If the backend has no player-to-character relationship, never present a relationship as `character -> You`.
- A returning player should reach a person-specific update and source in under 60 seconds from a usable screen; deeper reading remains optional.

## Founding Completion and Identity

At completion of founding chapter six:

- Remove the binding foundation/specialization choice from the completion path.
- Show an evidence recap with only supported facts: the people who shaped the founding record, relationship transitions, repeated behavior, and current unresolved question.
- If no tradition or identity has canonical provenance, show `No tradition has formed yet` rather than implying one.
- Offer continuation into the living sect, not a required confirmation or identity acceptance.

Later identity reveals remain owned by the existing evolution pipeline. Reveal an emerging pattern only when its configured thresholds, sustained history, and canonical milestone provenance are satisfied. The proposed 15–20 meaningful interactions is a playtest/design hypothesis, not a new hardcoded threshold. Any existing hall/sanctuary charter UI must be audited separately for persistence and actual gameplay effect; do not present local-only state as a consequential choice.

## Four-Week Implementation Sequence

### Week 1: Observe, specify, and remove premature identity selection

**Priority:** P0  
**Effort:** Small to medium  
**Work:**

- Walk a clean account through all six founding chapters and record the exact foundation selection players encounter.
- Remove that binding choice from the founding completion path; replace it with the evidence recap and clear continuation.
- Define status vocabulary and provenance rules for person state, relationship state, event state, and missing state.
- Sketch one mobile-first relationship scene in status + concise prose form and validate it with 2–3 quick comprehension sessions before implementation expands.

**Acceptance:** No foundation/trait picker appears before players have accumulated meaningful history; no identity claim is shown without source evidence; first viewport identifies the people, conflict, and next action.

### Week 2: Ship one relationship-first opening scenario

**Priority:** P0  
**Effort:** Medium  
**Work:**

- Implement one authored scenario with 2–3 involved characters, distinct wants, visible tension, 2–3 player responses, and one unresolved question.
- Reuse existing server-authoritative action, event, participant, relationship-change, and idempotency contracts where possible.
- Ensure the choice produces a real canonical consequence; do not promise a relationship transition when the selected response does not cause one.
- Immediately render `Because of your choice`, the affected people, the supported before/after status, who noticed when recorded, and the next unresolved pressure.

**Acceptance:** PostgreSQL/API tests prove the event, participants, relationship history, and consequence are persisted exactly once under retry; browser tests prove status, causal copy, and source links match those records.

### Week 3: Persist varied founding casts and reduce reading load

**Priority:** P0 cast / P1 presentation  
**Effort:** Medium  
**Work:**

- Add a deterministic cast composer for two to three persisted variants from curated name, desire, fear/pressure, habit, social need, contradiction, and role components.
- Derive a stable seed per new sect; persist selected cast and generation version. Retries and reloads never reroll. Keep roles and data structurally valid; do not infer role from names.
- Validate cast-level uniqueness, distinct visible behaviors, plausible relationship hooks, and compatibility. Require a coherent ensemble, not a fixed checklist of rivalry + secret + dependency in every cast.
- Replace long pre-choice exposition with one short situation, a compact character/status row, and optional supporting text. Keep event source and accessibility labels.

**Acceptance:** Two seed fixtures produce visibly different names, personalities, and opening tensions; each fixture replays identically; automated seed sampling detects no duplicate-in-cast names or missing required role/data fields.

### Week 4: Early chronicle rendering, integration, and Playtest #3

**Priority:** P1  
**Effort:** Medium  
**Work:**

- Make the first meaningful committed event eligible for the existing single chronicle call per sect-day when it meets the quality/cost policy. Do not block immediate consequence on the model.
- Keep deterministic fallback and record call count, latency, failure/fallback, and token usage where telemetry is enabled. Do not add per-character calls.
- Run a cross-surface consistency pass: Today, People, source thread, and Chronicle must describe the same event and relationship state.
- Run Playtest #3 with 8–12 players split across two cast/scenario variants; do not explain the intended answers before the session.

**Acceptance:** All AI prose is traceable to committed facts; exactly zero or one storyteller call occurs per sect-day according to existing policy; no duplicate or contradictory consequence appears across screens; results are recorded by variant.

## Playtest Measures and Decision Gate

Use the facilitator run sheet and per-participant capture form in [`people-before-sect-playtest-protocol.md`](people-before-sect-playtest-protocol.md). The protocol is prepared; participant recruitment, sessions, and results remain outstanding.

Ask after five minutes:

- Who do you remember, and what detail made them distinct?
- What conflict did you see, and what did each person want?
- What changed because of your choice?
- What do you think happens next?

Ask after thirty minutes:

- Who do you care about, distrust, or want to help?
- Which relationship changed, and where can you see the evidence?
- Did the game feel like relating to people or managing a sect? What caused that?
- Would you return to see a specific thing happen? What is it?

Observe rather than prompt: completion, time to first choice, voluntary person/thread opens, whether players revisit the consequence, and whether they can find the source event. Compare answers between variants.

Time target: at least 80% of first-time and returning participants reach a correct person-specific change plus its source or next action within 60 seconds, without moderator prompting. Start timing when the screen is usable; stop when the player can name what changed and identify where it came from. Record the slowest cases and where time was lost, not only the average.

Targets for this directional test, not forecasts:

- At least 80% name one person and a distinguishing detail.
- At least 70% describe the conflict in terms of people and wants.
- At least 70% accurately explain what changed and which choice preceded it.
- At least 60% state a specific next event or unresolved question.
- At least 60% say they would return for a named person or relationship, and give a concrete reason.
- No player mistakes a status projection for an authored or canonical fact when it is not one.

If comprehension misses, revise the failed scene/status/consequence slice before adding scenarios. Stated intent to return is not retention proof; measure actual cohort return separately.

## Out of Scope This Month

- New combat, diplomacy, territory, currency, progression, or social minigame systems.
- AI-generated thoughts, emotions, secrets, or unverified rumors.
- Three fully implemented scenarios before one scenario passes comprehension testing.
- A mandatory foundation, alignment, tradition, or sect-trait picker at founding completion.
- Numeric relationship meters as the primary consequence visualization.
- Expanding the cast beyond the founding ensemble before the current characters produce memorable arcs.

## Risks and Dependencies

- Confirm the exact foundation picker in a clean current build; historical/test data and product feedback may refer to different surfaces.
- Keep cast generation deterministic and persisted. A random seed without durable persistence will cause identity drift on retries.
- The existing frontend route tests often mock API responses; add focused database-backed coverage for event/relationship persistence rather than treating browser mocks as gameplay proof.
- AI output is not guaranteed for a low-priority event under the current priority threshold. The immediate interaction must remain satisfying with deterministic prose.
- Existing operations gates remain separate: Alembic drift and staging rehearsal are still required before broader cohort expansion.