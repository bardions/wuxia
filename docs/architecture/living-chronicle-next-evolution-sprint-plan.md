# Living Chronicle: Next Evolution Sprint Plan

**Date:** 2026-11-04
**Status:** Proposed execution backlog. The clean-account local walkthrough is complete and the bounded courtyard-response UI is functional. Moderated player acceptance and staging remain outstanding. This document does not claim product acceptance or deployment authorization.
**Strategy:** [Living Chronicle Next Evolution Implementation Plan](living-chronicle-next-evolution-implementation-plan.md).
**Immediate commitment recommendation:** Prepare the Phase 1 product review and Sprint 14 locally. The sequencing adjustment below defers staged and participant validation until after implementation sprints. Lineage integrity remains mandatory before any Sprint 10 history exposure; Sprints 4-10 remain conditional backlog, not promised scope.
**Sprint 0 execution record:** [Readiness audit and exit decision](living-chronicle-sprint-0-readiness-record.md). Current technical recommendation is `READY WITH NAMED BLOCKERS`; moderated acceptance and staging remain gates. The original rework recommendation is retained as history.

## Current Assessment Addendum (2026-11-17)

This addendum records a read-only project review; it does not mark a sprint accepted.

- **World-history lineage was not strict enough for exposure at this review.** `WorldHistoryEngine.open_generation` checked only whether any caller-supplied ancestor had dated evidence. A mocked execution confirmed that an unsupported ID could be recorded beside a supported one. Sprint 11's local implementation now rejects that case; its production source-readiness result remains unavailable.
- **Local verification is incomplete.** The review ran 78 focused unit tests successfully, but one PostgreSQL test was skipped because `POSTGRES_INTEGRATION_URL` was unset; Docker/PostgreSQL was unavailable. Frontend typecheck passed. Current full-repository checks reported 622 Ruff diagnostics and 323 MyPy diagnostics; these are triage counts, not a claim that every diagnostic is new or a distinct product defect.
- **Staging is not deployed.** A read-only Azure preflight found the staging resource group but not the expected `wuxia-api-staging` app. No resources were provisioned. Staging, rollback, provider failure, and capacity rehearsal remain unverified.
- **Player acceptance is still open.** The V2 situation rollout is default-off. Its earlier clean-account walkthrough predates the paired flags; Product/Narrative review, an enabled-flag walkthrough, and moderated comprehension/next-day follow-up remain outstanding. Existing planning documents also specify different proposed study sizes; reconcile the approved protocol before recruitment.
- **One account-recovery message overstates behavior.** The forgot-password page accepts an address locally and shows copy implying instructions are on the way, but sends no recovery request. Correct the message or implement the real flow before player study.
- **Worker capacity is unknown.** Finalization uses a global advisory lock. Measure the intended rehearsal cohort before changing lock scope or claiming multi-worker scaling.
- **Review-state caveat:** the reviewed working tree contained uncommitted changes, including two new migrations. All release claims must be re-run against a reviewed candidate commit and disposable database; this addendum does not certify that working tree.

The findings and the closeout sequence below are readiness work, not permission to provision cloud resources, expose conditional features, or claim retention or monetization results.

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
| 4 | Phase 2 | Give a remembered record one historical site | A, conditional | Approved scope and sources; Sprint 3 product gate before exposure | One qualified site with a known person and canonical past |
| 5 | Phase 2 | Make an expedition change a human situation | A, conditional | Sprint 4 | Roster -> outcome -> consequence -> supported continuation |
| 6 | Phase 3 | Let two people disagree about one record | A/B, conditional | Sprint 5 sources; its product gate before exposure | Two supported readings without a numeric truth winner |
| 7 | Phase 3 | Recover part of a history the player remembers | A/B, conditional | Sprint 6 | Qualified loss -> fragment -> independently verified rediscovery |
| 8 | Phase 4 | Recognize transmission and earned identity | B with visible payoff | Real lineage; Sprint 7 product gate before exposure | Named contributors and source-cited legacy, no class picker |
| 9 | Phase 4 | Evaluate whether legendary recognition adds value | B, conditional | Sprint 8 and retained player interest | Offline evidence first; expose only after a separate product decision |
| 10 | Phase 4 | Validate and conditionally integrate world-history context | B, conditional | Sprint 9 decision, real explicit lineage sources, and cohort approval | Source-cited history remains context-only; defer if provenance or player value is absent |
| 11 | Readiness | Enforce exact, fully supported generation lineage | B, integrity gate | Sprint 10 engine; before any history exposure | Every declared ancestor has qualifying same-sect dated evidence; replay and rollback pass |
| 12 | Readiness | Establish a passing code, migration, and PostgreSQL baseline | B, release gate | Reviewed candidate changes; Sprint 11 tests | Required CI checks and clean-database migration/integration gates pass on one commit |
| 13 | Readiness | Deploy and rehearse the approved staging environment | B, deferred release gate | After implementation sprints; Sprint 12 candidate and explicit infrastructure approval | Fresh-account daily-loop, worker recovery, rollback, and threshold report pass |
| 14 | Readiness | Prepare player-value validation; decide alpha readiness at the final gate | A/B, release gate | Product/Narrative semantic review for preparation; Sprint 12 and Sprint 13 for final acceptance | Approved protocol, enabled-flag walkthrough, participant evidence, and separate product/operations decisions |
| 15 | Character identity | Make the existing dossier person-first and evidence-bounded | A/B, local implementation | Existing owner-scoped profile, event, memory, and relationship reads | Trustworthy recent-event ordering, honest read states, source links, and mobile-readable hierarchy; player validation remains deferred |
| 16 | Character development | Deliver one deterministic, evidence-backed Wisdom attribute | B, local implementation | Sprint 15 dossier; explicit assigned-research actor and canonical event provenance | Capped growth, owner-scoped source read, replay-safe worker transaction, PostgreSQL migration/rollback/replay proof; player and release acceptance remain deferred |
| 17 | Character development | Preserve an explicitly selected research focus as source-linked context for Wisdom | B, proposed local implementation | Sprint 16 lifecycle and owner-scoped read; Product approval of a bounded focus vocabulary | Selected focus survives retries and resolution, matches canonical event provenance, appears in the dossier without changing awards; hosted and player validation remain deferred |
| 18 | Readiness | Close character-development engineering acceptance gaps | B, in progress | Approved disposable database and isolated real-browser proof | Migration, PostgreSQL matrix, and real response-loss proof pass on one candidate; product and release decisions remain separate |
| 19 | Readiness | Decide controlled closed-alpha readiness for one candidate | A/B, blocked | Sprint 18 engineering acceptance, candidate authority, environment approval, and product/research decisions | Candidate-bound engineering, operational, player, and explicit release decisions |

### Sequencing Adjustment (2026-12-02)

At the user's direction, defer Azure provisioning and deployment, hosted staging/recovery/capacity testing, and final player-acceptance testing until after the planned implementation sprints. Sprint 14 preparation and approved character-dossier implementation work may proceed locally; retain Sprint 13 and Sprint 14 acceptance as open final-release gates, not completed sprints. Finish the approved character-development implementation slices before that final gate.

This adjusts the timing of the earlier staging and moderated-research entry gates for local implementation only; it does not waive final evidence, feature-freeze rules, source and ownership contracts, security, or Product/Narrative decisions about semantics and conditional scope. Sprints 4-10 remain conditional; any implemented but unvalidated feature must remain unexposed until its own product and release gates pass. Do not invent canonical producers or enable a feature merely because its validation is deferred.

This plan interprets the requested testing deferral as hosted/release and player-acceptance testing. Continue the smallest relevant local automated checks, including isolated PostgreSQL checks where a change needs them; these establish engineering evidence, not staging or player acceptance. Delaying player feedback increases rework risk. A later combined gate must review one authorized candidate SHA, rerun required full checks, complete Sprint 13's hosted proof, run Sprint 14's player study, and record separate Product and Operations decisions.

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

**Still outstanding:** Rerun the clean-account live walkthrough with `STORY_ISSUES_ENABLED=true` and `NEXT_PUBLIC_STORY_ISSUES_ENABLED=true` against disposable Postgres; Product/Narrative acceptance; moderated comprehension and next-day recall; staging deployment/performance (`wuxia-api-staging` was absent at the read-only preflight). The earlier live walkthrough passed both branches before the paired gates were added and is historical baseline only. Automated tests and that walkthrough are not product acceptance. At the deferred final gate, recruit only after Product/Narrative approves the scenario and protocol; deploy only with the required candidate and staging approvals.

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

**Stop rule:** If the later player study finds people forgettable or choices cosmetic, rework this encounter before exposure. Deferring research does not itself approve Sprint 4 scope or establish player value; follow the sequencing adjustment above for conditional local implementation.

**Not in scope:** More scenario families, new navigation shells, public rollout without operational acceptance, or retention-lift claims from usability sessions.

## Sprint 4: A Remembered Record Has A Place

**Player promise:** I recognize why this archive matters to someone I already know.
**Value / complexity:** A, conditional; medium-high integration. **Owners:** World Systems/Backend, with Product/Narrative approval.
**Depends on:** Approved scope and canonical sources for any local implementation; Sprint 3 product acceptance remains required before exposure. Deferring the study does not approve the scope.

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

## Sprint 10: Validate World-History Context

**Player promise:** A successor can inspect the history they explicitly inherit without that history silently changing their capabilities.
**Value / complexity:** B, conditional; the World History Engine already exists. **Owners:** World/History Systems and Backend; Product/UX Research gate any player exposure.
**Depends on:** Sprint 8 lineage approval, Sprint 9 ship/defer decision, real canonical source evidence with explicit generation IDs, and a predeclared cohort/research protocol. This sprint may end with offline validation and no player-facing feature.

| Task | Deliverable | Acceptance |
| --- | --- | --- |
| `LC-S10-01` | Source and generation readiness inventory | Count only real, same-sect canonical sources with owner-declared generation IDs; list missing predicates as unavailable. Never derive generations from dates, names, fixtures, or elapsed time |
| `LC-S10-02` | Bounded generation-opening integration | Reuse `WorldHistoryEngine.open_generation`; require owner authorization and explicit ancestor IDs. Preserve stable replay and reject empty, self-referential, or unsupported lineage. Do not add automatic generation scheduling |
| `LC-S10-03` | Conditional owner-scoped history read | If Product approves a player use case, expose the existing legacy/impact projections with source IDs, generation lineage, digest/as-of scope, uncertainty, and vulnerabilities. Keep private evidence owner-scoped and out of offline caches |
| `LC-S10-04` | Counterfactual and no-mutation proof | Equal capability totals with different supported histories may produce different or contested context. Verify source-generation filtering, replay, rollback, and unchanged Momentum, Qi, mastery, identity, ownership, and progression |
| `LC-S10-05` | Staging/research ship-defer decision | Players identify contributors and source events before interpreting inherited context. Use retention measures only with the predeclared cohort and sufficient observations. If source evidence or comprehension is inadequate, defer exposure |

**Agent / Relationship / Memory / Event:** Name agents only from canonical participants; relationship facts may contextualize but do not alone prove inheritance; memories stay attributed; generation opening, evidence, legacy, and impact remain separate canonical events/projections.

**Demo:** Open a generation from approved explicit ancestors, inspect source-linked history and vulnerabilities, then show that the same sect capability/gameplay state is unchanged. Include a history that correctly remains unavailable or insufficient.

**Definition of done:** A reproducible source-readiness report, passing replay/near-miss/no-mutation checks, and an explicit Product decision exist. Shipping is not required. No duplicate history engine, new progression ladder, automatic generation, gameplay modifier, or public claim is introduced without separate approval.

**Not in scope:** Rebuilding `HistoryReducer`, `LegacyProjector`, or `HistoricalImpactEngine`; inferring lineage; creating production source facts; world-history dashboards; direct combat/economy/ownership effects; public evidence exposure without authorization.

## Readiness Follow-Through: Sprints 11-14

These are ordered closeout sprints for the findings above, not an expansion of the conditional content roadmap. Keep Sprints 4-10 gated by their existing product and evidence prerequisites. Local product research may proceed when its approved protocol and consent requirements are met, but it does not substitute for staging acceptance.

### Sprint 11: Admit Only Supported World-History Lineage

**Goal:** A generation can cite only ancestor generations that have individually supported, dated, same-sect canonical evidence. One valid ancestor must not legitimize unsupported IDs listed beside it.
**Priority / severity:** P1 integrity fix; high risk to provenance and player trust if history is exposed. **Owners:** Backend/World History; Operations supplies a disposable PostgreSQL environment.
**Effort:** Small-to-medium engineering slice; re-estimate after reproducing on PostgreSQL.
**Depends on:** Existing Sprint 10 engine. No UI or product exposure is authorized by this sprint.

**Implementation update (2026-11-19):** The mixed-lineage defect was reproduced against disposable PostgreSQL, then fixed at both opening and direct projection boundaries. Readiness now revalidates canonical source ownership, simulation date, evidence identity, exact declaration, and family predicate; projections consume only validated evidence. Owner-scoped readiness inspection classifies explicit IDs as supported, unavailable, or rejected; [the operator command](historical-sites-discoveries-and-expeditions.md#u8-world-history-engine-v1) uses a read-only transaction. Focused PostgreSQL/domain tests verify invalid source evidence is rejected and excluded from projections, alongside authorization, injected rollback, replay, and unchanged gameplay state. These are fixture results, not production lineage evidence. No authorized production database or real ancestor IDs were supplied, so the actual supported/unavailable/rejected production inventory is **not measured**; do not treat empty or fixture results as a production report.

| Task | Deliverable | Acceptance |
| --- | --- | --- |
| `LC-S11-01` | Explicit ancestor validation at generation opening | Reject each unsupported, undated, foreign-sect, or otherwise ineligible ancestor independently; do not infer lineage or silently filter invalid IDs |
| `LC-S11-02` | Negative-path and mixed-lineage tests | Cover empty/self lineage, one valid plus one unsupported ancestor, wholly unsupported IDs, wrong-sect evidence, and evidence without a simulation date; rejection persists no partial opening or projection |
| `LC-S11-03` | Replay, rollback, and no-gameplay-mutation proof | Repeated valid openings remain stable and idempotent; injected failure rolls back the canonical opening and projections; Qi, Momentum, mastery, identity, ownership, and progression remain unchanged |
| `LC-S11-04` | Source-readiness result | Report supported, unavailable, and rejected generation IDs from canonical rows only; fixtures and prose do not count as production lineage |

**Definition of done:** The mixed-validity reproduction fails closed, every accepted ancestor is independently evidenced, and focused unit plus disposable-PostgreSQL replay/rollback tests pass. No generation UI ships from this sprint.
**Not in scope:** Automatic ancestry, deriving generations from dates/names, producing lineage facts, or gameplay effects.

### Sprint 12: Restore a Verifiable Code and Database Baseline

**Goal:** A reviewed candidate commit passes the repository's required quality and database gates without masking diagnostics or risking developer data.
**Priority / severity:** P0 release gate; technical checks are reported green on the worktree, while exact-candidate signoff remains open. **Owners:** Backend and Frontend, with Operations support for isolated PostgreSQL.
**Effort:** Medium-to-large; the current local diagnostic counts are triage inputs, not an estimate.
**Depends on:** Sprint 11 regression tests and an agreed candidate change set.

| Task | Deliverable | Acceptance |
| --- | --- | --- |
| `LC-S12-01` | Diagnostic baseline and triage | Re-run the exact CI commands on the candidate commit; fix code-owned failures, including undefined-name diagnostics; record any explicitly accepted baseline with owner and reason rather than loosening rules |
| `LC-S12-02` | Migration review and clean-database proof | Review every candidate migration for forward-only, idempotent behavior; verify one Alembic head, fresh-database upgrade, `alembic check`, and relevant PostgreSQL tests using a disposable database |
| `LC-S12-03` | Targeted and regression verification | Run focused affected tests, the relevant backend unit/API gates, and frontend typecheck/build; record exact commands and results for the same commit |
| `LC-S12-04` | Scope and handoff hygiene | Confirm all intended edits are reviewed and no unrelated working-tree changes are accidentally included; do not reset, discard, or test against valuable/shared databases |

**Definition of done:** Required CI checks pass (or an explicitly approved baseline is documented without claiming green), migrations apply cleanly to a disposable database, and PostgreSQL tests do not silently skip. Findings from an earlier commit do not count as evidence for the candidate.

**Implementation status (2026-11-19):** Partial; the owner accepted all current worktree changes as the candidate scope, but no reviewed candidate SHA exists.

- Completed: repository-wide Ruff and MyPy diagnostics now pass, alongside fixes for three undefined `date` annotations, duplicate outbox metadata and event schema fields, and ORM forward-reference types; supplied canonical simulation dates and a committed run in replay fixtures, and applied safe lint fixes. Backend unit tests passed (1,216); the world-history engine integration suite passed (7) on a disposable PostgreSQL cluster. Earlier focused authentication, legendary, and event API/realm tests also passed.
- Database proof: fresh upgrade and repeated upgrade passed on a disposable PostgreSQL cluster; `alembic heads` reports the single head `2026_11_10_0053_event_type_column_enum.py`. Focused PostgreSQL suites passed (lineage 7, admin metrics 5, auth abuse 8, replay/idempotency 22, and event-store/outbox 4). After earlier lint-only migration edits, all 42 edited upgrade/downgrade ASTs matched the staged snapshot; this comparison predates later SQL whitespace wrapping, which was verified by fresh/repeated upgrades and 16 replay/site tests. `alembic check` still fails on schema/model drift, also reproduced at committed HEAD.
- The targeted Ruff `F821` check and ORM mapper configuration passed. Founding review and Story Issue SQL row types were corrected; their focused unit tests and the disposable-PostgreSQL founding review replay passed. Signed tokens with non-object JSON payloads now raise `TokenError` explicitly. Treaty shared mastery is parsed as its canonical enum and invalid values are rejected; the targeted unit and disposable-PostgreSQL replay tests passed. See the latest verification below for the current gate status.
- A MyPy diagnostic exposed a real sect-action lifecycle defect: the production repository rejected the event-ID argument and the fallback discarded status and timing. The repository and port now persist those fields without the fallback. On disposable PostgreSQL, scheduled and immediate actions preserve their submitted lifecycle, scheduled completion runs once only when due, and replay is stable. Daily production now explicitly rejects an alliance without a target and a missing canonical action event. The affected daily, lifecycle, Story Issue, outbox, site, legendary, and relationship suites passed (43). Existing affected lifecycle rows require canonical-event review before any repair or rollout; no backfill has been made.
- Stored action UUIDs now reject malformed values explicitly. The event-store session append accepts a read-only sequence, and mixed site/expedition event lists are typed as canonical events. Focused lifecycle/action tests passed (53), site/expedition tests passed (23), and disposable PostgreSQL passed action lifecycle (4) and migrated event-store/site tests (19); changed-file Ruff passed.
- The fresh-account founding journey previously failed because its first response did not pass a simulation date to relationship processing. The response and next scene now use the latest committed simulation date or the unique canonical opening event's stored date, consistent with the founding-situation policy; missing or ambiguous opening provenance fails before Momentum is spent. The full journey and its missing/ambiguous/committed-date cases passed with 31 founding, auth, site, and admin-metrics tests on disposable migrated PostgreSQL; 43 focused unit tests also passed. A later daily-world/founding PostgreSQL run passed 14 tests. No simulation date is inferred from a timestamp.
- Storyteller responses without token usage now log and raise an explicit `StorytellerError` instead of crashing on a missing object or fabricating counts; the existing daily failure fallback remains available. Prompt expressions were checked against the staged AST after inlining a local style variable.
- Frontend typecheck and production build passed on CI's Node 22. Fixed browser fixtures to include canonical simulation dates and source events, corrected the notification Story Issue mock, and gave the sequential guest-route matrix a bounded timeout. CI-mode E2E passed (143 passed, 1 skipped); the notification slice passed (2). The visual gate passed (54) after using the existing Story Issue-enabled validation build; CI now runs that build separately after the normal production build.
- Go/no-go: Sprint 12 is not complete. Obtain explicit feature-freeze approval for the protected candidate changes and resolve the failing gates or obtain owner approval for a documented non-green baseline; review the candidate and rerun the exact CI gates on that candidate. Do not treat this worktree as a green baseline.

- Latest verification supersedes the earlier diagnostic counts above: full Ruff/MyPy, forward-only migration policy, deployment hardening, and both `git diff HEAD --check` and `git diff --cached --check` passed. Backend unit tests: 1,220 passed. All PostgreSQL integration tests on a private disposable PostgreSQL 16 cluster: 93 passed, zero skipped. Fresh upgrade and `alembic check` passed; a populated partial-to-head upgrade from `2026_09_02_0005` preserved seeded data and UTC instants. Frontend typecheck, production build and validation build passed; visual tests 54 passed, notifications 2 passed, and the full browser suite 143 passed / 1 skipped. The one browser skip is not PostgreSQL acceptance evidence.
- Schema-drift investigation initially found 237 operations; no Alembic operations remain on a freshly migrated disposable database. ORM metadata now matches the migrated JSONB and VARCHAR contracts; the added `UTCNaiveDateTime` adapter preserves the application's naive-UTC interface while persisting TIMESTAMPTZ instants. No physical schema migration was applied. Populated partial-to-head and focused replay/rollback/idempotency tests passed. Deployed schema remains unknown.
- **Go/no-go remains blocked:** The 2026-12-02 check `bash scripts/check_feature_freeze.sh HEAD` passed for current HEAD `a7c1097`; the earlier 33-path result is stale for that HEAD range. This does not constitute explicit freeze-owner approval/enforcement for a candidate. Candidate creation authorization, full review of the exact candidate SHA, and rerunning the required gates on that SHA remain outstanding. Do not treat the HEAD check as candidate approval or mark Sprint 12 complete before exact-SHA review and verification.

#### Sprint 12 Schema Contract Record

The following technical semantics match the implementation and the reported fresh/populated PostgreSQL upgrade evidence. They are the proposed frozen contract for candidate review; they do not claim deployment validation or substitute for owner signoff if the release process requires a separate approval.

| Concern | Contract for the candidate | Evidence boundary |
|---|---|---|
| Enums | Persist each domain enum's canonical `.value` in its migrated `VARCHAR` column and convert to/from the domain enum at the ORM boundary. Reject unsupported values explicitly; do not silently map them to a default. | Populated-upgrade evidence reports preservation of enum strings; treaty mastery validation has focused unit/PostgreSQL coverage. |
| JSON | Keep migrated `JSONB` columns mapped as JSONB. Preserve supported JSON values semantically across ORM read/write and migration; JSON object key order is not meaningful. Do not conflate missing fields with `null` unless that field's owning schema explicitly defines them as equivalent. | Populated-upgrade evidence reports JSON value preservation. Any field-specific default/null behavior remains owned by its schema contract. |
| Timezones | Treat application timestamps as UTC instants. Persist them in `TIMESTAMPTZ`; the `UTCNaiveDateTime` adapter preserves the existing naive-UTC application representation. Compare and validate instants, not local wall-clock text. | The populated partial-to-head upgrade reports preserved UTC instants; deployed-database state remains unknown. |

#### Sprint 12 Current Closeout Check (2026-12-02)

- Current revision inspected: `a7c1097`. Before this closeout, the worktree had a pre-existing documentation-only change to `docs/AI_CONTEXT.md`; this closeout also updated this sprint plan. After both edits, `git diff --stat HEAD`, `git diff --check HEAD`, and `git diff --cached --check` pass.
- `bash scripts/check_feature_freeze.sh HEAD` passes for the committed HEAD range. This result is not a review of a candidate containing uncommitted changes and does not record a protected-path exception.
- The full Ruff/MyPy, unit, PostgreSQL, migration, frontend and browser results above are the latest recorded Sprint 12 results; they were not rerun as part of this documentation closeout and should not be represented as newly verified against a candidate SHA.
- Still open: exact candidate scope approval, any required freeze-owner approval/enforcement, authorization to create or designate the candidate SHA, exact-SHA review, and rerunning the required gates on that candidate. Do not create a commit or claim signoff based on this documentation update.
- Fixed the CI LLM import-boundary command: its previous `grep --exclude-dir infrastructure/ai` did not exclude that nested directory and rejected the legitimate storyteller import. The replacement prunes exactly `src/wuxia/infrastructure/ai` and was verified against both permitted and forbidden nested `ai` paths.
- Candidate review found that a foreign-owned public site's source cannot be used directly as a same-sect expedition causal parent. Foreign-origin expeditions now remain pending with an explicit profile-disclosure blocker; same-sect expeditions still resolve and replay. Missing, undated, or future-dated site origins remain pending rather than rolling back the daily run. Canonical submission-date and later site-state eligibility remain unresolved; do not infer them from timestamps or treat this limited review as candidate approval.

**Not in scope:** Blanket lint suppressions, relaxing MyPy/Ruff strictness to manufacture a pass, destructive schema resets on shared data, or unrelated refactors.

### Sprint 13: Deploy and Rehearse Staging

**Goal:** Prove that the actual hosted configuration can run the daily player loop and recover safely before inviting a closed-alpha cohort.
**Timing:** Deferred until after the planned implementation sprints; this does not mark its gates complete.
**Priority / severity:** P0 release gate; staging API was absent in the read-only review preflight. **Owners:** Operations, Backend, Frontend.
**Effort:** Medium-to-large, dependent on approved infrastructure and access.
**Depends on:** Sprint 12; explicit owner approval for any provisioning or paid resources. Missing approval means `blocked`, not permission to create resources.

| Task | Deliverable | Acceptance |
| --- | --- | --- |
| `LC-S13-01` | Approved environment inventory and deployment | Locate or provision only with explicit approval; verify API, worker, database, migration job, secrets, scheduler mode, frontend BFF URL, and feature flags |
| `LC-S13-02` | Fresh-account daily-loop rehearsal | Without manual database edits, exercise registration, onboarding, supported action, multiple simulated days, worker completion, Chronicle persistence, and Chronicle read |
| `LC-S13-03` | Recovery and rollback evidence | Rehearse worker restart, idempotent replay, stale outbox recovery, storyteller failure/fallback, database backup/restore or approved rollback, and flag-off behavior |
| `LC-S13-04` | Threshold and capacity report | Run the approved 50-100-account rehearsal; include raw samples, `chronicle_attempts > 0`, zero simulation failures, zero dead-letter backlog, outbox/latency thresholds, and measured queue-drain capacity. Preserve the finalization lock until measurements justify a separate change |

**Definition of done:** A dated, revision-specific staging report passes every required threshold and documents recovery/rollback. Local mocks, CI, or a zero-attempt metrics window cannot substitute. If infrastructure is still unavailable, report the exact blocker and leave the sprint blocked.

**Execution update (2026-12-02):** Blocked, not signed off. With provider auto-registration disabled, the read-only staging preflight found the resource group but reported the API app unavailable; a direct Azure read returned `ResourceNotFound` for `wuxia-api-staging` in that group. No provisioning or deployment was attempted. On the local worktree, the scheduler-mode/deployment-wiring gate passed (9 tests), and the backend admin authorization unit checks passed (11 tests); these are not deployed or exact-candidate evidence. The report now fails a separate Chronicle activity check on zero attempts while keeping the failure rate `n/a`. Sampling does not create load or verify the declared cohort, queue drain, recovery, or deployment revision. Sprint 12 candidate approval and exact-SHA review, approved infrastructure, and the hosted rehearsal remain outstanding.

**Not in scope:** Unapproved cloud provisioning, production rollout, lock-scope changes without measurements, or treating synthetic throughput as player retention.

### Sprint 14: Prepare Player Value And Defer Alpha Acceptance

**Goal now:** Prepare an understandable, truthful player experience and a reproducible research package without Azure staging or participant sessions.
**Goal at the final gate:** Confirm player understanding independently from operational readiness and make a dated alpha go/no-go decision.
**Priority / severity:** P0 release gate; player and Product/Narrative evidence remain absent. **Owners:** Product/Narrative, UX Research, Frontend, Backend; Operations at the final gate.
**Effort:** Medium engineering/research preparation plus later recruitment and follow-up.
**Depends on:** Product/Narrative review of Sprint 1 semantics for the prepared slice; the authorized Sprint 12 candidate and Sprint 13 staging evidence remain prerequisites for final acceptance, not for all local preparation.

| Task | Implementation/preparation now | Final acceptance after implementation sprints |
| --- | --- | --- |
| `LC-S14-01` | Obtain a signed branch-meaning table and prepare one research protocol: participant eligibility, consent, neutral prompts, scoring denominators, exclusions, missing follow-ups, and pass/rework thresholds. The 5-10-person Phase 1 addendum and 8-12-person Playtest #3 are distinct proposed studies, not interchangeable results. | Product/Narrative approves the actual study protocol and frozen scenario/build before recruitment. |
| `LC-S14-02` | Prepare the existing Today/choice/source flow and paired rollout flags; preserve legacy flag-off behavior, honest pending/error/offline states, authorization and replay safety. Apply focused local checks without claiming a deployed walkthrough. | On the final candidate, exercise both choices, retries, source links, and legacy flag-off behavior with the paired flags in a clean-account walkthrough against disposable PostgreSQL and staging. |
| `LC-S14-03` | Make account recovery honest. Until an authorized reset service exists, remove the misleading submission/success path and say recovery is unavailable; do not fabricate a support channel or a sent email. | Product and security owners decide whether the unsupported state is acceptable for the intended cohort or a real recovery flow is required before release. |
| `LC-S14-04` | Prepare anonymized observation and follow-up templates using the approved protocol; reuse existing telemetry only if suitable and approved. Do not collect credentials or private prose as metrics. | Run moderated sessions and next-day recall; record actual counts, denominators, assisted sessions, exclusions and missing follow-ups. Clicks and clarity self-reports do not prove attachment or retention. |
| `LC-S14-05` | Prepare a final-gate checklist covering the exact candidate, environment, rollback, actual synthetic cohort and completed workload, queue drain, report and raw samples, and separate product/operations decisions. Distinguish metric-date attempts from attempts attributable to the rehearsal. | Complete Sprint 13's hosted rehearsal and recovery proof, then record independent Product and Operations go/no-go decisions and any rework. |
| `LC-S14-UI` | Keep Today -> choice -> committed consequence -> person/source readable on mobile and desktop. Preserve accessible controls, source IDs, and loading, pending, stale, unavailable, error and offline states; do not invent facts or character growth. | Validate the actual enabled and disabled deployed paths and the moderated experience, not a mock-only demo. |

**Preparation exit:** The bounded code and UI changes are locally verified, the semantic decision and research package are ready, and final-gate work is explicitly tracked. This is engineering preparation, not player acceptance or alpha approval.
**Proposed Phase 1 study targets:** The [Phase 1 follow-up protocol](people-before-sect-playtest-protocol.md#living-chronicle-phase-1-follow-up-addendum) proposes 5-10 participants, at least 80% recognizing the affected person and supported change within 60 seconds, 80% explaining choice and consequence, and 70% of eligible follow-ups recalling a person and specific encounter. These are targets awaiting protocol approval and actual results, not retention evidence.
**Final definition of done:** Product/Narrative signs the branch meanings; the approved protocol results meet or explicitly fail the declared gates; reviewed candidate and staging evidence are current; and a dated go/no-go records limitations and the next permitted release. Small usability studies do not establish retention or monetization.
**Not in scope:** Azure deployment or hosted/participant testing during preparation, fictional status-window attributes, revenue experiments, or public rollout before the final gates.

**Implementation update (2026-12-02):** The unsupported forgot-password form was replaced with an explicit unavailable state; the page no longer collects an email or claims a reset was sent. Frontend typecheck and the focused Playwright regression test pass; browser review at 390x844 and 1440x900 showed the message and sign-in link without overflow or hidden form controls. Existing paired-flag automated coverage and the research protocol remain preparation assets; product semantic approval, the flag-enabled clean-account walkthrough, participant sessions, and every hosted release gate remain deferred. This is partial local preparation only, not Sprint 14 acceptance.

### Sprint 15: Make the Character Dossier Human-First

**Goal:** Help a player recognize who a sect member is, understand the latest supported change visible in the available record, and reach its canonical source without presenting a spreadsheet or inventing a biography.
**Priority / value:** A/B; a bounded identity and continuity slice on the existing `/agents/{agent_id}` route.
**Depends on:** Existing owner-scoped agent, recent sect-event, memory, and relationship reads. No schema or event producer is introduced.
**Status:** Engineering complete locally; player acceptance, Azure staging, and release validation remain open.

| Task | Implementation | Acceptance |
| --- | --- | --- |
| `LC-S15-01` | Keep authored profile details, current role/stage, participant-linked event facts, memories, and relationship changes distinct | Every displayed fact has an existing owning read; no AI prose, cultivation rank, loyalty, affinity, or UI state creates identity progression |
| `LC-S15-02` | Sort participant-linked events by canonical simulation date, stream version, and stable event ID; select the newest as a “Recent Recorded Moment” | Never call the newest returned event a milestone; show the recorded participation role, simulation date, and source event link when available |
| `LC-S15-03` | Reorder the existing profile around person and recorded stakes, recent event/context, then relationships, memories, and history | The interface does not call an event an active thread or claim that the bounded recent feed is a person's complete history |
| `LC-S15-04` | Distinguish loading, stale, failed, offline, empty, and missing-roster states for profile reads | Failed or unavailable reads never become “no history,” “no bond,” or a definitive not-found claim; retry is offered when online |
| `LC-S15-UI` | Preserve responsive semantic hierarchy, visible source links, keyboard access, and mobile touch targets | Validate the 390×844 mobile and desktop presentation locally; hosted and participant acceptance remain at the final gate |

**Boundaries:** No seven-attribute values or growth, achievements, milestones, specializations, reputation, legacy, cultivation percentage, or gameplay effects. The event endpoint supplies a bounded recent sect feed (50 by default); this sprint labels that limitation rather than adding a broad event-history API. Memories and relationships stay backed by their current canonical reads. Active per-character Story Chain state remains unavailable and is not inferred from the latest event.

**Focused verification:** Add regression coverage for out-of-order participant events, canonical same-date tie-breaking, participation-role attribution, and absent event context. Run the existing focused profile view-model Playwright tests and frontend typecheck. Review mobile and desktop rendering where the local browser harness permits. These engineering checks do not replace participant research or Azure/release gates.

**Not in scope:** New backend schemas or migrations, event producers, progression rules, generated character biographies, new narrative AI calls, a parallel status dashboard, and Azure or participant testing during implementation.

**Exit:** Engineering checks pass and dossier claims are source-bounded. Record `engineering complete` separately from player acceptance; proceed to the next approved implementation slice without closing Sprint 12-14 release gates.

**Implementation update (2026-12-03):** The profile now selects and orders participant-linked events by canonical chronology, presents the newest returned event as a recent recorded moment (with role/date/source), and labels the event feed as bounded rather than lifetime history. It no longer presents that event as a milestone or active thread. Profile loading, failure, stale, offline, empty, and missing-roster states are distinguished. Follow-up review added semantic page headings to loading/error states and stale wording when a cached player record has no sect. Five focused profile view-model/route tests and frontend typecheck pass; browser layout checks at 390×844 and 1440×900 show no horizontal overflow. No API, schema, migration, attribute producer, or growth rule changed. Sprint 15 is engineering complete only; player research and Sprint 12-14 release gates remain open.

### Sprint 16: Introduce One Sourced Character Attribute

**Goal:** Give a player one bounded, understandable record of learning without inventing a starting score or changing simulation outcomes.
**Priority / value:** B; a local implementation slice on the existing character dossier.
**Depends on:** The Sprint 15 owner-scoped dossier and the existing scheduled-research lifecycle's explicit actor, canonical event, and participant provenance.
**Status:** Local implementation and focused checks are complete. PostgreSQL migration, rollback, replay, and owner-isolation verification remain open until an integration database is available. Player acceptance, Azure staging, and release validation remain deferred.

| Task | Implementation | Acceptance |
| --- | --- | --- |
| `LC-S16-01` | Define only Wisdom, with integer bounds 0-100 and a versioned diminishing gain rule | Boundary values, cap, and invalid inputs are deterministic; no other attributes or assumed baseline are exposed |
| `LC-S16-02` | Award only after resolved, explicitly assigned scheduled research whose canonical same-sect `DISCOVERY` event records the actor as `INITIATOR` | Event, ledger, and current-value projection share the existing worker transaction; replay cannot duplicate a source action's award |
| `LC-S16-03` | Add an owner-scoped read returning `not_started`/null before the first award, bounded source-linked history, and private no-store headers | Owner denial precedes data reads; current state and ledger are read from one database snapshot; inconsistent persisted projections fail explicitly |
| `LC-S16-04` | Add the Wisdom panel to the existing dossier with honest loading, error, offline, empty, cap, and source-event states | UI never turns absent data into zero, claims an unsourced cause, or changes gameplay; private development data remains outside service-worker caches |
| `LC-S16-05` | Add PostgreSQL integration coverage for worker rollback/retry, idempotent replay, migration-backed persistence, and owner-only API reads | A real PostgreSQL run proves transaction rollback, one source action/award, source-event attribution, and cross-owner denial before final acceptance |

**Boundaries:** No AI-authored progression, novelty/difficulty claims, achievements, skills, cultivation, Momentum, economy, action outcome, or additional tracked attributes. The research subject and difficulty are not persisted, so all qualifying assigned research remains one task class.
**Focused verification:** Domain/application/API tests; worker lifecycle integration; frontend typecheck and dossier/browser regressions; offline migration rendering. PostgreSQL integration must run against the approved disposable database before engineering acceptance is recorded. Do not substitute offline DDL rendering or mocked sessions for that proof.
**Implementation update (2026-12-03):** The versioned rule, provenance ledger/projection, worker hook, owner-scoped API, dossier panel, and PostgreSQL rollback/replay/ownership test are implemented. Focused backend tests, 11 profile/story-thread E2E tests, frontend typecheck, and offline Alembic rendering passed. `POSTGRES_INTEGRATION_URL` was unset, so the PostgreSQL test and live migration were not run; Sprint 16 remains pending that proof. No Azure staging or player acceptance was performed.

### Sprint 17: Preserve the Focus of Assigned Research

**Goal:** Let a player see the explicitly selected focus of a completed assigned research action alongside its Wisdom source, without implying that the focus changed the result or the amount learned.
**Priority / value:** B; a proposed local vertical slice on the existing Daily Decisions and character dossier surfaces.
**Entry:** Sprint 16's local implementation is the starting point, not an accepted baseline: its PostgreSQL migration, rollback, replay, and owner-isolation proof remains open. Product/Narrative must approve a small closed vocabulary and its meanings before a selector is enabled. If approval or canonical provenance is unavailable, stop or re-scope rather than invent a topic.
**Status:** Local implementation complete behind default-off paired flags; Product/Narrative vocabulary approval, approved-disposable-PostgreSQL proof, Azure deployment, hosted testing, and participant acceptance remain outstanding.

#### Verified Starting Point

- `SectActionService.execute_action` hashes normalized request fields and saves the serialized result in `sect_action_idempotency.response_payload`. The existing hash does **not** contain a focus field. `complete_due` builds the resolution event from that payload, then the worker records Wisdom in the same lifecycle transaction.
- Wisdom history already references the source action and event. Its owner-scoped endpoint reads projection and bounded growth history in one SQL statement; neither the request nor the event currently records a research focus.
- The decision sheet keeps its retry key and actor in component state, and closing it clears the key. A lost response is not proof of failure. The Wisdom ledger records positive awards only: unassigned research and research at the cap do not create a Wisdom history entry.

#### Contract And Scope

- Introduce one optional stable focus code, chosen explicitly for a research action. Product approves neutral labels and meanings; labels describe the player's intention, not a discovery, expertise, difficulty, novelty, or benefit. No free text, inferred focus, or culture-specific rules. Codes remain interpretable after a label changes; retired codes remain readable.
- Focus is optional independently of actor assignment. An unassigned focused action can preserve its topic in its event but cannot award Wisdom. At the Wisdom cap, the event can record focus but no new Wisdom ledger entry exists. The dossier shows focus only on returned positive-growth entries; it is not a complete research history.
- Omitted and explicit `null` mean no focus and are equivalent to legacy requests. Reject an unknown code or a non-null focus on a non-research action before spending Momentum. No backfill: absent legacy fields mean unknown, not a guessed topic.
- Focus cannot affect Wisdom eligibility or formula, cost, duration, research outcome, sect evidence scoring, relationships, memories, or AI narration. Actor, action, and canonical event ownership/participant checks remain authoritative. Tests must compare otherwise identical focused and unfocused actions for these invariants.

#### Implementation Sequence

| Task | Owning surfaces and approach | Acceptance |
| --- | --- | --- |
| `LC-S17-01` | Product/Narrative approves vocabulary and player-facing copy. Simulation/Backend records that focus is declarative context only. | A short approved code/label/meaning table exists; no implied causal or cultural distinctions. Without approval, the feature remains unavailable. |
| `LC-S17-02` | Extend `SectActionRequest`, `SectActionService.execute_action`, its normalized hash, and result serialization. Store the code with the existing durable action payload unless inspection shows it cannot meet the contract. | Omitted/null focus uses the **exact pre-Sprint-17 hash**, preserving retries of already committed requests. A non-null focus participates in the hash: identical retries return the same action, changed/removed focus conflicts, and invalid input cannot spend Momentum. Existing callers with no focus are unchanged. |
| `LC-S17-03` | In `SQLAlchemySectActionIdempotencyRepository.complete_due`, copy the validated stored focus to a named structured field on the canonical resolution event; use the existing lifecycle transaction. Verify the action/event match before recording or reading focused provenance. | Action and event agree on the exact recognized code, including retired codes; a present malformed, unrecognized, missing-on-one-side, or mismatched code is an explicit integrity failure, not silently shown as unknown. Worker-time failure rolls back resolution and award; read-time failure is reported without changing history. Both fields absent means legacy unknown. Preserve existing replay, event, participant, and Wisdom behavior. |
| `LC-S17-04` | Extend the existing bounded development read by joining its growth source action and event in the **same statement**, checking their focus agreement. Return an additive nullable focus code on each growth item and update Python and frontend runtime schemas/types. | Owner authorization still precedes the read; `private, no-store`, single-snapshot state/history consistency, source links, 10-item limit, and truncation remain intact. Missing/corrupt referenced source or mismatch fails explicitly; no per-row queries or defaulted invented focus. No redundant ledger column or migration unless needed after tracing actual persistence. |
| `LC-S17-05` | Provide a default-off server submission gate and matching frontend availability control. Deploy compatible readers and workers before enabling focused submissions; never make worker processing depend on the submission gate. | Old clients and flag-off unfocused requests continue normally. A disabled server rejects **new** non-null focus requests before spending, including direct API calls, but permits an exact replay of a previously committed focused request; the UI hides the selector when unavailable. Never enable while an old worker could consume focused actions. Rollback disables new focused submissions first and keeps compatible workers until all committed focused actions resolve; no destructive migration or data reset. |
| `LC-S17-UI` | Add an optional labelled selector to the research decision sheet and a source-linked declared-focus label to the existing Wisdom history. Update the typed API client and Zod schemas. | Pending receipt is not a completed outcome; unselected, legacy, unassigned, capped, loading, error, offline, and stale states remain truthful. Do not claim that a focus produced a discovery or that a Wisdom record always follows. Check keyboard, touch targets, 390x844 and desktop layout. |
| `LC-S17-06` | Make focused submission retries preserve the exact actor, focus, and idempotency key after an uncertain result. Preserve the attempt across sheet closure and same-tab reload with minimal player/sect-scoped session state; clear it on confirmed submission receipt, definite rejection, logout, or identity change. | A timeout or disconnect says the result is unknown, never that no Momentum was spent. Reopening/reloading offers retry of the same payload and key, not an automatic new submission; after a definite rejection a new attempt may be edited. Session state contains no credentials, is not service-worker cached, and cannot be reused by another player. Cross-tab or independent new-key duplication is not claimed to be prevented. |
| `LC-S17-07` | Add focused automated and disposable-PostgreSQL coverage; update the character-development contract and operational rollout guidance if a gate is introduced. | The verification matrix below passes, or unrun checks are explicitly recorded as blockers. Do not claim engineering acceptance based on a skipped database suite. |

#### Verification And Exit

1. **Compatibility and validation:** Exercise old-hash replay for an action committed before the change; omitted versus null; valid focus; invalid/non-research focus; same-key identical retry; changed/removed focus conflict; and no extra Momentum spend. Include concurrent same-key submissions on real PostgreSQL.
2. **Lifecycle and integrity:** For assigned and unassigned research, prove action-to-event focus agreement, unchanged eligibility and outcomes, no award at cap, injected rollback and retry, and replay with exactly one event/eligible award. Test missing/mismatched/malformed source data as explicit failure; legacy rows without focus stay unknown.
3. **Read and UI:** Test owner versus non-owner, one-snapshot reads, bounded history, legacy nulls, source links, unassigned/cap states, and no service-worker caching. Test a lost committed response, close/reopen, same-tab reload, identity switch, and retry with the original payload/key; run frontend typecheck and targeted decision/dossier browser tests.
4. **Database and rollout:** Run Sprint 16 and Sprint 17 integration tests via repo `.venv` against an **approved disposable PostgreSQL** database; test the actual forward migration chain separately from ORM `create_all`. Never use the truncating integration fixtures on shared data. Render offline DDL only as supplemental evidence. Verify gate-off rejection of new requests and exact replay of already committed focused requests, plus mixed-version enable/rollback procedures, before any later deployment.

**Agent / Relationship / Memory / Event:** Only the selected actor's existing Wisdom ledger may change under Sprint 16's unchanged rule; no relationship or memory changes are introduced. A scheduled research event gains only the declared-focus field.
**Boundaries:** No extra attributes, skills, mastery, award types, cultivation, Momentum changes, action outcome changes, or AI-generated subject inference. No broad research-history API or speculative migration. Focus vocabulary approval, local engineering checks, real PostgreSQL proof, player acceptance, and release approval are separate decisions.
**Exit:** Record the candidate, approved vocabulary, focused test results, and remaining blockers. Local work can proceed with PostgreSQL unavailable, but both Sprint 16 and Sprint 17 remain pending their database acceptance. Azure staging, hosted rehearsal, and player validation stay deferred to the final gates after implementation sprints.

**Implementation update (2026-12-03):** The optional focus code now flows through the default-off server gate, request hash and durable action response, scheduled resolution event, and owner-scoped Wisdom history; the dossier and Daily Decisions surfaces show only returned focus data. Same-tab retry state preserves the exact actor, focus, and idempotency key across close/reload. The storyteller prompt excludes declared focus; action idempotency serializes by player before sect locking and rechecks after the sect lock. Focused backend checks (53 passed), Ruff, frontend typecheck, and feature-off/on browser checks pass. PostgreSQL coverage for same-sect and cross-sect concurrent idempotency plus action-to-event/API provenance is present, but the integration tests remain unverified because `POSTGRES_INTEGRATION_URL` is unset. The vocabulary is still draft and both feature gates remain off. No Azure staging, hosted rehearsal, or player acceptance was performed.

### Sprint 18: Close Character Development Acceptance Gates

**Goal:** Close the engineering evidence gaps in the Sprint 16 Wisdom pilot and Sprint 17 declared-focus slice, and record separate product and release decisions before making focus available or adding character-progression scope.
**Priority / value:** A for risk reduction and release clarity; no new player-facing mechanic is proposed.
**Entry:** Sprint 16 and 17 implementation and candidate-bound engineering verification are complete. Owner candidate freeze/review, Product/Narrative vocabulary decision, real participant evidence, and authorized staging/release decisions remain outstanding; the narrative-budget defect and migration/replay test gaps have been fixed and verified.
**Status:** Engineering verification passed on local immutable review candidate `60cd4987aafa7e80f3e9a8ab6852423050b3d9e0`. Sprint 18 is not accepted pending owner freeze/review and external Product/Narrative and player decisions. Both research-focus gates remain off.

#### Verified Starting Point (Historical Pre-Implementation Baseline)

- Sprint 16 introduced deterministic Wisdom growth from completed assigned research, a provenance ledger, worker materialization, and an owner-scoped dossier read.
- Sprint 17 added optional declared focus, default-off server/frontend gates, action/event provenance checks, a same-tab retry record, storyteller prompt exclusion, and player-scoped idempotency serialization.
- A read-only synthetic probe found that focus still affects chronicle selection: at a 200-character fact budget, otherwise identical unfocused and focused inputs selected synthetic events `[1, 2]` and `[1]`, respectively. `_fit_budget` counts `_fact_line` context-key lengths before the storyteller filters focus. Prompt exclusion alone does not satisfy focus-neutral narration.
- The backend development read sets `private, no-store`, but the [frontend BFF](../../frontend/app/api/backend/%5B...path%5D/route.ts) constructs its response with only the backend content type. The browser-visible privacy header is not yet proven.
- Existing PostgreSQL cases use `asyncio.gather` without proving lock overlap; the worker provenance case seeds an action directly. Existing browser checks mock the retry and legacy dossier responses. These are useful checks, not proof of contention, HTTP submission-to-worker provenance, or a committed response lost in transit.
- Focused local tests passed, but PostgreSQL integration was skipped because `POSTGRES_INTEGRATION_URL` was unset. Product/Narrative has not approved the draft focus vocabulary.

#### Contract And Scope

- This is a validation-first sprint with narrow fixes for demonstrated acceptance defects, not a feature-expansion sprint. Do not add attributes, focus codes, Wisdom sources, mechanics, or player-facing progression claims. A necessary schema correction requires a separately reviewed forward-only corrective migration; do not speculate or rewrite applied history.
- Preserve the Wisdom formula and eligibility. Focus is declared context only: it must not change cost, timing, outcome, evidence scoring, relationships, memories, chronicle fact selection, or AI narration. Persisted focus remains available for source validation and the owner-scoped dossier.
- `RESEARCH_FOCUS_ENABLED` and `NEXT_PUBLIC_RESEARCH_FOCUS_ENABLED` gate **focus**, not the existing Wisdom pilot. Both default off and stay off until technical and Product/Narrative prerequisites are met; Wisdom has its own acceptance decision.
- Use only an explicitly approved, isolated disposable PostgreSQL database for migration and destructive integration fixtures. ORM `create_all`, SQLite, offline DDL, mocks, or a skipped suite do not substitute for migration-chain and runtime proof.

#### Implementation Sequence

| Task | Owning surfaces and approach | Acceptance |
| --- | --- | --- |
| `LC-S18-00` | Establish database, fixture, credential, port, and build-output isolation using the preflight below. | Explicit owner approval covers the exact disposable target and destructive operations; both database consumers are independently verified against it. Otherwise no migration, fixture, or database write runs. Browser runs require their own port and output isolation. |
| `LC-S18-01` | Prove the real Alembic chain from an empty approved database through pre-Wisdom revision `2026_11_10_0053` and then head, with a synthetic legacy action seeded before the final upgrade. Inspect the migration-defined development schema and exercise its guards. | Before truncating test data, verify the expected Alembic revision and required tables. Run the acceptance cases through a dedicated migration-required fixture that checks schema presence and never calls `create_all`; unrelated fixtures remain unchanged. A repeated `upgrade head` confirms the recorded revision, not that migration DDL itself was rerun. |
| `LC-S18-02` | Verify legacy and focused request identity, gate behavior, and deliberately overlapped same-player idempotency transactions on PostgreSQL. | Legacy replay preserves the old hash and does not spend again. Same-key identical requests yield two 201 receipts and one action/spend; different payloads, including different sects, yield one 201 and one 409, with only the winning sect charged. No unhandled integrity error or duplicate effect. |
| `LC-S18-03` | Extend worker coverage to submit through the real HTTP API, then resolve and read the resulting source. Exercise assigned, unassigned, capped, rollback, replay, and invalid-provenance cases. | The resolution transition, same-sect event, initiator, and eligible Wisdom projection are atomic and source-linked; the earlier committed action survives a resolution rollback. Replay cannot duplicate an event or award. Unassigned and capped research create no growth entry. Focus never changes eligibility or amount. |
| `LC-S18-04` | Validate the owner-scoped development read and the actual same-origin BFF response, including bounded history, source consistency, no-store headers, and offline privacy. Fix the BFF narrowly if it fails to preserve the required header. | Authorization precedes the read; a single-snapshot response contains at most 10 source-linked changes and the correct truncation state. Legacy focus is unknown; inconsistent sources fail explicitly. Browser-visible successful development responses contain both `private` and `no-store` cache directives; private development reads are not service-worker cached. |
| `LC-S18-05` | Obtain and record a Product/Narrative decision for each existing focus code, label, and meaning; document the compatible-worker enablement and rollback order. | Approved, rejected, or deferred vocabulary is recorded without inventing approval. No new focused submissions are enabled without approval and the technical gate; rejected/deferred labels remain unavailable. |
| `LC-S18-06` | Correct focus-neutral fact budgeting in the [chronicle pipeline](../../src/wuxia/application/chronicle_pipeline.py), without changing stored events or other context semantics; add boundary and full-pipeline regressions. | Otherwise identical focused/unfocused facts produce the same selected event IDs and order, provider eligibility, and deterministic narrative/prompt facts. The 200-character reproduction and below/equal/above-boundary cases pass, including the single-event fallback and default budget. |
| `LC-S18-UI` | Validate the existing decisions and Wisdom surfaces in mocked browser tests and in an isolated real browser/BFF/API/worker flow. Make only fixes needed for the documented contracts. | Verify flag-off/on, source links, legacy, error, offline, account-switch, retry, keyboard, touch, 390x844, and desktop states. A real committed response lost before reaching the browser is retried with the identical actor, focus, and idempotency key and creates no duplicate spend or award. |
| `LC-S18-07` | Record candidate identity, safe preflight, exact commands, results, skips, remaining blockers, and product decision. | Engineering acceptance, vocabulary/player acceptance, and deployment are separate decisions. Missing database, real-browser, or narrative proof blocks engineering acceptance; missing vocabulary approval blocks focus availability, not a truthful engineering result. |

**Dependencies:** The database-approval portion of `LC-S18-00` gates database access and destructive fixtures; its separate process/port checklist gates browser execution. Unit checks and test preparation can proceed without either prerequisite, while mocked browser tests require only process isolation. `LC-S18-01` gates PostgreSQL acceptance in `LC-S18-02` through `LC-S18-04` and the real portion of `LC-S18-UI`. `LC-S18-05` (product decision) and `LC-S18-06` (chronicle neutrality fix) can proceed independently. `LC-S18-07` records the outcome after all work; unavailable prerequisites are blockers, never passes.

**Execution order and stop conditions:**

1. Complete local, non-destructive work first: `LC-S18-06`, unit regressions, mocked UI test preparation, and the Product/Narrative decision. Run mocked browser checks only after their separate process/port isolation is verified. If the chronicle boundary regression fails, fix the event-selection producer before proceeding; do not compensate by stripping focus from persisted events or changing canonical source data.
2. Do not start migration or destructive PostgreSQL tests until `LC-S18-00` is documented as passed. If database ownership, isolation, URL identity, or approval is uncertain, stop database work and retain those tasks as blocked; local unit and mocked tests may continue.
3. On the approved database, establish migration state and test the legacy replay before any truncating fixture. If migration upgrade, schema inspection, or the strict fixture fails, stop the PostgreSQL matrix; do not run `create_all`, stamp, downgrade, or reset to work around it. Record the exact revision and sanitized failure, then prepare a reviewed forward-only correction if required.
4. Run real browser/API/worker proof only after its dedicated-process and port isolation is verified. Any test that could reuse or stop an unrelated process is a stop condition. Never infer backend privacy or committed-mutation retry behavior from mocks.
5. Close the engineering decision only on one candidate containing all required code and tests. Record product approval, player acceptance, and deployment independently; no outcome in this sprint authorizes rollout.

#### Shared-Environment Preflight

1. Obtain owner approval for a **dedicated disposable** database, with no other workload, and explicit permission for migrations, schema creation, and the tests' `TRUNCATE ... CASCADE` operations. Do not treat localhost, a database name, a container, or existing environment variables as evidence of disposal permission. Never reset shared volumes, stop another user's process, or drop a database.
2. Set both `DATABASE_URL` (Alembic) and `POSTGRES_INTEGRATION_URL` (tests) explicitly, plus `POSTGRES_INTEGRATION_EXPECTED_DATABASE` and `POSTGRES_INTEGRATION_EXPECTED_SCHEMA`. Set `POSTGRES_INTEGRATION_DESTRUCTIVE_APPROVAL=approved` only after the owner has approved that exact disposable target and cleanup. The migration-required fixture compares the URL targets, verifies the expected database/schema, Alembic head `2026_12_03_0054`, and required tables before yielding a connection; it never creates schema. Through separate read-only connections, independently verify both URLs reach the approved target; use an owner-provisioned unique sentinel if endpoint aliases make identity ambiguous. Stop if any value is missing or the same approved target cannot be established. Do not print URLs, credentials, or tokens; disable shell tracing, protect raw logs, and redact errors before recording evidence.
3. Inspect the selected tests' fixture dependency graph before execution. [The shared test engine](../../tests/conftest.py) has a hardcoded localhost URL and calls `drop_all`; do not invoke it on an unapproved target. The Sprint 18 sect-action and auth integration fixtures both require the dedicated migration-required fixture described in `LC-S18-01`, validate `alembic_version` and required tables without issuing DDL, and perform `TRUNCATE ... CASCADE` cleanup. Run them only against the approved disposable target. Do not run [the PostgreSQL gate script](../../scripts/postgres_integration_gate.sh) in this shared environment: it can remove Compose volumes, drop a database, and print its URL.
4. Use synthetic accounts and facts only, local test credentials, and no external AI calls. For browser runs use an isolated worktree or a unique `NEXT_DIST_DIR`, plus verified unused frontend and backend ports. Playwright currently reuses an existing server outside CI and hardcodes its backend port; adjust the test harness to target only the test-owned backend, and never reuse or stop another user's server. Clean up only resources explicitly owned and approved for the test.

#### Verification Matrix

1. **Migration:** Starting with the approved empty database, run the real upgrade to `2026_11_10_0053`, seed a synthetic pre-Sprint-17 no-focus action using the fixed old hash and matching fields in the [compatibility test](../../tests/unit/application/test_research_focus_contract.py), and upgrade to head. Inspect the PostgreSQL catalog against [migration 0054](../../alembic/versions/2026_12_03_0054_agent_development.py), including unique source, value checks, indexes, defaults, and source foreign keys; exercise the guards. Verify the legacy row survives and replays after upgrade **before** any truncating fixture runs. Run `upgrade head` again and check the revision and schema are unchanged. Never use stamp, downgrade, or ORM creation as migration proof.
2. **Identity and contention:** Test omitted versus null focus, the original hash, valid codes, unknown code (422), focus on a non-research action (400), changed/removed focus (409), and unchanged Momentum for rejected requests. With the server gate off, new focused requests fail before spend while an exact previously committed focused retry succeeds. Test same-sect identical requests, same-sect changed focus, and cross-sect requests with the same focus independently. Use separate sessions plus synchronization around the actual player-row lock; observe the second connection blocked by the first, for example via `pg_blocking_pids`, with a bounded timeout and cleanup in `finally`. Assert persisted action count and each sect's balance, not just HTTP status. Compare identical receipts before resolution; after resolution assert the same action/source identity rather than assuming an immutable response body.
3. **Worker and provenance:** Starting with a real authenticated HTTP submission, process the scheduled action in the real worker transaction and read its owner-scoped development history. Advance a test-only worker clock to the committed `expected_return_at` rather than waiting for the normal duration or rewriting the action. Compare otherwise identical focused/unfocused assigned actions for event type, actor, cost, duration, and Wisdom delta; test unassigned, at-cap, and foreign-actor rejection. Inject a failure after resolution has begun: the already committed action and spend remain, but its resolution status, event, participant, growth ledger, and projection changes roll back. Retry and replay must leave exactly one event and one eligible award. Treat absent/null legacy focus as unknown; malformed values, a non-null focus missing from the other source, and differing codes fail explicitly. Respect foreign keys: prove their deletion guards on PostgreSQL and use focused unit stubs for impossible missing-source states rather than disabling constraints.
4. **Read and privacy:** Test owner, unauthenticated, and non-owner requests; validate `not_started`, positive history, cap, 10-item limit, truncation, canonical IDs, and one-statement state/history consistency without per-row queries. Check backend and actual BFF network headers, including relevant error paths; verify no private development response enters Cache Storage. Account-switch and offline checks cover this development data and retry state only, not a claim that every existing PWA cache is account-partitioned.
5. **Narrative neutrality:** Reproduce the 200-character difference with identical event IDs and facts except the focus field. Test omitted/null and recognized focus codes immediately below, at, and above budget boundaries, default budget, and oversized-single-event fallback. Assert selected IDs/order, priority/provider eligibility, and resulting factual prompt or deterministic output match; no provider call or gameplay mutation is needed. Retain all other context behavior and canonical stored focus.
6. **Browser/API proof:** Keep current mocked tests as UI evidence and add the missing focused dossier and error/offline/identity cases. Separately run a real local browser through its isolated BFF and PostgreSQL-backed API: forward the first submission, verify the server committed it, then abort delivery to the browser. Close/reopen and reload the same tab, retry the same actor/focus/key, and assert one action and one Momentum spend. Resolve it through the real worker with the test-only clock and confirm the owner sees the linked focus and Wisdom source; a different account must not inherit the retry or private development data. Check flag-off/on and 390x844 plus desktop layouts. A mocked 500 is not this proof.

#### Verification And Exit

1. On the candidate, run focused backend tests including:
   `.venv/bin/pytest tests/unit/domain/test_character_development.py tests/unit/domain/test_momentum_economy.py tests/unit/application/test_research_focus_contract.py tests/unit/application/test_agent_development_service.py tests/unit/application/test_scheduled_action_evidence.py tests/unit/application/test_worker_plane.py tests/unit/application/test_chronicle_pipeline.py tests/unit/api/test_agent_development_api.py tests/unit/api/test_sect_actions_idempotency_api.py tests/unit/infrastructure/test_storyteller.py -q`
   Run Ruff on changed Python files and include the new regressions in these owning suites.
2. **Only after the preflight:** run `.venv/bin/python -m alembic upgrade 2026_11_10_0053`, seed the synthetic legacy action, then `.venv/bin/python -m alembic upgrade head`, inspect the schema, and repeat the head upgrade. With the no-`create_all` acceptance fixture in place, run `.venv/bin/pytest tests/integration/test_sect_action_idempotency_postgres.py::test_sect_action_idempotency_persists_and_replays_with_real_db_session tests/integration/test_auth_abuse_postgres.py::test_assigned_research_growth_is_transactional_replay_safe_and_owner_scoped -q` plus the new targeted migration, concurrency, HTTP-to-worker, and privacy cases. Report every failure or skip.
3. In the isolated frontend worktree or with a unique `NEXT_DIST_DIR`, run `npm run typecheck` and `npm run build:validation`; build and test each frontend focus-flag configuration separately, and exercise server-flag off/on and mismatched configurations on test-owned processes. Run the existing targeted checks with `CI=1`, a verified unused `PLAYWRIGHT_PORT`, and `NEXT_PUBLIC_RESEARCH_FOCUS_ENABLED` set to `false` and then `true`: `npm run test:e2e -- tests/e2e/smoke.spec.ts tests/e2e/routes.spec.ts --project=chromium --workers=1 --grep 'research actor selection survives retry|agent dossier shows Wisdom growth'`. Separately exercise BFF cache-header forwarding with `CI=1 PLAYWRIGHT_PORT=<verified-unused-port> NEXT_DIST_DIR=<unique-relative-dir> npm run test:e2e -- --project=chromium --workers=1 tests/e2e/admin-authorization.spec.ts --grep "BFF preserves private no-store headers"`. That test uses a stub backend and proves the real Next BFF response behavior, not PostgreSQL or deployed privacy. Include newly added mocked and real-flow cases explicitly; existing selectors alone are not the complete gate.
4. Record the candidate revision or dirty-tree fingerprint including required untracked source files, commands, test counts, migration revision, evidence type, blockers, and decisions without credentials or real player data. Do not deploy or enable flags in a shared/live environment as part of this sprint; flag-on checks are limited to isolated test processes. For a later approved rollout, first deploy compatible readers/workers with both focus flags off; after technical and product approval enable the server gate, then the frontend build flag. Rollback disables new server submissions first, then the frontend selector, while compatible workers continue resolving already committed actions. Verify these transitions locally; Azure staging, operational rehearsal, and player acceptance remain separate gates.

**Exit:** Engineering acceptance requires the narrative fix, real migration and PostgreSQL matrix, browser/BFF proof, and focused checks to pass on the same candidate. A missing disposable database or failed/skipped proof is a blocker. Product/Narrative approval, player acceptance, and any deployment are recorded separately; focus remains off without its approvals.

**Implementation update (2026-12-03):** The chronicle fact-budget calculation now excludes only the `research_focus` context key, retaining it in persisted action/event provenance while preventing it from changing selected event IDs, order, or storyteller eligibility. A boundary regression covers below/at/above the combined budget, the reported 200-character reproduction, and the default budget. The BFF now forwards backend `Cache-Control`; a Next.js BFF test with a stub backend proves `private, no-store` survives on success and failure. Verification: 115 targeted backend unit tests passed, Ruff passed, frontend typecheck passed, the isolated BFF Playwright case passed (1 test), the offline-cache regression passed (1 test), mocked research/dossier tests passed with the frontend focus flag both off and on (2 tests each), and account-switch retry cleanup plus the development-read error state passed (2 tests). These browser tests use stubbed API responses; transient backend-unavailable logs during mocked runs do not constitute backend proof. No PostgreSQL test or migration ran because no approved disposable database target was supplied. Migration/fixture proof, deterministic concurrent PostgreSQL tests, full HTTP-submit-to-worker and committed-response-loss flow remain outstanding. The draft vocabulary is not approved; focus gates remain off. No deployment or player acceptance is claimed.

**Review follow-up (2026-12-03):** Research submissions now persist their actor, nullable focus, and idempotency key independent of the focus flag. The mocked browser retry case covers close/reload and identical-key retry with the frontend flag both off and on; both isolated runs passed, but the backend on port `18000` was unavailable, so these remain browser-state tests only. PostgreSQL fixtures for action idempotency and worker provenance require explicit disposable-target approval, matching Alembic/test URL targets, expected database/schema, and migration head `2026_12_03_0054`; they issue no schema-creation DDL. The idempotency test holds the first player lock and checks `pg_blocking_pids`; its identity matrix now isolates same-sect changed-focus conflicts and cross-sect requests with identical focus. The worker matrix now includes unassigned research, capped Wisdom, foreign-actor rejection, and inconsistent action/event focus provenance. These PostgreSQL tests were not run because no approved target was supplied. This fixture validates a migrated head, not the full empty-database-to-head migration chain. Real browser response-loss, migration-chain, Product/Narrative, player, staging, and candidate acceptance remain open; focus gates stay off.

**Earlier candidate snapshot (2026-12-03; superseded by the real-browser harness additions):** The locally verified source snapshot was based on commit `a7c10979d8d773b1a04b738f6606147952a2f853`, with SHA-256 `d05eee9971bc2fd902a7552cd3fd09e5e02f4fd6adb0c3e6d496802d7701d8fa`. The fingerprint covered the binary diff from that base for all tracked paths except this sprint-plan file, plus the paths and contents of all 13 untracked, non-ignored files. On that snapshot, the 115 focused backend tests, Ruff, and frontend typecheck passed; 14 PostgreSQL tests collected but were not executed. Regenerate the candidate fingerprint after verifying the new test harness. This fingerprint identifies a historical dirty source snapshot, not an immutable commit or acceptance result.

**Real committed-response-loss test preparation (2026-12-03):** [The opt-in pytest harness](../../tests/integration/test_auth_abuse_postgres.py) now starts a real API on a reserved loopback socket, uses the migration-required PostgreSQL fixture and existing destructive cleanup, and launches [the separate Playwright suite](../../frontend/tests/real/research-response-loss.spec.ts) through [its dedicated configuration](../../frontend/playwright.research-real.config.ts). Next runs in a temporary frontend copy with shared installed dependencies, separate build output, no server reuse, no demo responses, and no recording of auth-bearing browser traces. Test-control routes exist only on the test-created app and require a random test token; they inspect committed database state and invoke the real worker with a clock derived from the action's `expected_return_at`. The browser registers a synthetic account through the real BFF, forwards its research submission, verifies the committed action/spend from a separate database session, and aborts only response delivery. It then closes/reloads, retries the identical actor/focus/key, resolves through the worker twice, and checks exactly one action, spend, research event, initiator, and Wisdom award plus the real owner dossier's source link and `private, no-store` header. Coverage is frontend/backend focus off/on at 390x844 and 1440x900.

After the approved disposable target is migrated and all `LC-S18-00` variables are configured, run:
`SPRINT18_REAL_BROWSER_TEST=1 .venv/bin/pytest tests/integration/test_auth_abuse_postgres.py::test_real_browser_committed_research_response_loss -q`
The opt-in launches test-owned API/Next/browser processes and performs the auth fixture's `TRUNCATE ... CASCADE`; never supply a shared database. Run this harness rather than launching the Playwright config against existing servers. Creating or collecting these tests is not response-loss proof: the full PostgreSQL/browser execution remains unrun until an approved target is available, and Product/Narrative, player, staging, and engineering acceptance remain open.

**Harness candidate and local checks (2026-12-03):** Base `a7c10979d8d773b1a04b738f6606147952a2f853`, source SHA-256 `e5994c255ad1c695fc8c94cf5566d45c4da25e9e31fe7902fc50bea5e4a921f8`, using the earlier fingerprint algorithm (tracked binary diff excluding this sprint-plan file plus all 15 untracked path/content pairs). Backend regressions: 115 passed; the 2 parametrized real-browser harness cases skipped with opt-in explicitly disabled. Ruff, Pylance syntax checks, and frontend typecheck passed; the 2 Playwright viewport cases collected with each focus configuration. No migrated PostgreSQL or real browser execution is claimed.

#### Immutable Local Candidate And Remaining Owner Gates (2026-12-09)

**Candidate:** `60cd4987aafa7e80f3e9a8ab6852423050b3d9e0`, retained by local branch `review/sprint-18-20261209`. It contains the current non-generated source/documentation snapshot, including preceding implementation work: 65 changed paths relative to `a7c10979d8d773b1a04b738f6606147952a2f853`, including required previously untracked files, excluding the generated `frontend/tsconfig.tsbuildinfo` change. An isolated Git index and detached worktree preserved the active branch, index, and unrelated working files. The review worktree is clean after removing only test dependency symlinks. This is a local review candidate, not an approved freeze or release; nothing was pushed. The acceptance evidence below is recorded outside the frozen source commit.

**Corrected migration proof:** A fresh test-owned PostgreSQL 16 cluster reached `2026_11_10_0053` from empty. At that revision, the synthetic legacy research action used sect UUID `00000000-0000-0000-0000-000000000001` and the exact original no-focus hash `f830b0ce5583ae75e1797841e3f880e4917aa266fff9eff5642d85544d117e5a`. After upgrading to `2026_12_03_0054`, the same row, full saved receipt, timestamps, and hash survived. Before any truncating fixture, replay through the actual API route returned the saved 201 receipt; one action remained, Momentum stayed 60, and no growth record appeared. No post-upgrade replacement or correction of the seeded row occurred. A repeated head upgrade and API replay passed again. This focused migration check used test-only session/principal overrides; real authentication is exercised separately by the integration/browser suite.

**Candidate-bound verification:** The catalog verified 12 validated development constraints, four indexes, all 15 non-null columns, timestamp defaults, and agent-cascade/source-restrict foreign keys. The migrated PostgreSQL/real-browser matrix passed **17 tests, zero skips**, including focus off/on at 390x844 and 1440x900, committed response loss, identical retry, real worker resolution, and one source/award. The focused backend matrix passed **115 tests**. Ruff passed on all 31 changed Python paths; its only newly found defect was import ordering in migration 0054, fixed without changing DDL or behavior in a successor commit (no amendment). In separate temporary copies of this exact candidate, `npm run typecheck -- --incremental false` and `npm run build:validation` passed independently with `NEXT_PUBLIC_RESEARCH_FOCUS_ENABLED=false` and `true`. The private PostgreSQL cluster, test processes, and temporary build copies were stopped/removed, with the private TCP port confirmed unavailable.

**Validation identity:** Python 3.12.3; pytest 9.1.1; SQLAlchemy 2.0.52; asyncpg 0.31.0; Alembic 1.19.1; Node 24.20.0; npm 11.19.0; Next 15.5.25; React 19.2.8; TypeScript 5.9.3. Candidate manifest SHA-256: `pyproject.toml` = `772730820676aa8992e570f7907da7d38550e7b0c8b11a46b6b1c24ec216f4d1`; `frontend/package-lock.json` = `7191b550bdafd58ab22bb05699e05182de081d76b4574ec532599f278e567ba1`. A final content comparison confirmed the changed source files match the candidate; only this external acceptance record and the excluded generated build-info change differ.

**Read-only staging result:** `AUTO_REGISTER_PROVIDERS=false bash scripts/check_staging_rehearsal_access.sh` found the documented resource group `wuxia-staging-rg` in the currently authenticated subscription, but failed because `wuxia-api-staging` was absent. Follow-up resource, Container App, job, and Key Vault inventories were empty in that group. This is not proof about another subscription, nor permission to provision billable infrastructure. No Azure resources, providers, databases, secrets, or deployments were changed.

| Remaining decision/evidence | Status | Required owner action |
| --- | --- | --- |
| Candidate scope and freeze/review | Awaiting owner | Review the identified 65-path local candidate and explicitly approve its scope/freeze. Technical checks alone are not owner approval. |
| `archive_records` / **Texts and records** | Awaiting Product/Narrative | Approve, reject, or defer the existing label and meaning: player-declared interest in texts/records, not a claim that records were found or research succeeded. |
| `natural_observation` / **Natural observation** | Awaiting Product/Narrative | Approve, reject, or defer the existing label and meaning: player-declared interest in natural phenomena, not a claim that an observation occurred. |
| `methods_and_practice` / **Methods and practice** | Awaiting Product/Narrative | Approve, reject, or defer the existing label and meaning: player-declared interest in methods/practice, not a skill, mastery, or training-outcome claim. |
| Player acceptance | No qualifying results supplied | Select/approve the study protocol and supply genuine anonymized, candidate-bound participant observations and numerator/denominator results; resolve protocol/sample-size conflicts before recruitment. The [existing protocol](people-before-sect-playtest-protocol.md) records no participant results. |
| Staging execution | Blocked by missing target resources/authority | Confirm the authoritative subscription/resource group and approve exact provisioning/deployment operations and cost ownership, or supply another authorized existing target. Then verify actual API/BFF/worker revisions and run the approved rehearsal. |
| Release decision | Technical recommendation: **NO-GO** | Obtain independent owner decisions after the missing product/player/operational evidence. This recommendation is not a fabricated owner rejection or approval. |

Focus remains disabled; no vocabulary approval, player outcome, staging success, or release authorization is inferred from the local candidate tests.

**Owner decision attempt:** A structured request presented the exact candidate scope/freeze, each vocabulary decision, genuine player-study evidence, and authoritative staging/provisioning permissions. No human response was available. The safe holding action is to leave focus unavailable, preserve the local candidate for review, and perform no Azure writes or participant recruitment. This operational deferral is not a Product/Narrative approval, rejection, study result, or owner release decision.

### Sprint 19: Final Candidate Acceptance and Closed-Alpha Readiness

**Superseded interim PostgreSQL run (2026-12-09):** The initial dirty-worktree run passed the selected 17-test PostgreSQL/browser suite but did not prove that the exact matching legacy row survived migration. A first replay attempt correctly returned 409 because its sect UUID did not match the fixed hash; a later current-head replay used a replacement row and was not migration proof. These interim results motivated the corrected candidate-bound rerun documented in “Immutable Local Candidate And Remaining Owner Gates” above. Do not use this interim run as the legacy migration acceptance result. Both private clusters were test-owned, stopped, checked for closed ports, and removed; shared services were untouched.

**Status (2026-12-09): Blocked pending owner decisions and real staging/player evidence.** The identified local candidate passes Sprint 18 technical checks, but its owner freeze/review, Product/Narrative vocabulary decision, authorized staging infrastructure, and qualifying player results are outstanding. These are missing evidence, not assumed rejections. Neither staging writes nor participant recruitment are authorized by this record.

**Goal:** Decide controlled closed-alpha readiness on one authorized immutable candidate. No new gameplay, progression, economy, AI authority, migration, or shared-world scope is planned. Carry the unresolved Sprint 13 operational and Sprint 14 player gates forward; do not treat them as complete.

**Entry gate:** Sprint 18's migration chain, PostgreSQL matrix, and real committed-response-loss proof pass on local candidate `60cd4987aafa7e80f3e9a8ab6852423050b3d9e0`. A freeze/branch owner must still approve the candidate scope and required checks; staging access and any provisioning/deployment require explicit owner authority. Product/Narrative must record an approved, rejected, or deferred focus-vocabulary decision, and the participant protocol/sample-size conflicts must be resolved before recruitment. Until these decisions and evidence are recorded, Sprint 19 remains blocked from staging, recruitment, and release actions; local owner review may continue.

| Task | Status | Required evidence or next action |
| --- | --- | --- |
| `LC-S19-00` Candidate and evidence manifest | Blocked | Review local candidate `60cd4987aafa7e80f3e9a8ab6852423050b3d9e0` and obtain scope/freeze approval. Its required Sprint 18 checks pass; confirm dependency/build identity and owners, and rerun gates after any source change. No push or release is authorized. |
| `LC-S19-01` Staging preflight | Blocked | The read-only check found an empty `wuxia-staging-rg` in the current subscription. Obtain authoritative target and provisioning/deployment approval; once resources exist, verify actual revision, database/migration identity, configuration, scheduler mode, health, and rollback ownership. Do not expose secrets. |
| `LC-S19-02` Flags-off compatibility rehearsal | Blocked | Only after deployment approval, verify deployed API/BFF/worker compatibility, ownership, replay, lifecycle, observability, and rollback against the candidate. Do not enable research focus. |
| `LC-S19-03` Operational rehearsal and recovery | Blocked | On approved staging, record actual cohort identity, `created_count`, `existing_count`, `missing_players`, queue/outbox activity, Chronicle attempts, retry/dead-letter state, drain/recovery, revisions, and threshold results. Zero Chronicle attempts fails the activity gate; a report alone does not establish cohort identity or completed work. Preserve redacted report and samples. |
| `LC-S19-04` Product and player validation | Blocked | After semantic and protocol approval, run the approved clean-account paired-flag walkthrough and participant study, including comprehension and eligible follow-up. Record approved thresholds, anonymized observations, deviations, and outcomes; synthetic accounts are not player evidence. |
| `LC-S19-05` Final decisions | Blocked | Record separate candidate-bound Engineering, Operations, Product/Narrative, Player, and Deployment decisions with owners and evidence. A passing test report does not authorize rollout. |

**Focus branch:** If vocabulary is approved and Sprint 18 technical acceptance is complete, rehearse compatible readers/workers with flags off, then enable the server gate and the frontend flag only under explicit validation/rollout approval. Rollback disables new server submissions first while compatible workers drain committed actions. If vocabulary is rejected or deferred, both focus flags remain off; validate the approved default experience without claiming focus acceptance. Story Issue paired-flag validation remains a separate approved walkthrough.

**Local evidence organization (2026-12-03):** `git status --short` shows a dirty worktree with modified and untracked files; `git log -1` reports base commit `a7c10979d8d773b1a04b738f6606147952a2f853`, not an approved candidate. `.venv/bin/alembic heads` reports source head `2026_12_03_0054`; this is not a database revision or migration proof. The latest Sprint 18 local checks and skipped real-browser cases are recorded above. No staging, migration, database write, participant session, deployment, or flag change was performed for Sprint 19.

**Exit:** Engineering, Operations, Product/Narrative, Player, and Deployment owners must independently review candidate-bound evidence and explicitly decide. A missing or skipped required gate, failed threshold, unmeasured activity, unresolved privacy/source issue, or ambiguous revision is no-go. Keep focus flags off without their separate technical and product approvals. Next: review/freeze the verified local candidate, obtain the vocabulary and study decisions with genuine participant evidence, and confirm authorized staging infrastructure before any provisioning or deployment. The completed private-database proof does not grant shared-target authority.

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
| 10 | `LC-S10-UI` | Conditional context-only generation history in the existing Sect Evolution surface | Only after Product approval and valid lineage sources; show cited generations, contributors, uncertainty, and vulnerabilities. No gameplay effects or private/offline evidence exposure |
| 11 | `LC-S11-UI` | No player-facing generation-history UI in the integrity sprint | Keep unsupported lineage unavailable; no UI may make unverified generations look established |
| 12 | `LC-S12-UI` | Verify the candidate build and its documented configuration | Build/typecheck pass on the same reviewed commit; do not turn a build-only check into visual or product acceptance |
| 13 | `LC-S13-UI` | Exercise the deployed same-origin BFF and player paths in staging | Confirm actual environment values and server responses; no mock-only or frontend-demo result counts as staging proof |
| 14 | `LC-S14-UI` | Present account recovery and founding rollout states truthfully | Never imply a reset was sent when no request occurred; preserve explicit enabled/disabled, pending, failure, and retry states |
| 15 | `LC-S15-UI` | Make the existing character dossier person-first, source-linked, and honest about bounded recent history | Distinguish current profile details from canonical event evidence and unavailable active-thread state; preserve accessible mobile/desktop layouts |
| 16 | `LC-S16-UI` | Add a sourced Wisdom state to the existing dossier | Show `not_started` distinctly from zero, link only returned source event IDs, preserve offline/error states, and avoid progression or gameplay claims |
| 17 | `LC-S17-UI` | Preserve a player-selected research focus through to the Wisdom source history | Show only the selected, canonically persisted focus; keep focus optional and presentation-only, with no change to the award rule |
| 18 | `LC-S18-UI` | Validate existing Wisdom/focus surfaces with flags off/on; make no new player-facing addition | Separate mocked UI evidence from an isolated real browser/BFF/API/worker retry and source-proof; verify private/no-store, account-switch, offline, and responsive states. Keep both focus gates off until their prerequisites are recorded |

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

1. Keep generation-history exposure disabled. `LC-S11-01` through `LC-S11-03` have local PostgreSQL proof; obtain the real, authorized source-readiness inventory before making any exposure decision.
2. In parallel, obtain Product/Narrative review of the two founding dispositions and reconcile the existing Sprint 2 implementation against its acceptance table. The daily producer and a PostgreSQL test path are present in code, but this review did not have a PostgreSQL integration URL; do not call Sprint 2 accepted until its required database/replay tests pass on the candidate commit.
3. Prepare Sprint 14 and continue approved implementation work with focused local checks. After implementation sprints, review the authorized candidate and complete the deferred Sprint 13 and Sprint 14 acceptance gates. Do not provision staging without explicit approval or claim alpha readiness from local tests.
4. Keep Sprints 4-10 conditional on approved scope and canonical sources; their exposure remains gated on player value and release evidence. Revisit monetization only after measured player value and a suitable cohort exist.

The objective is not to finish ten sprints. It is to find the smallest causal human experience players remember, validate it, and expand only while evidence supports doing so.