# Living Chronicle: Next Evolution Sprint Plan

**Date:** 2026-11-04
**Status:** Proposed execution backlog. The clean-account local walkthrough is complete and the bounded courtyard-response UI is functional. Moderated player acceptance and staging remain outstanding. This document does not claim product acceptance or deployment authorization.
**Strategy:** [Living Chronicle Next Evolution Implementation Plan](living-chronicle-next-evolution-implementation-plan.md).
**Immediate commitment recommendation:** Sprint 0, then Sprints 1-3. Sprints 4-9 remain conditional backlog, not promised scope.
**Sprint 0 execution record:** [Readiness audit and exit decision](living-chronicle-sprint-0-readiness-record.md). Current technical recommendation is `READY WITH NAMED BLOCKERS`; moderated acceptance and staging remain gates. The original rework recommendation is retained as history.

## Working Agreement

- Use one sprint goal and one playable vertical slice at a time. Complete the owning source rule, persistence, authorized read, consequence, and focused verification before widening the feature family.
- Planning assumption: Sprint 0 is a short 3-5-working-day readiness timebox; delivery sprints are 1-2 weeks. These are planning envelopes, not estimates or deadlines. Re-estimate after Sprint 0 using actual team capacity; split a sprint rather than drop its correctness or research gate.
- Owners below are responsibilities, not assumed headcount: Product/Narrative approves meaning; Simulation owns deterministic outcomes; Backend owns transactions/read contracts; Frontend owns usable presentation; UX Research owns participant evidence; Operations owns environment proof. One person may hold several responsibilities.
- Each task ID is a backlog identifier suitable for an implementation request, issue, or review. Do not mark a task done from a proposal or a passing unrelated suite.
- Value classes follow the strategy: **A** immediate player-visible value; **B** necessary continuity/trust support; **C** architecture only; **D** no measurable present value. Fund A, bounded B required for A, defer C, reject D.
- Keep gameplay deterministic and server-authoritative. AI narrates committed facts only. Culture remains presentation-only. Every sprint records its separate Agent, Relationship, Memory, and Event impacts, including justified no-change cases.
- Preserve existing founding responses and recap. Do not use this roadmap to replace them, select identity, add a second economy, or redesign the whole app. Styling remains Figma's responsibility.
- Keep existing Story Issue deployment switches default off outside an approved validation deployment. No cloud provisioning, production rollout, or new paid infrastructure is implied by a task.
- The founding situation uses the same paired rollout: `STORY_ISSUES_ENABLED` gates server-side situation authoring and response writes; `NEXT_PUBLIC_STORY_ISSUES_ENABLED` gates the special Today options at frontend build time. Enable both together for validation; with the frontend flag off, Today uses stored legacy response options.

## Sprint Map

| Sprint | Phase | Goal | Class | Entry dependency | Release gate |
| --- | --- | --- | --- | --- | --- |
| 0 | Phase 1 readiness | Freeze one encounter and its baseline | A/B | Strategy review | Approved branch/closure table, research protocol, environment status |
| 1 | Phase 1 | Make two responses produce distinct immediate consequences | A/B | Sprint 0 semantic contract | Deterministic API-playable encounter and episode identity |
| 2 | Phase 1 | Let the next scene remember the choice | A | Sprint 1 | Same-session and daily continuation with sourced memory/relationship influence |
| 3 | Phase 1 | Make the loop usable and test attachment | A | Sprint 2 | Person/change/agency comprehension and next-day recall review |
| 4 | Phase 2 | Give a remembered record one historical site | A, conditional | Sprint 3 product gate passes | One qualified site with a known person and canonical past |
| 5 | Phase 2 | Make an expedition change a human situation | A, conditional | Sprint 4 | Roster -> outcome -> consequence -> supported continuation |
| 6 | Phase 3 | Let two people disagree about one record | A/B, conditional | Sprint 5 product gate passes | Two supported readings without a numeric truth winner |
| 7 | Phase 3 | Recover part of a history the player remembers | A/B, conditional | Sprint 6 | Qualified loss -> fragment -> independently verified rediscovery |
| 8 | Phase 4 | Recognize transmission and earned identity | B with visible payoff | Sprint 7 product gate and real lineage | Named contributors and source-cited legacy, no class picker |
| 9 | Phase 4 | Evaluate whether legendary recognition adds value | B, conditional | Sprint 8 and retained player interest | Offline evidence first; expose only after a separate product decision |

Engineering may prepare a later sprint's fixture or estimate, but must not build its subsystem before its entry gate. Operations can investigate staging in parallel with Sprints 0-2; unavailable staging blocks staging acceptance and rollout, not local deterministic tests.

## UI Delivery Model

- Build the functional screen against the approved canonical contract first: real people and source IDs, real choices, immediate consequences, pending/error/offline states, and no fabricated relationship or memory claims.
- After the interaction and state contract is stable (Sprint 1-2), ask Figma AI to refine the actual flow and provide visual assets/components. Figma owns visual decisions; this plan specifies behavior and state coverage only and does not prescribe palette, typography, or illustration style.
- Integrate the Figma work into existing routes/components before the Sprint 3 human validation round. Do not block deterministic backend work on visual exploration, and do not let visual changes alter actions, source facts, authorization, or lifecycle semantics.
- Later sprint UI tasks remain conditional with their owning phase. Reuse existing navigation and surfaces; do not create a page for every projection or expose private evidence offline.
- Every UI acceptance includes a mobile-first interaction pass, keyboard/semantic control support, 44px minimum touch targets, responsive desktop check, loading/empty/pending/error/offline states where applicable, and route/view-model/browser tests. Style selection remains with Figma AI.

## Sprint 0: One Encounter, One Measurable Goal

**Player promise:** We can name the person the player should remember and the change they should understand.
**Value / complexity:** A/B; small readiness scope. **Owners:** Product/Narrative and UX Research, with Backend/Operations support.
**State:** Initial evidence audit and clean-account local walkthrough are complete. The bounded scenario contract and functional UI are implemented; Product/Narrative review, moderated acceptance, and staging remain outstanding.

| Task | Deliverable | Acceptance |
| --- | --- | --- |
| `LC-S0-01` | Select one familiar pair, one concrete object of disagreement, and a minimal scenario fixture | Use persisted people/roles, not hardcoded names or invented prior history. Define two legitimate responses, immediate outcomes, next-scene branches, unresolved condition, and explicit closure predicate |
| `LC-S0-02` | Baseline walkthrough and source-gap inventory | Record current behavior through Today, person, source event, and Chronicle; separate implemented, internally callable, player-reachable, and player-validated capabilities |
| `LC-S0-03` | Predeclared moderation and next-day follow-up protocol | Define prompts, consent, denominators, thresholds, missing follow-up handling, equivalent baseline scenario, and raw observation capture before participants see the new flow |
| `LC-S0-04` | Environment and validation deployment checklist | Verify actual staging resource identifiers using read-only preflight; record missing resources as blockers. Confirm build/runtime switch settings, synthetic-account scope, telemetry privacy, and rollback procedure; provisioning needs separate approval |

**Agent / Relationship / Memory / Event:** Name each affected person and existing goal, each permitted relationship consequence, each justified recollection, and the canonical facts required for every branch. Explicitly identify what must remain unknown.

**Demo:** Walk one scenario twice on paper or with labeled fixtures and explain why the two outcomes differ without discussing hidden scores.

**Definition of done:** A reviewed branch/outcome table, source mapping, frozen research protocol, baseline walkthrough, and evidence inventory exist. Quantify a participant baseline only where comparable observations exist; mark it unavailable otherwise. Inventory contradictory ranking descriptions without changing policy; Sprint 3 owns policy reconciliation unless a specific conflict blocks Sprint 0 source review. No new gameplay or infrastructure is required to complete readiness.

**Not in scope:** More scenario families, new cast composer, new discovery types, new identity calculations, or a full project audit.

### Sprint 0 Execution Plan

**Timebox:** 3-5 working days. The sequence below is a dependency order, not a promise that every day is fully staffed. If the scenario/source contract needs more design time, stop and re-scope rather than start gameplay implementation with unresolved authority.

**Sprint 0 exit decision:** `READY FOR SPRINT 1`, `READY WITH NAMED BLOCKERS`, or `REWORK THE SCENARIO`. Sprint 0 does not authorize an enabled player rollout, Azure provisioning, or work on Sprints 2-9.

#### Roles And Decision Rights

| Responsibility | Sprint 0 accountability |
| --- | --- |
| Product/Narrative | Selects the human situation; approves what each response means, what is unresolved, and when it is actually closed |
| Simulation/Backend | Identifies the existing deterministic producer, canonical event, relationship/memory owners, validation boundary, and replay constraints; does not promise a producer that does not exist |
| UX Research | Owns neutral prompts, eligibility, consent, scoring, follow-up, and separation of qualitative usability from retention evidence |
| Frontend | Captures the current usable path, source/person navigation, and the minimum observable behavior needed for later participant testing; no visual redesign in this sprint |
| Operations | Performs read-only environment checks, documents switch/rollback values, and reports missing infrastructure; no provisioning |
| Product decision owner | Accepts or rejects the exit packet and names the exact Sprint 1 authorization |

Responsibilities may be combined on a small team, but research consent/data handling and deterministic outcome ownership cannot be silently assumed by another discipline.

#### Day 1: Establish The Actual Baseline

1. Read the strategy Phase 1 contract, this sprint plan, the existing [People Before Sect playtest protocol](people-before-sect-playtest-protocol.md), and its recorded implementation/playtest status. Treat prior implementation and study setup as reusable work; do not repeat already-completed founding cleanup.
2. Walk one clean, non-privileged account through the currently player-reachable path: first usable screen, response, immediate consequence, People/person view, Story Issue/source, and Chronicle when available. Record build/flag state, actor, time-to-choice, source links, failure/retry behavior, and places that require moderator or operator intervention.
3. Use existing test evidence and previous playtest notes as the baseline where they measure the same question. Mark incompatible measures as `not comparable`; do not manufacture a baseline percentage from missing or differently prompted observations.
4. Classify each relevant capability as `implemented and tested`, `implemented but internal-only`, `player-reachable but unvalidated`, `proposed`, or `blocked`. Record the owning service/test and one evidence reference for each classification.

**Day 1 output:** A one-page current-state map and a short list of verified gaps. The Story Issue projection/API/UI already exist in bounded form; Sprint 0 audits whether this encounter can use them, not whether to rebuild them.

#### Day 2: Freeze One Situation And Its Branch Contract

Product/Narrative fills and reviews one scenario card. Actor names must come from the selected persisted fixture. The card must not invent a shared past, private motive, or relationship state merely to make the prose stronger.

| Scenario field | Required decision |
| --- | --- |
| Situation key | Stable object/situation identifier that distinguishes this episode from other conflicts involving the same people |
| People and prior evidence | Existing person IDs/roles, what the player has already seen, and citations for any asserted bond, goal, memory, or history |
| Concrete disagreement | The observable object, promise, access, decision, or event at issue; what each person has actually stated or done |
| Player stakes | What each legitimate response changes immediately; what does not change; any existing cost or prerequisite, if one truly applies |
| Response A and B | Distinct, valid responses including a permissible refusal/continued disagreement where supported; neither is a disguised correct answer or reward-only copy variant |
| Canonical branch result | Exact event/source family, participant roles, deterministic state change, relationship effect or explicit no-change, and attributable memory effect or explicit no-memory |
| Later difference | One observable later action or situation that can differ because of the recorded response; identify the existing producer or mark it `Sprint 2 producer gap` |
| Still unresolved | A specific condition that remains open after each branch, or explicit `none`; no generic rhetorical question by itself |
| Closure predicate | Observable source-backed condition for each branch that resolves the episode; if no qualifying event occurs it remains open/dormant under existing rules |
| Unknown/not asserted | Hidden motive, witness knowledge, outcome, relationship meaning, and history the system must not claim without evidence |

Backend/Simulation then does a source-owner review of both branches. A branch is not approved merely because it can be represented as a `StoryIssueDeclaration`: the normal player action boundary, actor/owner checks, canonical source producer, and semantic closure predicate must exist or be explicitly assigned to Sprint 1. No branch may be made to resolve automatically from relationship-score movement.

**Day 2 output:** A versioned, reviewed branch/outcome table with source-family and situation-key decisions. No character names or arbitrary JSON payload become a new gameplay API in Sprint 0.

#### Day 3: Map Causality And Adapt The Research Protocol

Backend/Simulation creates a compact source map for the approved scenario. Follow one branch from the supported player command through its canonical event, participants, relationship and memory projections, issue lifecycle, authorized read, and user-visible consequence. Mark an owner and test for every edge. Separate transaction causality from the player's reading order.

| Map column | Record |
| --- | --- |
| Player-visible step | What the player sees or submits and where |
| Authority | Owning command/service and actor/sect authorization |
| Canonical fact | Event/source family, stable ID or key, participants/roles, and committed simulation-date association |
| Projections | Relationship/memory/issue changes, each as a separate fact or `none` |
| Authorized read | Route/read service and privacy boundary for the owner |
| Evidence | Existing focused test, missing test, or runtime path still to prove |
| State/gap | Implemented, internal-only, reachable-unvalidated, proposed, or blocked; smallest Sprint 1 task if a gap blocks the slice |

UX Research adapts the existing protocol rather than creating a parallel form. Before recruitment, freeze the scenario, prompts, denominators, exclusion rules, consent/data handling, and scoring. Use 5-10 moderated participants for usability discovery; do not count this as retention proof. Reconcile the older protocol's 8-12 sample guidance and different decision thresholds to the current strategic Phase 1 gate. The one agreed primary gate is:

| Measure | Sprint 3 decision threshold | Scoring rule |
| --- | --- | --- |
| Person and supported change | At least 80% name the affected person and supported change within 60 seconds, unprompted | Both person and change must be correct for that participant to count |
| Choice and consequence | At least 80% distinguish their committed response from the unchosen alternative and name the observed consequence | A matching canonical source may corroborate; generic improvement language does not count |
| Next-day recall | At least 70% recall one person plus a specific encounter at follow-up | Report eligible follow-ups and missing responses separately; this is not D1 retention uplift |

Run the same neutral tasks against the prior experience and the candidate flow when comparable. If one approved scenario cannot be compared fairly, say so and treat its results as directional only. Existing measures such as conflict comprehension, next-pressure comprehension, source navigation, return intent, status/fact confusion, and time to first choice remain secondary diagnostics; do not silently substitute them for the primary gates. Any observed invented motive, materially misleading canonical/status claim, or branch described as cosmetic requires qualitative review even if the percentages pass. Clicks and clarity self-reports do not count as comprehension.

**Day 3 output:** One source map plus a versioned protocol and capture sheet, with the three primary measures and all secondary diagnostics labeled. No participant should be recruited against a moving scenario or scoring rule.

#### Day 4: Verify Environment And Reversibility

Operations runs the existing read-only staging preflight:

```sh
AUTO_REGISTER_PROVIDERS=false bash scripts/check_staging_rehearsal_access.sh
```

Record the timestamp, command result, resource identifiers checked, and exact blocker. The last known result is that the expected `wuxia-api-staging` Container App is absent. Re-run the check rather than treating that historical result as current; do not register providers, provision Azure resources, deploy, or modify secrets in Sprint 0.

Complete a validation-environment checklist from configuration and current runbooks:

- Confirm API and frontend Story Issue switches are default-off for ordinary use; document the explicit validation-build enablement and the fact that frontend flag changes require a rebuild.
- Identify a disposable local/test account and database process. Never seed the rich returning account as a clean first-session participant; follow the existing playtest protocol's isolated local database/bootstrapper safeguards.
- Confirm server telemetry is opt-in/configured as expected. Capture only allowlisted event names/IDs; do not collect Chronicle prose, credentials, names, or free-text participant responses in telemetry.
- Confirm private evidence remains owner-scoped and is not placed in service-worker/offline caches. Offline mutations remain disabled, not queued.
- Document rollback: disable the API flag, rebuild with the frontend flag off, verify prior Today behavior and no issue query, retain canonical history, and do not downgrade migrations or erase persistent data.
- Record unavailable staging/load/concurrency evidence as blocked. Local checks may support Sprint 1 engineering but cannot be reported as staging or rollout acceptance.

**Day 4 output:** A dated environment/rollback record with a clear `available`, `not run`, or `blocked` status for each check.

#### Day 5: Review And Authorize The Next Slice

Hold a short review with Product/Narrative, Simulation/Backend, UX Research, Frontend, and Operations responsibilities. Walk response A and B from the scenario card; each reviewer should be able to identify the person, the immediate canonical change, what remains unresolved, and the source that closes it. Resolve disagreements in the artifacts rather than choosing a favored interpretation in prose.

The review records exactly one outcome:

- **READY FOR SPRINT 1:** Scenario semantics and source owners are approved; the concrete player action, situation key, actor/owner validation, canonical outcomes, replay key, and missing tests are identified. The research protocol and baseline method are frozen.
- **READY WITH NAMED BLOCKERS:** Local deterministic work has a complete authority contract, but one external item such as staging access is unavailable. Name the owner, impact, and condition; authorize only unblocked Sprint 1 tasks. Staging acceptance and rollout remain blocked.
- **REWORK THE SCENARIO:** A branch has no legitimate canonical producer, the two outcomes differ only in prose/reward, the open condition is generic, the closure predicate is score-only/absent, the situation key cannot distinguish episodes, or essential facts require invented memory/motive. Do not start Sprint 1 implementation until corrected.

The exit packet consists of: current-state baseline; approved scenario/branch table; source-owner map; frozen research protocol; dated environment/rollback record; decision, blockers, owners, and explicit Sprint 1 task authorization. Store study observations only in the approved restricted location, separate from this source-controlled plan.

#### Sprint 0 Failure And Stop Rules

- If no persisted pair has a supported concrete disagreement, choose a scenario whose facts can be established by the existing authorized workflow; do not write a false shared history to meet the sprint date.
- If one response has no distinct deterministic consequence, revise the scenario or mark the missing producer as a blocking Sprint 1 dependency; do not call presentation-only variation meaningful agency.
- If the later continuation has no existing owning producer, record it for Sprint 2 and authorize only the immediate supported choice slice. Do not claim Sprint 1 delivers the whole causal loop.
- If research consent, participant privacy, comparable baseline, or next-day follow-up cannot be delivered, record it as unrun/blocked. Engineering may proceed only after the product decision owner explicitly accepts the narrower scope; no attachment or retention acceptance is implied.
- If staging is unavailable, do not broaden scope to infrastructure provisioning. Keep local verification separate and preserve the staging blocker for the release gate.
- Do not resolve Story Issue ranking-policy conflicts as part of Sprint 0 unless they block scenario/source review. Record the competing rules; `LC-S3-02` owns the explicit policy reconciliation and coverage/truncation proof.

### Implementation Follow-Through

The authorized local slice implements the simulation-owned `overlooked_detail` opening in default V2 casts when the server rollout flag is enabled, two immediate record dispositions, a deferred review that closes only by preserving the dispute, and a distinct zero-Momentum owner-checked API command. The source-specific Story Issue projection is keyed by sect, exact root event, and situation key. Other V2 opening kernels and legacy V1 scenes retain their existing behavior; the API and frontend special response are default-off and must be enabled together for validation.

The event records the selected people and response. This slice intentionally makes no relationship-score change and creates no friendship/training memory; no existing interaction or memory category truthfully represents review of a disputed account. AI and prose do not select facts or closure.

**Verification:** 69 focused backend unit/API tests passed; frontend typecheck passed; enabled/disabled Today view-model tests and courtyard transition/legacy browser tests passed. The expanded founding lifecycle/negative-path PostgreSQL test and bounded Story Issue query integration pass together (3 tests total) on a disposable database.

**Still outstanding:** Rerun the clean-account live walkthrough with `STORY_ISSUES_ENABLED=true` and `NEXT_PUBLIC_STORY_ISSUES_ENABLED=true` against disposable Postgres; Product/Narrative acceptance; moderated comprehension and next-day recall; staging deployment/performance (`wuxia-api-staging` was absent at the read-only preflight). The earlier live walkthrough passed both branches before the paired gates were added and is historical baseline only. Automated tests and that walkthrough are not product acceptance. Do not recruit or stage-rollout until the remaining gates pass.

## Sprint 1: A Choice Leaves A Canonical Mark

**Player promise:** Choosing how to respond changes a person's situation rather than only the wording of a reward.
**Value / complexity:** A with bounded B; medium. **Owners:** Simulation/Backend; Product/Narrative signs branch semantics.
**Depends on:** Sprint 0 source contract and Product/Narrative approval of branch meaning. The bounded local implementation exists; this plan closes its remaining review, hardening, and acceptance work. Staging absence does not block deterministic local work.

| Task | Deliverable | Acceptance |
| --- | --- | --- |
| `LC-S1-01` | Situation-specific episode identity and source declarations | Different disagreements involving the same pair remain distinct. Only exact situation/root links continue an episode; same participants or similar prose alone do not merge issues |
| `LC-S1-02` | Two owner-validated response branches through a normal supported action boundary | Validate scene, actor, ownership, current availability, response kind, and idempotency. Selection is local until server success; do not expose an arbitrary low-level resolve/supersede API |
| `LC-S1-03` | Atomic choice/consequence bundle | Canonical response, participant roles, issue advance/closure, and next scene commit together or roll back together. Relationship and memory effects are explicit no-ops unless a truthful domain operation is separately approved |
| `LC-S1-04` | Focused domain/API/PostgreSQL evidence | Same inputs reproduce facts; distinct branches produce distinct supported outcomes. Test foreign actors, stale scene, duplicate submit, conflicting payload, partial rollback, and unavailable provenance |

**Owning surfaces:** Existing action service/route, relationship service, memory hooks, Story Issue declaration/projection/outcome service, and selector. Add only the fields needed for the explicit situation contract; use a forward-only migration only if required. Do not create a new scenario/workflow engine.

**Agent / Relationship / Memory / Event:** Preserve the claimant's recorded account and elder's stated review position; this slice does not assert an agent-goal transition. No relationship-score or memory mutation is emitted because current domain kinds would misrepresent a record decision. Stable event IDs and participant roles carry the choice and its consequence. Do not resolve factual disagreement from a bond delta.

**Demo:** Send each response from otherwise identical fixtures, inspect the committed canonical change, and retry one request to show no extra effect.

**Definition of done:** The encounter is API-playable through a legitimate supported response command. Both branches and their closure/continuation predicates are source-backed and tested. Existing six-chapter founding and outcome replay regressions remain green.

**Not in scope:** Sites, legendary concepts, automatic reconciliation from scores, generic player-authored evidence, or changing the founding response vocabulary.

### Sprint 1 Execution Plan

**Goal:** A player can make one legitimate, zero-cost decision about how a disputed account is handled; the server records the exact choice once, preserves uncertainty, and shows the matching next scene. Sprint 1 owns the immediate record-handling loop. Branch-conditioned daily agent behavior remains Sprint 2.

**Scope boundary:** One eligible V2 `overlooked_detail` opening, its fixed claimant/elder, two initial dispositions, and the explicit `dispute_preserved` review closure. No new scenario families, relationship-score effects, memory categories, truth selection, generation-specific UI, migration, or story orchestrator.

**Current state:** The local functional slice is implemented. The 69-test focused unit/API set, 3 PostgreSQL integration tests, frontend typecheck, enabled/disabled view-model cases, and mocked browser transitions pass. The earlier real clean-account paths predate the paired rollout gates and must be repeated with both flags enabled. Sprint 1 is not yet Product-accepted.

| Task | Current status | Remaining closeout |
| --- | --- | --- |
| `LC-S1-01` | Situation key, exact root association, and V2 kernel eligibility are implemented; unit coverage passes | Same-pair/different-root, unsupported-root, and malformed-situation PostgreSQL assertions pass |
| `LC-S1-02` | Owner-checked zero-cost route, default-off route test, and enabled/disabled view-model plus mocked browser paths pass | Foreign actor/sect root, missing-root-participant, repeated-initial-choice, and terminal-new-key PostgreSQL assertions pass; paired-flag live walkthrough rerun is pending |
| `LC-S1-03` | Response event, participants, issue projection, and source-linked next scene share the request transaction | Injected failure/rollback/retry PostgreSQL assertions pass; response and next-scene source lineage is verified |
| `LC-S1-04` | 69 focused unit/API tests, 3 PostgreSQL integrations, frontend typecheck, and browser baselines pass | Repeat the real clean-account walkthrough with both rollout flags enabled; rerun affected checks after any Figma integration |

#### Gate 0: Product/Narrative Meaning

**Owner:** Product/Narrative, with Simulation/Backend source-owner review.

- Confirm the V2 `overlooked_detail` kernel is the intended eligible opening and that the V1/other V2 scenes remain outside this episode contract.
- Approve `record_both_accounts` as closing the record-handling question while leaving the underlying historical claim unverified.
- Approve `defer_for_review` as preserving an open issue and `complete_review / dispute_preserved` as closing only the review process, not choosing which account is true.
- Confirm the no-Momentum response, no relationship-score transition, and no new memory are intentional. Do not add a generic relationship/memory effect to fill the four-part checklist.
- Record the approver, contract version, and any copy/meaning changes before participant recruitment. If semantics change, update the strict contract and its evidence tests first.

**Exit:** A signed branch table with immediate effects, open/closed meaning, and known unknowns. No open interpretation should be decided by the UI or AI prose.

**Pass output:** A recorded approval of the two branches, their unresolved fact, the review-only closure meaning, zero Momentum cost, and explicit no-change decisions for relationships and memories. **Fail action:** edit the contract/copy and repeat this gate before hardening or recruitment.

#### Gate 1: Source Identity And Authority

**Owners:** Backend and Simulation.

- Verify opening root type, sect ownership, situation key, claimant/elder ownership, and participant membership at the existing route/service boundary.
- Preserve stable idempotency: identical request returns the committed result; a reused key with a different payload is rejected. Verify retries do not duplicate the canonical response, issue event, participants, or follow-up scene.
- Verify `record_both_accounts` opens and resolves one thread; `defer_for_review` leaves it active; only a deferred unresolved thread accepts review completion; terminal threads reject a new response key.
- Exercise malformed schema, another sect's root, an ineligible root/kernel, stale or already-terminal episode, transaction failure between event and projection, and a fresh read of active versus resolved issue state.
- Keep all writes in the existing request transaction/savepoint. No new migration is needed for the current JSON declaration/projection model; reassess only if the approved contract requires persisted fields not already present.

**Pass output:** Focused service/API/PostgreSQL evidence covers authorization, exact-root association, replay/conflict, rollback, and issue visibility. **Fail action:** stop at the failing boundary; do not paper over it in the client or loosen the generic Story Issue source contract. Any missing case becomes a named test task, not a claim based solely on code inspection.

#### Gate 2: Functional UI And Figma Refinement

**Owners:** Frontend, with Backend support for contract mismatches.

- Keep the working Today flow bound to the returned claimant/root; do not infer identity from names, roster order, prose, or stale client state.
- Preserve selection -> submission -> committed consequence states, including retry/error and online-only behavior. Do not show a relationship card, memory assertion, or success before the API response.
- Keep the deferred-review scene reachable only from its canonical pending state. After completion, show that the review closed and both accounts remain disputed.
- Maintain existing Today/People/source navigation and test the 390x844 and desktop layouts, keyboard operation, touch targets, and server response update.

**Figma handoff:** After Gate 0 approves branch meanings, ask Figma AI to refine the actual opening, choice, consequence, and review states; it owns visual choices and assets. This can proceed in parallel with Gate 1 and must integrate without changing source IDs, action semantics, copy truth, or canonical state. Visual refinement is not a prerequisite for backend hardening.

**Pass output:** Browser tests cover both initial branches, pending review, closure, error/retry, and the unchanged legacy founding path. Figma-integrated presentation is ready before the Sprint 3 moderated study; visual approval alone is not Product acceptance. **Fail action:** retain the functional UI, fix behavior/state mismatch, and defer visual polish rather than changing canonical copy to fit an asset.

#### Gate 3: Engineering Exit

**Owners:** Backend, Frontend, Simulation.

Passing baseline: 69 backend unit/API tests; 3 PostgreSQL integrations including negative authorization/root checks and injected rollback/retry; frontend typecheck; enabled/disabled view-model tests; courtyard and unchanged founding browser regressions. The prior real clean-account V2 walkthrough predates rollout gating. Repeat it with both flags enabled against disposable Postgres before Gate 3. Re-run viewport/browser checks after Figma integration. Do not run the generic Postgres gate against a shared volume.

**Sprint 1 engineering complete when:** Gate 0 is recorded, Gates 1-3 pass, the task status table has no unowned closeout item, and the implementation/readiness docs agree. Staging remains a separately named blocker, not a reason to provision resources inside this sprint.

**Sprint 1 accepted when:** Product/Narrative signs the branch meanings and Sprint 3's human study passes its predeclared comprehension/recall gates. Keep `engineering complete` separate from `awaiting player validation` and `accepted`. Staging deployment/performance remains a separate operational blocker; it does not convert local engineering proof into release acceptance.

**Stop rule:** If Product/Narrative rejects either disposition or testers interpret closure as a truth finding, revise the contract and UI before Sprint 2. Do not add more people, scenarios, or historical features to compensate.

## Sprint 2: The Next Scene Remembers

**Player promise:** An earlier choice changes what a familiar person does or what happens between them later.
**Value / complexity:** A; medium. **Owners:** Simulation/Backend with Narrative grounding review.
**Depends on:** Sprint 1 canonical response contract.

| Task | Deliverable | Acceptance |
| --- | --- | --- |
| `LC-S2-01` | One immediate continuation predicate | The recorded response and explicit situation state, not generated prose, determine the next supported scene. Multiple supported choices/consequences can advance in one session without a new simulation date |
| `LC-S2-02` | First-class `ActionType.REQUEST_RECORD_REVIEW` selected by `decide()` and materialized as `RECORD_REVIEW_REQUESTED` | The normal daily slot for the claimant emits one source-linked request on a later committed simulation date only while the exact issue remains unresolved. It creates factual procedural memories only for role-proven participants, with zero emotional weight; it does not change relationships or infer hidden motive |
| `LC-S2-03` | Four canonical event types: `RECORD_REVIEW_REQUESTED`, `RECORD_REVIEW_COMPLETED`, `RECORD_REVIEW_BLOCKED`, and `RECORD_REVIEW_ABANDONED` | Each has one owning operation, deterministic eligibility, typed payload, and root/defer lineage; terminal events cite a request ID when one exists. Same-session completion/abandonment may cite the defer response directly. `dispute_preserved` neither implies nor is implied by `RECORD_REVIEW_COMPLETED` |
| `LC-S2-04` | Forward-only event migration, reader support, and transition replay tests | All four types round-trip through persistence, API/schema, event-store replay, chronology, and projections exactly once. Each downstream consumer has an allow/deny regression proving a request alone is never evidence |

**Owning surfaces:** Current daily producer, pure agent decision/goal rules, worker transaction boundary, relationship/memory projections, and existing Chronicle grounding. Extend one causal path; no orchestrator rewrite or new scheduler.

**Agent / Relationship / Memory / Event:** The claimant acts only under the explicit follow-up policy approved for the deferred branch; this does not assert a new goal. Relationship impact is none. The request creates only factual procedural memories for participants whose awareness is established by canonical roles, with zero emotional weight; no emotional/bond memory or relationship score/type update is allowed. The follow-up event cites the opening root and defer-response source; the factual disagreement remains unresolved.

**Demo:** Replay the same starting state and seed with response A versus B. Show the difference in the next committed scene and the source explaining it. Demonstrate both same-session continuation and an independent daily-worker continuation.

**Definition of done:** Automated tests prove a causal difference in later canonical facts, not just different prose. All lifecycle states have an explicit owner/predicate; no real-world day wait is introduced. If the branch cannot change later facts, Sprint 2 is not complete.

**Not in scope:** Broad autonomous behavior catalog, extra world events, routine-event filler, relationship scoring, a broad memory taxonomy, a new scheduler, mandatory real-world waiting, or changes to unrelated combat/economy rules. Add only the single `PROCEDURAL` memory type/category needed for this action.

### Sprint 2 Implementation Plan

**Goal:** Prove that a deferred player choice can cause one later, canonical action by a named person, while a closed record produces no such action. The existing same-session `complete_review` option remains available; the daily continuation is a separate fallback when the player leaves the review open.

**Scope boundary:** One V2 `overlooked_detail` episode, one deferred response, one claimant, one follow-up request, one open-thread advance, and the existing explicit `dispute_preserved` closure. `record_both_accounts` resolves immediately and is ineligible for daily follow-up. `dispute_preserved` is a Story Issue disposition only: it does not emit or imply `RECORD_REVIEW_COMPLETED`; conversely, `RECORD_REVIEW_COMPLETED` closes only the review operation and does not emit or imply `dispute_preserved`. This is not a general autonomous-story framework or a new content catalog.

**Precondition:** Sprint 1 Gate 0 must approve the meaning that the claimant may request review once when the player leaves the correction pending. The current immediate scene may assert that the claimant wants the correction included, but the daily rule must depend on structured canonical state, never infer desire from prose. If Product/Narrative does not approve that action, stop and revise the scenario before code.

**Daily-slot rule:** If the deferred review is eligible when the claimant's daily action slot is evaluated, the review request deterministically takes that one slot ahead of ordinary meditate/alliance/rest choices. It does not create a second action or wait for a random score win. If the player closes the review before the daily run acquires the sect lock, the thread is terminal and the claimant takes the ordinary decision path. The sect lock serializes the competing player/worker transitions; whichever transaction commits first defines the canonical order.

#### Gate 0: Branch And Eligibility Contract

**Owners:** Product/Narrative and Simulation.

- Add a versioned, structured follow-up policy to newly authored eligible roots, for example `claimant_requests_review_once`. Keep the existing root schema readable; legacy roots without the explicit policy remain valid for immediate Sprint 1 handling but are not eligible for autonomous follow-up.
- Eligible only when all are true: rollout flag enabled; exact V2 situation key/root valid; a committed `defer_for_review` response exists; its Story Issue thread is open/active/dormant and rooted at that same event; no follow-up event already exists; current committed `simulation_date` is later than the last response advancement date.
- Ineligible after `record_both_accounts`, `complete_review`, supersession, malformed/missing provenance, unsupported cast kernel, feature disablement, or a duplicate/replayed run.
- Define the event meaning narrowly: “the claimant asks the elder to review the recorded correction.” It does not mean new evidence was found, the claimant is correct, the elder agreed, or either person changed their bond.
- Define the lifecycle outcome meanings: `RECORD_REVIEW_COMPLETED` means the authorized review operation completed, not automatically that the correction is true; `RECORD_REVIEW_BLOCKED` requires a structured blocker from its owning operation; `RECORD_REVIEW_ABANDONED` requires an explicit canonical abandonment operation and is never inferred from elapsed time, dormancy, or player absence.
- Lifecycle ownership and predicates:
	- `RECORD_REVIEW_REQUESTED`: `DailySimulationProducer` materializes the typed `REQUEST_RECORD_REVIEW` decision. Require the exact supported root and policy, committed `defer_for_review`, matching open Story Issue thread, claimant/elder roles, later simulation date, enabled flag, and no prior request for that root. One request maximum per root.
	- `RECORD_REVIEW_COMPLETED`: the authorized founding `complete_review` operation emits this after its review steps finish, either same-session from the committed defer response or later from the matching outstanding request/root. Direct completion cites the defer response and has no `request_event_id`; a later completion cites both. A completion may have no evidence; it then records process completion only. `dispute_preserved` is not this operation.
	- `RECORD_REVIEW_BLOCKED`: the same review operation emits this only when it reaches a registered, structured blocker code for the matching outstanding request. Exceptions, retries, elapsed time, dormancy, or missing data do not themselves create a blocked event.
	- `RECORD_REVIEW_ABANDONED`: the explicit authorized `abandon_review` response handled by the founding response operation emits this for the deferred root, before or after a daily request, and only after actor/sect authorization checks pass. Cite `request_event_id` when a request exists; otherwise cite the defer response. Never infer abandonment from `dispute_preserved`, closure, absence, or time.
	- A request can have at most one terminal outcome among completed, blocked, and abandoned. Terminal outcomes cite the request and root; duplicate or competing terminal transitions fail idempotently under the sect lock.
- Concrete `ValidatedEvidenceV1` payload, permitted only on `RECORD_REVIEW_COMPLETED`:
	- `schema_version`: literal `1`.
	- `evidence_id`: UUID, unique within the completed event.
	- `source_event_ids`: non-empty, unique UUID list of committed canonical source events; every source must belong to the same sect and trace to the reviewed root/request.
	- `source_family`: identifier from the existing deterministic source-family registry, never a free-form label.
	- `predicate_id` and positive `predicate_version`: registered existing consumer predicate that was evaluated successfully against those source events.
	- `validated_by`: registered deterministic application operation; AI, generated prose, user assertion, memory, or the review lifecycle event itself cannot validate evidence.
	- Evidence is a certificate of source/predicate validation, not a new source family. Each consumer must dereference the cited source events and independently run its own existing predicate. The `RECORD_REVIEW_REQUESTED` event ID alone can never satisfy any evidence predicate. `REQUESTED`, `BLOCKED`, and `ABANDONED` payloads must not carry `ValidatedEvidenceV1`.
- The four review event types are chronology/provenance by themselves. A completed event may carry the evidence certificate above, but no consumer may treat its lifecycle type or its text as evidence.

**Pass output:** Approved eligibility table and a versioned example root/response/follow-up chain. **Fail action:** no producer work until actor, rule, and “one time only” semantics are approved.

#### Gate 0A: Canonical Event And Reader Contract

**Owners:** Backend, Event Store, API, Narrative, and database.

- Add `RECORD_REVIEW_REQUESTED`, `RECORD_REVIEW_COMPLETED`, `RECORD_REVIEW_BLOCKED`, and `RECORD_REVIEW_ABANDONED` as distinct `EventType` domain values and PostgreSQL `event_type` enum values. Keep the event-store `kind`/outbox mapping explicit and one-to-one; do not encode these as generic `RITUAL` events or free-form context labels.
- Add a forward-only Alembic migration appending all four values to the PostgreSQL `event_type` enum. Do not remove/reorder deployed enum values; downgrade remains unsupported.
- Add typed, versioned payload schemas. Every event carries `root_event_id`, the source defer response ID, situation/policy version, simulation date, and validated participant roles. Terminal events carry `request_event_id` when they follow a canonical request; same-session completion/abandonment may cite the defer response directly, while blocked always requires a request ID. Only completion may include optional `ValidatedEvidenceV1`; blocked carries a registered `blocker_code`; abandoned carries explicit operation/actor provenance.
- Update and test all readers/serializers that consume canonical event types: ORM/domain conversion, event-store replay, outbox dispatch, API response schemas, Chronicle chronology/rendering, Story Issue projection, relationship and memory hooks, discovery/site/tradition/evolution/legendary/world-history classifiers. Unrecognized or older payload versions fail closed for evidence use but remain safely readable as provenance when their event type is known.

**Pass output:** Migration upgrade on supported PostgreSQL, exact type/payload round trips through every listed reader, and an API compatibility test for old events. **Fail action:** no producer rollout until the persisted discriminator and readers agree on the four types and payload versions.

#### Gate 1: Deterministic Agent Decision

**Owners:** Simulation and Domain.

- Extend the shared action abstraction with `ActionType.REQUEST_RECORD_REVIEW`, its typed action factory, and `_build_action` handling; do not make a producer-local event-only branch.
- Supply the stimulus only to the claimant ID in the eligible root. The elder and witness do not receive the claimant's intention as their own; other agents cannot act on this thread.
- Add one typed `FOUNDING_RECORD_REVIEW_PENDING` stimulus to the claimant's `Perception` and make the typed action available only while the exact root, versioned policy, deferred response, and unresolved thread are eligible under the sect lock.
- Make `decide()` give that explicit obligation deterministic priority over ordinary eligible actions for the claimant's existing daily slot. It must still return a normal `Decision` containing a typed `Action`; no score race may silently discard the pending review.
- Reuse the producer's existing stable `action_id` and `event_id` for that claimant/simulation-date slot. A previous committed slot event suppresses reevaluation on replay. Never append a second follow-up event or preempt another agent's action.
- Map the typed action to a `DailyAgentActionEvent` plus a structured canonical `RECORD_REVIEW_REQUESTED` outcome. The action type remains visible in replay and provenance; do not encode it as generic REST/RITUAL or only as a free-form context string.
- Keep the action deterministic at zero noise and independent of AI, generated text, relationship score, reading/click telemetry, login count, and Momentum.
- Do not create a new GoalType or mutate an existing goal unless Product approves a real goal transition with a defined predicate. The follow-up action itself is the minimal new canonical fact.

**Pass output:** Unit cases prove `decide()` returns `REQUEST_RECORD_REVIEW` for the eligible claimant even when an ordinary candidate would otherwise win; non-claimants, closed/missing/unsupported episodes, or absent policy do not get the action. Identical inputs/seed produce the same typed action. **Fail action:** if this needs generic goal inference or broad rule changes, reduce scope or stop.

#### Gate 2: Worker Materialization And Issue Advance

**Owners:** Backend/Simulation.

- Materialize the typed action through the existing `DailySimulationProducer` inside `DailySimulationWorker.commit_and_finalize`'s current savepoint/commit path; do not add a worker, scheduler, producer-local substitute action, or out-of-transaction callback. The player write path and daily worker both acquire the sect row lock, so eligibility and player closure are serialized.
- Persist one canonical action event through the normal daily action/event-store/outbox path, with claimant as `INITIATOR`, elder as `TARGET`, and structured citations for the opening root, deferred response event, situation key/policy version, and committed simulation date. Materialize `RECORD_REVIEW_REQUESTED`; do not reuse the generic meditation/rest ritual outcome.
- Retain the producer's stable per-agent/per-simulation-date action and event identity for the occupied daily slot. Separately guard one follow-up per exact root across later dates by checking canonical source-linked follow-up events under the sect lock; replay returns the prior result, and later runs emit nothing once the root has a follow-up.
- After the canonical action event, participants, and outbox/event-store rows are flushed, call a founding-specific Story Issue projection in the same savepoint. Validate the original root, deferred response event, situation key, still-unresolved thread, claimant/elder roles, and simulation date, then append exactly one `ADVANCE` transition. Do not route the founding root through the generic relationship-resolution source family.
- Add one `MemoryType.PROCEDURAL` and `MemoryCategory.PROCEDURAL` mapping for this factual action. Add a forward-only, idempotent Alembic migration that appends `procedural` to the PostgreSQL `memory_type` enum. Route hook creation through `MemoryMaterializationService` in the same transaction and set the category's emotional weight to exactly zero.
- Materialize a procedural memory for the claimant and addressed elder only when their action-event roles prove awareness; use factual summaries such as “requested a review of the courtyard record” and “received a request to review the courtyard record,” with emotional weight exactly zero. Do not call `RelationshipService.apply_interaction`; relationship scores/types remain unchanged.
- Advance only the matching unresolved issue. Preserve its unresolved question and privacy. Do not resolve it, spend Momentum, or change resources.
- Emit terminal events only through the owners and predicates in Gate 0. Terminal events close the review process only; they do not resolve or disposition the Story Issue. Only the separate `dispute_preserved` response changes that issue disposition, and it does not mark the review completed.
- Use a stable transition `event_id` and outbox idempotency key for each request/outcome. Enforce at most one terminal transition per request under the sect lock; replay of the same transition is a no-op, and a distinct competing terminal transition is rejected without partial writes.
- Respect rollback: if event, participant, outbox, projection, or issue advance fails, the whole daily action rolls back. Retry on the next worker attempt produces exactly one canonical bundle.
- If a later run finds the thread closed or the feature disabled, emit nothing. Do not turn skipped days into a backlog, burst of recollections, or real-time waiting requirement.

**Pass output:** PostgreSQL proves deferred -> `decide()` returns one typed claimant action -> `RECORD_REVIEW_REQUESTED` event/outbox/procedural-memory bundle -> one source-linked thread advance -> still open, while record-both/closed/missing-policy cases produce none. Relationship rows/scores remain unchanged. For each of the four event types, replay the identical event/outbox bundle and prove no duplicate rows, projections, memories, or chronology; inject failure at persistence/projection boundaries and prove rollback/retry yields one bundle. Prove a second distinct terminal event for one request is rejected. Also verify the ordinary action is not emitted in the claimant/date slot, player-close/worker-run races serialize under the sect lock, chronological date is correct, and all sources/participants belong to the same sect. **Fail action:** do not ship a “future continuation” represented only by copy or a scheduled row.

#### Gate 2A: Downstream Consumer Allowlist/Denylist

**Owners:** Backend, Memory, Discovery, World History/Sites, Sect Evolution.

| Consumer | Allow test | Deny test |
| --- | --- | --- |
| Canonical event store and replay | Round-trip each of the four event types with its schema version, source links, and stable ID | Malformed/unknown payload versions fail closed for evidence; replay cannot duplicate an event or outbox row |
| Chronicle chronology/rendering | Render each type as its exact process state and preserve root/request links | No wording for any type may assert corroboration, agreement, trust change, or a fact absent from validated source events |
| Procedural memory | `REQUESTED` creates one zero-emotion `PROCEDURAL` memory for role-proven claimant/elder, linked to request | No memory from terminal transitions, emotional memory category, nonparticipant memory, or duplicate on replay |
| Relationship projection | Preserve existing relationship rows for all four event types | Each event type independently proves no score/type update and no `apply_interaction` call |
| Story Issue projection | `REQUESTED` advances only the exact eligible deferred thread once | Foreign root/sect, terminal/unrelated thread, and all terminal review outcomes cannot implicitly resolve or disposition the issue |
| Discovery evidence | Allow only a `ValidatedEvidenceV1` whose cited source events independently pass the existing discovery predicate | Explicitly prove `REQUESTED` alone, any other lifecycle event without valid evidence, and invalid/foreign source citations are rejected |
| Discovery contest | Allow only cited underlying sources satisfying the existing contest eligibility predicate | Explicitly prove `REQUESTED` alone and a completion certificate that fails the contest predicate are rejected |
| Historical-site evidence/creation | Allow only cited underlying source events that satisfy an existing approved site-origin predicate | Explicitly prove `REQUESTED` alone, lifecycle event type alone, prose, participant pair, or invalid evidence cannot create or qualify a site |
| Tradition evidence | Allow only cited underlying events accepted by the existing tradition evidence predicate | Explicitly prove `REQUESTED` alone and unsupported/invalid completion evidence cannot establish a tradition |
| Sect evolution | Allow only cited events accepted by the existing deterministic evolution evidence predicates | Explicitly prove `REQUESTED` alone cannot change mastery, affinity, or evolution state |
| Legendary evidence | Allow only cited source events accepted by the existing legendary source/generation predicates | Explicitly prove `REQUESTED` alone, completion without valid evidence, and a valid certificate for the wrong predicate are rejected |
| World history | Allow only cited source events accepted by the existing world-history evidence predicate | Explicitly prove `REQUESTED` alone and unsupported lifecycle payloads cannot create a history record |

Run each allow and deny test at that consumer's service boundary, not only in the producer. For each of discovery, site, tradition, and legendary evidence, feed `ActionType.REQUEST_RECORD_REVIEW` through canonical materialization and prove the resulting `RECORD_REVIEW_REQUESTED` event and its ID are rejected as evidence by themselves. A completion event is only a carrier of optional validation provenance: consumers must inspect the cited committed source events and independently evaluate their own predicate; the lifecycle event is never substituted for those sources.

#### Gate 3: Return UI And Cross-Surface Provenance

**Owners:** Frontend and Backend; Figma AI visual refinement follows the approved behavior contract.

- Today selects the canonical follow-up event and its returned claimant/root; show the pending review state and source link before offering `complete_review`.
- A player can complete the review in the same session when the event is visible; no real-world day timer, forced notification, or Momentum gate is added.
- Expose `abandon_review` as a distinct authorized response/action, with the same sect/actor authorization and source-link checks as `complete_review`; do not map `dispute_preserved` to it or to `RECORD_REVIEW_COMPLETED`.
- The committed response result remains the source of truth. Loading, stale, unavailable, retry, and offline behavior stay distinct; a failed read is never shown as a quiet/no-event result.
- Preserve the flag contract: API and frontend flags enable together for validation; default-off renders the legacy founding option set and prevents the new write/read path.
- Figma AI refines opening, daily follow-up, and closure presentation only after the event/state vocabulary is fixed. Keep exact source IDs, words that distinguish “review closed” from “truth found,” accessibility, and existing navigation.

**Pass output:** Browser tests cover the deferred branch across a later simulated run, current and stale reads, response submission/retry, source navigation, and flag-off fallback. Figma output is integrated before Sprint 3 study; visual approval does not substitute for comprehension testing.

#### Gate 4: Engineering Exit And Product Handoff

- Run focused domain/decision unit tests, real PostgreSQL worker tests, migration plus reader compatibility tests, API/schema tests, the daily-world determinism/replay suite, typecheck/build, and browser/view-model coverage.
- Compare the two deterministic fixtures: deferred branch must produce one claimant review-request event; record-both branch must not. Compare canonical event/source data, not Chronicle wording.
- Record Agent impact (claimant action only), Relationship impact (none), Memory impact (procedural-only with zero emotional weight), and Event lineage (root -> player defer -> daily request -> optional validated completion/blocked/abandoned outcome).
- Engineering exit requires all prior gates, rollback/replay/idempotency proof for every lifecycle transition, per-consumer allow/deny results, and source links. Product acceptance remains gated on Sprint 3 moderated comprehension/next-day recall; staging latency/rollout remains operationally separate.

**Stop rule:** If the daily event adds no understandable consequence beyond the same-session review, remove it rather than add more prompts. If a reader interprets the follow-up as factual corroboration or changed trust, revise it before Sprint 3.

## Sprint 3: Make The Loop Understandable

**Player promise:** I can identify who changed, understand my part, and decide whether to follow up without reading a wall of text.
**Value / complexity:** A; medium integration plus external research. **Owners:** Frontend, UX Research, Product; Backend supports contract gaps.
**Depends on:** Sprint 2. Staging acceptance requires a reachable approved environment; participant research requires recruitment and consent.

| Task | Deliverable | Acceptance |
| --- | --- | --- |
| `LC-S3-01` | Today -> response -> consequence -> person/source path | One concise human situation and its essential stakes are readable without opening long Chronicle prose. Use only returned people/events; missing people never become roster substitutions |
| `LC-S3-02` | Consistent bounded Story Issue read and ranking | Agree one human-stakes-first policy/version. Preserve comparable-stakes diversity, cross-tier/intermediate-event deduplication, and 1/5/8 caps; truncated or failed reads never become authoritative quiet |
| `LC-S3-03` | State, access, and regression coverage | Loading, quiet, error/retry, stale, partial, offline read-only, and source navigation pass at mobile/desktop viewports. No identity choice or premature unsupported identity interpretation is added |
| `LC-S3-04` | Moderated usability and next-day recall report | Use the predeclared protocol; record person recall, consequence comprehension, causal attribution, time to value, and reasons to return. Clear/Unclear feedback and clicks are diagnostic only |
| `LC-S3-05` | Validation deployment and query rehearsal evidence | Verify default-off and explicitly enabled configurations, rollback, private data isolation, representative query plans, fresh-session latency, and concurrent/retry behavior. Separate local proof from missing staging proof |

**Agent / Relationship / Memory / Event:** Present the same canonical bundle across Today, dossier, and source history. Do not add a memory or bond change to make a screen seem emotionally complete.

**Ranking contract for `LC-S3-02`:** Reconcile the current design/runtime policy before changing it: human stakes, consequence visibility, relationship impact, explicit continuity, material novelty, then recency, with stable canonical event/thread IDs as final ties. Prove bounded truncation cannot conceal the best eligible story; otherwise mark the result partial rather than implying exhaustive selection. Measure eligible-person coverage rather than treating hash rotation as guaranteed eventual inclusion. Historical reconstruction uses recorded simulation-date associations; unsupported legacy rows require an approved backfill policy or an unavailable state, never the latest date.

**Demo:** A first-time participant encounters the situation, responds, explains the committed change, and opens the correct person/source without coaching.

**Engineering done:** Focused backend and PostgreSQL checks, route/view-model tests, typecheck/build, relevant visual checks, and 5/50/500 cap cases pass. The accepted bounded daily raw-event query for standalone updates remains explicitly documented and measured.

**Product gate:** Proposed targets, approved in Sprint 0, are at least 80% person/change recognition within 60 seconds, 80% correct choice/consequence attribution, and 70% next-day recall of a person plus a specific encounter. Report actual participant counts and missing follow-ups; 5-10 usability participants do not prove a retention uplift. Local moderated findings can guide iteration while staging is unavailable, but cannot satisfy deployment or live performance gates.

**Stop rule:** If people remain forgettable or choices feel cosmetic, open a rework sprint on this encounter. Do not begin Sprint 4 to compensate with more content. Recruitment or staging delays are blocked work, not permission to widen scope.

**Not in scope:** More scenario families, new navigation shells, public rollout without operational acceptance, or retention-lift claims from usability sessions.

## Sprint 4: A Remembered Record Has A Place

**Player promise:** I recognize why this archive matters to someone I already know.
**Value / complexity:** A, conditional; medium-high integration. **Owners:** World Systems/Backend, with Product/Narrative approval.
**Depends on:** Sprint 3 product gate passes. No commitment before that gate.

| Task | Deliverable | Acceptance |
| --- | --- | --- |
| `LC-S4-01` | One prior encounter establishes a record and its human connection | A real committed event identifies the person and record before any loss. Existing histories are not backfilled with invented attachment |
| `LC-S4-02` | Reachable authorized archive-origin workflow | Reuse the explicit world-history command and source predicate. Supply actual loss/location/visibility facts and a valid authored site profile; operator/test scenario invocations are labeled, not claimed as autonomous production |
| `LC-S4-03` | Persistent site and historical-cause read | One qualifying cause creates one site and evolution provenance. Near misses create none. Public location existence does not expose private people, fragments, or evidence |
| `LC-S4-04` | Existing-route cause/person navigation and state coverage | The player can inspect why the site exists, who is affected, known versus missing facts, and real expedition readiness; do not add a generic map/dashboard or a page per table |

**Agent / Relationship / Memory / Event:** A known person has an existing connection to the record; loss affects only declared facts; recollections remain attributable; site origin retains its canonical cause. A new social consequence is not automatic.

**Demo:** Trace one witnessed record to one committed historical cause and one persistent site. Show a near-miss source rejected and a foreign owner denied private evidence.

**Definition of done:** Historical cause, site persistence/version, authorization, valid profile ownership, source links, and replay are proven end to end. A short comprehension review confirms players can name a person and why the place matters.

**Not in scope:** Random fires, destructive login penalties, extra site-origin families, new injury/death mechanics, or expeditions creating ruins.

## Sprint 5: The People Who Return Matter

**Player promise:** Choosing who goes changes a legible human consequence, not only a reward.
**Value / complexity:** A, conditional; medium-high. **Owners:** Simulation/Backend and Frontend, with Product review.
**Depends on:** Sprint 4; one source-backed site/profile and known people.

| Task | Deliverable | Acceptance |
| --- | --- | --- |
| `LC-S5-01` | One roster-selected expedition through the existing resolver | Validate owned leader, unique eligible roster, strategy, site visibility/profile/version, and idempotency. Explain the facts needed for informed choice without inventing success or unmodeled capabilities |
| `LC-S5-02` | Canonical result and relational consequence bundle | Persist outcome, participant roles, supported artifacts/site evolution, warranted memories, actual relationship changes, and outbox atomically. Pending/blocked/failure/artifact-free/success remain distinct |
| `LC-S5-03` | Specific human follow-up and closure predicate | Replace reliance on a generic rhetorical discovery question with an explicitly supported open condition. Open/advance an issue only when it remains unresolved; a complete encounter may simply end |
| `LC-S5-04` | Return experience and immediate supported response | Lead with named returning people and one concrete change; evidence and Chronicle are optional continuations. A supported conversation can advance in-session without waiting for another day |

**Agent / Relationship / Memory / Event:** Use actual selected actors and supported mentor/bond inputs; save only warranted recollections and relational effects; preserve site/outcome/discovery source IDs separately. Positive deltas alone do not prove affection or reconciliation.

**Demo:** Compare approved roster/strategy alternatives and show the actual human consequence. Replay the command and verify one result bundle, no duplicate recovered evidence, and no new site.

**Definition of done:** PostgreSQL, API, and browser tests prove the full `site -> expedition -> event -> memory/relationship -> eligible issue -> Chronicle sources` loop and its near misses. Players can explain who returned, why they mattered, and what changed; recalling loot alone fails the product gate for Sprint 6.

**Not in scope:** Loot rarity tables, normalized inventory, invented injuries, prestige/affinity balances absent from owning models, or expanded expedition families.

## Sprint 6: One Record, Two Supported Readings

**Player promise:** Two people I know can disagree intelligently about the same history.
**Value / complexity:** A/B, conditional; high semantic integration risk. **Owners:** Narrative Systems/Backend with UX Research.
**Depends on:** Sprint 5 product gate passes and the same small cast remains relevant.

| Task | Deliverable | Acceptance |
| --- | --- | --- |
| `LC-S6-01` | One authored two-reading evidence fixture | Define independent supporting and contradicting records. A restricted archive alone proves neither preservation nor deception as a hidden motive |
| `LC-S6-02` | Authorized evidence/hypothesis read and supported examination action | Reuse current discovery/contest services and exact source declarations. Players engage a person or record, not select an affinity or desired discovery output |
| `LC-S6-03` | Supported contest outcomes and social-state separation | Keep support and contradiction distinct. Scores never select truth. Use explicit outcome directives; synthesis requires a separately supported reading, and social reconciliation does not imply historical consensus |
| `LC-S6-04` | Concise person/interpretation/source experience and comprehension review | Players can distinguish observed fact, supported interpretation, and missing evidence, and name who holds the disagreement without reading the whole archive |

**Agent / Relationship / Memory / Event:** People and their recorded statements remain identifiable; bonds change only through approved interactions; memories recall source facts; candidate/evidence/outcome events are separately cited.

**Demo:** Present both readings, add one genuine contradiction, and show that the system preserves a contested state rather than declares the higher score true.

**Definition of done:** Current contest rules are reused; duplicate sources, foreign/private evidence, unsupported motives, conflicting retries, and false synthesis are rejected. Product review confirms uncertainty is understandable and still about people.

**Not in scope:** General debate platform, physical schism, roster/asset transfers, public discovery warfare, or gameplay effects inferred from an interpretive schism record.

## Sprint 7: Recover Something Already Remembered

**Player promise:** Recovering a partial record reconnects me with a person and history I actually knew.
**Value / complexity:** A/B, conditional; high integration risk bounded to one record. **Owners:** World/Discovery Systems and Backend; Product signs loss semantics.
**Depends on:** Sprint 6 and a genuinely known discovery/record. Unknown knowledge disappearing is not a valid attachment scenario.

| Task | Deliverable | Acceptance |
| --- | --- | --- |
| `LC-S7-01` | One explicit qualified loss with surviving facts | Reuse existing lifecycle/source owners. The cause identifies actual affected knowledge and surviving fragments; do not erase original discovery history or punish player absence |
| `LC-S7-02` | Owner-visible fragment and independent recovery evidence | Use existing fragment/recovery contracts, access rules, and digests. A fragment is a source-backed partial record, not a collectible percentage |
| `LC-S7-03` | Rediscovery and minimal historical-scar context | Require separately verified recovery evidence. Preserve old and new readings, contradictions, known losses, and partial/irrecoverable outcomes. Add a scar projection only if needed for a later human consequence |
| `LC-S7-04` | Person-linked recovery encounter and validation | Return to the same cast/history; show what is recovered and what remains unknown, without fabricating a reunion or healed relationship |

**Agent / Relationship / Memory / Event:** The holder/witness is explicit, social effects remain independently sourced, earlier recollections retain ownership, and discovery/loss/fragment/recovery/rediscovery each preserve their own canonical cause.

**Demo:** Follow one previously understood record through qualified loss, a surviving fragment, verified recovery, and a partial rediscovery. Repeating the same evidence produces no extra support.

**Definition of done:** Replay and near-miss tests pass; original history survives; private evidence is not cached offline. Participants remember the person behind the loss and can explain why recovery mattered. If it feels like inventory restoration, rework before Sprint 8.

**Not in scope:** Automatic founder-death effects without a canonical producer, disaster treadmill, fragment trading, universal trauma scores, or permanent scar buffs.

## Sprint 8: Recognize What People Passed On

**Player promise:** The sect's identity describes a history I recognize rather than a class I selected.
**Value / complexity:** B with a visible payoff; medium for an existing bounded read, high if lineage is missing. **Owners:** Sect Evolution/World History and Frontend; Product/UX Research gate release.
**Depends on:** Sprint 7 product gate, retention evidence supporting continued investment, and explicit real transmission/cohort provenance. Do not invent generations to make this sprint fit a calendar.

| Task | Deliverable | Acceptance |
| --- | --- | --- |
| `LC-S8-01` | One witnessed transmission/tradition lineage | Reuse existing evolution transitions and world-history source links. Name contributors and evidence; a manuscript or elapsed time alone does not establish a tradition |
| `LC-S8-02` | Late bounded identity/legacy interpretation | Reuse the 21-dimension capability model plus separate cited social history. Preserve contested/absent fields; no replacement DNA engine or morality score |
| `LC-S8-03` | Counterfactual history and reveal-policy tests | Equal capability totals with different supported histories may yield different or contested readings. Early founding remains people-first; no identity selection or unsupported reveal |
| `LC-S8-04` | Recognition and return review | Players name contributing people/events before the identity label. Report D7/D30 evidence only from the predeclared cohort design; do not turn a small interview sample into retention proof |

**Agent / Relationship / Memory / Event:** Successors receive cited inheritance, not copied personalities; actual transmission bonds matter; recollections remain attributed; generation/tradition/identity records remain distinct facts.

**Demo:** Show two histories with equal capability totals and different named contributions, then inspect their supported readings and limitations.

**Definition of done:** The player-facing explanation is grounded, late, bounded, and recognizable. Missing lineage blocks legacy claims. No new power modifier, class picker, culture-specific mechanics, or hidden score UI is introduced.

**Not in scope:** New progression ladders, broad generation simulation, new affinities, or a world-history management dashboard.

## Sprint 9: Decide Whether Legendary Recognition Helps

**Player promise:** An exceptional interpretation honors a remembered history without turning it into an unlock target.
**Value / complexity:** B, conditional; medium for offline evaluation, high for new predicates/public reach. **Owners:** Product, Narrative/History Systems, Simulation; Backend verifies evidence.
**Depends on:** Sprint 8, genuine lineage/scar/counter-evidence, retained interest in the people/history, and an explicit funding decision. This sprint may legitimately end with no new player-facing feature.

| Task | Deliverable | Acceptance |
| --- | --- | --- |
| `LC-S9-01` | Offline replays using the existing legendary evaluator | Use only current concepts and explicit generation/evidence sources. Measure qualification across varied histories; current thresholds do not themselves prove rarity |
| `LC-S9-02` | Recipe/meta and counterplay review | No repeated-action rush guarantees Creation/Fate/Oblivion/Shadow. Preserve independent sources and contradictions; do not reward intentional destruction or betrayal as a dominant shortcut |
| `LC-S9-03` | One conditional history-first presentation | Only if product review passes, expose citations and paired vulnerability for one supported reading. Multiple qualifying concepts remain contested; no new concept enum or affinity recipe |
| `LC-S9-04` | Explicit ship/defer decision | Players recall people/history before the label. If the label adds no value, retain the encounter and defer legendary presentation. Public claims need separate authorization/privacy/counterplay acceptance; otherwise remain private |

**Agent / Relationship / Memory / Event:** Require actual social transmission if claiming relationships shaped the outcome; no invented memories or cohort identity; cite established tradition/discovery/scar/counter-evidence events.

**Demo:** Remove the legendary label from the same history and compare comprehension/attachment. Show the supported weakness and a history that correctly remains insufficient or contested.

**Definition of done:** A reproducible evaluation report and an explicit product decision exist. Shipping is not required for completion. No direct combat/economy benefit, extra PvP ladder, fixed recipe, or exclusive win condition is introduced.

**Not in scope:** New legendary concepts, mechanical cosmology, public evidence theft/destruction, or any guarantee of a rare output.

## UI Workstream By Sprint

These are part of each owning sprint, not a separate visual redesign phase. `LC-Sn-UI` IDs can be tracked alongside the existing backend/product tasks.

| Sprint | UI task | Deliverable | Acceptance |
| --- | --- | --- | --- |
| 0 | `LC-S0-UI` | Inventory Today, People, source-event, and Chronicle paths for the selected situation; record usable, loading, empty, error, offline, and pending states | Existing behavior is mapped with real route/API/source references. Note what the functional prototype already provides and what Figma will need to refine; no new visual direction is selected |
| 1 | `LC-S1-UI` | Functional opening and choice flow for the declared claimant, two record dispositions, submission, and immediate consequence | Uses the persisted root/people and server response. No target picker for the fixed claimant, Momentum spend, false relationship status, optimistic canonical state, or unsupported memory claim |
| 2 | `LC-S2-UI` | Same-session review continuation and branch-specific next scene; surface later daily continuation only when its canonical producer exists | Deferred, active, terminal, unavailable, stale, and retry states remain distinguishable. Actions are enabled only when the server says they are valid |
| 3 | `LC-S3-UI` | Figma AI refinement of the stabilized Phase 1 screens/assets, integrated into the existing Today/People/source flow | Figma owns visual decisions. Preserve behavior, source links, copy truth, responsive layout, accessibility, and existing navigation. Complete this before the moderated Phase 1 study |
| 4 | `LC-S4-UI` | One existing-route historical-site/record view with person connection, origin, known/missing evidence, and access state | Shows only returned canonical data; private evidence remains owner-scoped and absent offline. No site is implied by an expedition |
| 5 | `LC-S5-UI` | Existing-route roster/strategy submission and truthful expedition result states | Distinguishes pending receipt, blocked, failure, artifact-free, and committed success. Never render a completed result from HTTP 202 or predicted outcome |
| 6 | `LC-S6-UI` | One contested-record view separating source facts, each interpretation, support, contradiction, and unknowns | No numeric score selects truth; citations and participant identities come from authorized API data. Social reconciliation is not shown as historical consensus |
| 7 | `LC-S7-UI` | Known-loss, surviving-fragment, recovery, and rediscovery states for the same record | Preserves the original record and clearly marks partial/irrecoverable states; no collectible progress bar, missed-login penalty, or fabricated reunion |
| 8 | `LC-S8-UI` | Late lineage/legacy interpretation in existing identity/history surfaces | Names contributing people and linked sources; absent and contested lineage remain explicit. No class selector or unsupported identity label |
| 9 | `LC-S9-UI` | Conditional legendary-history presentation only if Product approves the evaluator result | If shipped, show citations, uncertainty, and paired vulnerability. Otherwise keep results offline and expose no unlock meter or public claim |

## Shared Definition Of Done

### Engineering Completion

- Canonical inputs, owning rules, source declarations, and supported outcomes are documented for the slice. No free-form prose, AI output, culture labels, telemetry, or missing-data inference determines facts.
- Focused domain/application/API checks pass before broader regressions. Use repo `.venv`; add tests in existing owning homes where suitable rather than a parallel test hierarchy.
- Real PostgreSQL proves same-sect validation, transaction rollback, replay/idempotency, conflicting payload rejection, concurrent/stale-input behavior, and no duplicate canonical effects.
- API schemas and frontend runtime validation agree. Same-origin BFF, CSRF, centralized query keys/invalidation, privacy, and offline read-only boundaries are preserved.
- When the slice touches UI: route/view-model checks, typecheck/build, relevant viewport screenshots, and supported 5/50/500 roster caps pass. Keep visual treatment separate from this behavior plan.
- Figma handoff states the canonical people/events, available actions, and required state variants; it leaves visual direction to Figma AI. Integrated visuals cannot imply uncommitted facts or actions absent from the API.
- Migration changes, when necessary, are forward-only/idempotent and pass the whole-chain policy check on a disposable database. Do not reset existing local data or downgrade history for rollback.
- Docs state implemented versus proposed versus unavailable behavior accurately. Every demo source/person link resolves to a returned canonical ID.

### Product Acceptance

- A player can name a person, a concrete change, and a reason it matters. The agreed scenario/research gate passes or the sprint is explicitly returned for rework.
- Engineering tests are not evidence of attachment, comprehension, or retention. Human sessions, follow-up, and cohort measurements remain named external work with their own owner and status.
- The next sprint's entry criteria are reviewed explicitly. No silent promotion of a technically finished subsystem into a player-ready feature.

### Operational Acceptance

- Validation rollout is explicit and reversible. Prior Today remains available while disabled. No switch is removed until player and operational evidence justify it.
- Query plans cover candidates, participants, provenance, simulation anchor, and the accepted bounded-update exception. Sample fresh sessions, representative 500-member histories, and concurrent workloads. Existing read-query targets remain P50 <= 100 ms, P95 <= 250 ms, P99 <= 500 ms; report HTTP latency separately.
- Missing staging resources, absent telemetry, private-evidence cache risks, or unrun load tests are blockers, not passed acceptance. Use read-only preflight and approved environment configuration; never put credentials or player prose in reports.

## Delivery And Handoff Format

Maintain a sprint record containing: goal; task IDs/status; changed owning surfaces; automated verification commands/results; canonical source/participant examples from sanitized fixtures; product observations; blockers; acceptance decision; next permitted task.

Use statuses `not started`, `in progress`, `engineering complete`, `awaiting player validation`, `accepted`, `blocked`, or `rework`. Never collapse `engineering complete` and `accepted`. Do not advance to later content breadth while an earlier product gate is in rework.

Example implementation request:

```text
Implement LC-S1-01 and its focused tests only.
Start from the existing Story Issue projection and exact situation/root provenance.
Preserve founding behavior, deterministic gameplay, ownership, replay, and AI boundaries.
Do not implement LC-S1-02 or begin site/discovery scope in this change.
Report changed files, verification, remaining risks, and the next task.
```

## First Commitment

The next step is Product/Narrative review of the two implemented record dispositions and their player-facing meaning. If approved, complete Sprint 2's branch-conditioned daily continuation, then integrate the Figma AI refinement described by `LC-S3-UI` before the moderated Phase 1 study. If the review changes the meaning or closure rule, update the contract and rerun focused verification before recruitment. Keep Phase 2-4 work gated on the Phase 1 player-value result.

The objective is not to finish ten sprints. It is to find the smallest causal human experience players remember, validate it, and expand only while evidence supports doing so.