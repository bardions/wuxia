# Living Chronicle: Next Evolution Sprint Plan

**Date:** 2026-11-04
**Status:** Proposed execution backlog. The clean-account local walkthrough is complete and the bounded courtyard-response UI is functional. Moderated player acceptance and staging remain outstanding. This document does not claim product acceptance or deployment authorization.
**Strategy:** [Living Chronicle Next Evolution Implementation Plan](living-chronicle-next-evolution-implementation-plan.md).
**Immediate commitment recommendation:** Continue the approved local implementation work and add the remaining character-status implementation before final acceptance. The sequencing below defers staging and participant validation until implementation and the new UI are complete. Lineage integrity remains mandatory before any Sprint 10 history exposure; Sprints 4-10 remain conditional backlog, not promised scope.

## Latest Execution Decision (2026-12-09)

### Endurance contract resolution (2026-12-30)

The proposed alpha exclusion is withdrawn: no owner-approved scope change
supersedes the implementation-entry requirement. Sprint 25 remains required
before final-gate entry; deferral or exclusion alone does not satisfy it.

Sprint 25 now specifies a bounded **sustained route-work** design below:
an explicitly selected performer completes source-linked work checkpoints,
and pre-award Endurance increases that task's work budget. Work is measured by
committed operations, never elapsed time, assignment, attendance, or prose.
This is a concrete design specification for review before implementation,
not an approval record, implemented mechanic, balance acceptance, or gate pass.
Product/Simulation must accept the specified task and rules before runtime
implementation; do not infer that acceptance from this document.

Only Wisdom, Discovery, Exploration, Perception, Survival, and Strength have
existing supported slices. Endurance stays absent from runtime and UI until
its canonical producer, consumer, persistence, and verification are complete.
All candidate, database, balance, staging, player, and release gates remain.

**UI remediation addition (2026-12-29):** The [frontend design review](../design/frontend-design-review-2026-12-29.md) adds five implementation sprints, **29-33**, without renumbering existing tasks or historical evidence. There are now **34 numbered sprints (0-33)**. Sprint IDs are backlog identifiers, not a mandatory execution order: **Sprint 29 was the next recommended implementation sprint** when this addition was recorded. Sprint 28 retains its final-acceptance ID but executes **after Sprints 29-33 and all other implementation work are complete**. Dispositioning unfinished work does not satisfy that entry gate. The critical readability repairs are not deferred behind unsupported attribute mechanics.

**Remediation order:** 29 accessibility -> 30 truthful progression/state -> 31 mobile action access -> 32 people/consequence hierarchy -> 33 boundary recovery/consistency -> 28 final acceptance. Sprints 24-27 retain their source/consumer prerequisites; local UI repairs do not authorize hazard generation, Survival rules, artifact equipment, new gameplay, or feature enablement. No player study, staging provisioning, or release gate is passed by this addition.

The user deferred all player-experience studies, participant recruitment, player feedback, comprehension/recall measurements, and their protocol decisions until **all implementation sprints and the new UI are complete**. This supersedes earlier scheduling statements, not canonical source, privacy, or acceptance requirements. Deferred work is not passed or waived; do not request further study approvals or recruit participants before that milestone.

**Sprint 23 update (2026-12-29):** Default-off clue and active-hazard detection is locally implemented. The explicit source writer can supply canonical `perception_difficulty`; the explicit `record_site_hazard` command appends active/inactive `unstable_passage` state through the existing event store/outbox for an existing same-sect site. Neither has an automatic caller. New authoring and attempts derive difficulty from validated canonical sources and reject client overrides; only missing/inactive/mismatched rules return `DETECTION_RULE_UNAVAILABLE`. Accepted legacy snapshots still drain under their recorded rules. Corrective head `2026_12_29_0061` extends the source-backed check for typed hazards. Actual isolated PostgreSQL acceptance passed: populated `0056` to `0058`, upgrade through head `0061`, and 30 route/detection tests. Product/balance, staging, player and release gates remain open.

The user also deferred **real staging provisioning, deployment, hosted compatibility/load/recovery/rollback rehearsal, and deployed technical/operational approval until all implementation sprints and the new UI are complete**. Do not request staging target, budget, or provisioning approvals before that milestone. Local engineering checks, static deployment checks, and runbook preparation may continue during implementation; they do not establish staging acceptance. After the milestone, confirm target/cost authority before cloud writes and gather actual deployed evidence. Separate **technical/operational staging approval** from **public/closed-alpha release approval**; public release remains held until the deferred product/player validation is completed and accepted. Neither deferred gate is passed or waived.

The user wants to continue the incomplete character-status work. Character-status scope extends through Sprint 27; UI remediation adds Sprints 29-33 before final acceptance in Sprint 28. The seven proposed attributes are Exploration, Perception, Strength, Endurance, Wisdom, Survival, and Discovery; Luck and Resources remain excluded. Wisdom, Discovery, and Exploration have local backend/read-contract support. Sprint 21 implements Wisdom's bounded research-duration consumer locally behind a default-off setting; normal disabled behavior remains unchanged. Discovery's PostgreSQL, deterministic balance, and attribution gates passed local Sprint 20 acceptance; player/population validation and staging/release acceptance remain deferred and are not passed. Its dossier presentation stays deferred to Sprint 27. Sprint 22's default-off Exploration traversal slice is locally implemented, with initial PostgreSQL acceptance at `0057`; independent follow-up results belong to its verification record. Sprint 23 locally implements default-off source-backed clues and explicit active passage hazards, canonical source difficulty, rostered detector attribution and confirmed-result feedback. Its isolated hazard/API/migration PostgreSQL acceptance passed at `0061`; design/balance/staging/player/release gates remain open. The other three attributes need deterministic outcome producers and consumers, not counters. Planning authorization does not imply balance approval, feature enablement or release acceptance.

**Artifact proposal (2026-12-21):** Defer the personal/sect artifact inventory and equipment pilot from Sprints 20-27 because there is no reachable ownership/custody/equipment-to-action-consumer path. Permanent character development remains separate from any future temporary equipment contribution. Existing expedition artifacts are structured recovery evidence, not an equippable inventory. The Discovery modifier uses committed recovery evidence in profiled expeditions; it does not create artifact ownership or equipment effects. Re-entry requires the explicit origin, ownership, and deterministic action-consumer prerequisites below; tentative effects and numbers are not approved.

Current operational evidence: `bash scripts/check_deploy_hardening.sh` passed; the targeted scheduler/dependency/operational-report unit checks passed **12 tests**. A fresh read-only staging preflight still fails because `wuxia-api-staging` is absent; the inspected `wuxia-staging-rg` resource inventory is empty. No provisioning, database writes, deployment, push, or feature enablement was performed. Billable provisioning requires an authoritative subscription, region, resource scope, budget/cost owner, and explicit permission.

The active committed source is now `2ad65b3ff1400c2363190f53ec2e105599417398` (`sprint 18`). Comparison with reviewed candidate `60cd4987aafa7e80f3e9a8ab6852423050b3d9e0` found only the sprint-plan document and generated frontend build-info differences, not runtime source changes. The prior candidate's verification does not establish a deployed image or staging revision.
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
| 19 | Character development | Audit proposed attributes, define source/consumer gates, and implement the bounded Wisdom contract/presentation follow-up | B, review accepted for scoped Wisdom work; expanded-scope approval pending | Sprint 18 Wisdom pilot; repository source audit | Wisdom-only informational status is truthful and source-linked; status/value contracts reject inconsistent data; unsupported proposals stay out of live state |
| 20 | P0 Discovery | Finish database, balance, and explicit-investigator attribution acceptance | B, local implementation in progress; acceptance open | Sprint 19; approved disposable PostgreSQL target; simulation-domain attribution review | Migration, rollback, replay, concurrency, cap, ownership, and measured effectiveness pass; explicit investigator contract reviewed |
| 21 | P0 Wisdom | Make research scheduling consume Wisdom with committed timing evidence | A/B, implemented locally and PostgreSQL verified; default-off | Sprint 20 accepted; research-effect and compatibility contract | Bounded, recorded research benefit from pre-award Wisdom without changing legacy growth or focus semantics |
| 22 | P1 Exploration | Resolve authoritative route traversal and novelty with growth and a useful consumer | A/B, local implementation; `0058` retest pending CI execution | Sprint 21 shared contract; authored route inputs and traversal/consumer rules | Reachable committed traversal, participant/novelty facts, replay-safe growth, measurable route effect |
| 23 | P1 Perception | Resolve source-backed clues and explicit active passage hazards with canonical difficulty | A/B, default-off local implementation and isolated PostgreSQL acceptance passed; product/balance and rollout approval remain open | Sprint 22 traversal; same-sect source and approved source-authored detection difficulty | Actual detector and detected fact; rejected near-misses; bounded Perception growth; no hazard mitigation |
| 24 | P2 Survival | Resolve successful hazard response and safe retreat | A/B, local default-off slice; rollout gates open | Explicit canonical hazard difficulty and immutable exposure inputs | Explicit responder, committed success/failure, permanent withdrawal, first-source growth |
| 25 | P2 Endurance | Resolve measurable sustained effort | Concrete task/consumer contract specified; approval and implementation pending; entry blocker retained | Sprint 22 route model; Product/Simulation acceptance of the sustained-work contract below | Measured performer work, bounded task effect and atomic source-linked growth verified before entry; no empty attribute counter |
| 26 | P2 Strength | Resolve completed physical challenges | A/B, implemented locally and PostgreSQL verified; default-off | Sprint 21 award contract; weighted-form challenge and bounded force consumer | Explicit performer, measured force, once-per-date attempts, no-charge duplicate lockout, atomic replay-safe growth; rollout gates open |
| 27 | Character identity/UI | Integrate completed development and effective capabilities in the dossier | A/B, engineering complete and locally verified; rollout gates open | Sprints 20-26 completed or explicitly deferred; stable owner-scoped reads | Permanent growth, source history, and contextual effects distinct; unsupported attributes omitted |
| 29 | UI P0/P1 accessibility | Make core reading and navigation legible in both themes | A/B, implemented locally; manual screen-reader and actual 200% zoom checks open | Existing tokens/components and measured review evidence; no Sprint 24 dependency | AA contrast, accessible controls/focus, mobile reflow verified locally; preserve visual identity |
| 30 | UI P1 truth/progression | Make standing, milestones and outcome states authoritative | A/B, implemented locally; PostgreSQL runtime acceptance pending | Stable canonical reads; Sprint 29 for readable presentation | Truthful standing/completion/outcome states; local UI checks pass |
| 31 | UI P1 mobile action loop | Make the next supported decision obvious and reachable | A, implemented and locally verified; device/player/release acceptance open | Sprints 29-30; existing navigation/action-preview contracts | Decisions/More access, action hierarchy and retry semantics locally verified; Sprint 30 PostgreSQL gate remains open |
| 32 | UI P1/P2 people and consequences | Surface who changed and why without overwhelming the story | A, implemented and locally verified; player/staging/balance/release acceptance open | Stable owner-scoped person/event/development reads; 29-31; Sprint 27 only for newly integrated attributes | Supported latest deed/change/source, concise hierarchy, no fabricated biographies or unsupported stats |
| 33 | UI P2/P3 boundary recovery | Close account/export/operator friction and terminology gaps | A/B, implemented and locally verified; candidate, deployment, player and release acceptance open | Sprints 29-32; existing auth/export/route contracts | Honest failure/retry, operator-aware navigation, consistent route/state labels verified locally |
| 28 | Readiness | Decide controlled closed-alpha readiness for one candidate | A/B, deferred final gate; executed last | All implementation/UI complete, including Sprint 25; candidate/environment authority and product/research decisions | Candidate-bound engineering, operational, player, and explicit release decisions |

### Outcome-First Expansion Decision (2026-12-21)

The primary gap is insufficient structured gameplay resolution, not missing attribute counters. Every activated character attribute must have **a legitimate way to grow, a meaningful deterministic gameplay effect, and an explainable source history**. Wisdom's existing informational slice remains valid compatibility history; Sprint 21 adds its locally verified, default-off research-duration consumer.

This replaces the training-first Sprint 21 and multi-attribute Sprint 22 proposals with one complete outcome-to-growth-to-consumer slice per sprint. The old Sprint 23 UI becomes Sprint 27; the old Sprint 24 final gate becomes Sprint 28. This December 21 decision originally produced 29 numbered sprints, 0-28 inclusive. The December 29 UI remediation addition expands the current backlog to **34 numbered sprints, 0-33 inclusive**, preserving Sprint 28 as the final gate executed after the new work. Historical verification records remain history, not evidence for the expanded scope.

**Minimal shared outcome/award contract:** Reuse the existing event store, outbox, worker transaction, and development ledger. Each owning domain commits a versioned outcome with stable source/outcome identity, subject IDs, explicit participant/contributor roles, qualifying result, and actual consumed deterministic inputs/adjustments. Share only validated award application, caps, identity/duplicate checks, locking, and source-linked reads where real producers need them. Qualification and consumer rules stay attribute-specific; do not build a generic event bus, speculative framework, or six copy-pasted award implementations. Preserve Wisdom's action identity and Discovery's event identity; changes require migration/compatibility proof, never dummy action IDs.

**Effect boundary:** Snapshot effective inputs before applying growth so an outcome cannot benefit from the growth it awards. Permanent development is distinct from contextual capability. Missing facts fail explicitly or leave the operation unavailable. A generic result must not award multiple attributes; each award needs its own qualifying outcome and explicit contributor. Narrative, roster presence, time passing, and client flags never establish qualification.

**Required for every new slice:** Approve the exact growth formula, cap, repeat eligibility, rounding, source identity, and consumer bounds before adding persisted keys. Extend domain/ORM/migration, owner-scoped API, and frontend runtime contracts together for only that supported attribute. Verify consumer effect/no-effect thresholds, positive and rejected outcomes, participant ownership, replay, conflicting duplicates, rollback, and concurrent resolution against PostgreSQL. Record separate Agent, Relationship, Memory, and Event impacts, including justified no-change cases; new outcomes do not automatically create memories or relationships. A skipped database test or synthetic UI fixture cannot establish end-to-end acceptance.

**Future compatibility, not future features:** Record ruleset versions and consumed inputs so later artifact interactions and PvP calculations can use reviewed deterministic contracts. Do not implement equipment, temporary item bonuses, PvP, public character reads, extra currencies, or identity selection here. Culture and AI remain presentation-only. Player studies and staging remain deferred until implementation/UI completion; synthetic local checks are not player acceptance.

### Sequencing Adjustment (2026-12-02)

At the user's direction, defer Azure provisioning and deployment, hosted staging/recovery/capacity testing, and final player-acceptance testing until after all implementation sprints, including the newly planned complete character-status work and its UI. Continue implementation and focused local verification now. Sprint 13 staging and Sprint 14 player acceptance remain open final-release gates; neither is completed or waived.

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
**Entry:** Sprint 16 and 17 implementation and candidate-bound engineering verification are complete. The user froze the candidate for technical review and approved all three research-focus labels; an independent technical review found no actionable high-confidence findings. Player feedback, real staging, and deployed technical/operational decisions are deferred until all implementation sprints and the new UI are complete. Local verification may continue.
**Status (historical candidate):** Engineering was completed on candidate
`60cd4987aafa7e80f3e9a8ab6852423050b3d9e0`; that candidate predates the current
worktree and is not the final candidate. The latest execution decision defers
real staging and player validation until all implementation sprints and the new
UI are complete. Staging proof, technical/operational approval, and product/
public-release acceptance remain open. Both research-focus gates remain off.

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

**Candidate:** `60cd4987aafa7e80f3e9a8ab6852423050b3d9e0`, retained by local branch `review/sprint-18-20261209`. It contains the current non-generated source/documentation snapshot, including preceding implementation work: 65 changed paths relative to `a7c10979d8d773b1a04b738f6606147952a2f853`, including required previously untracked files, excluding the generated `frontend/tsconfig.tsbuildinfo` change. An isolated Git index and detached worktree preserved the active branch, index, and unrelated working files. The review worktree is clean after removing only test dependency symlinks. The user approved this local candidate frozen for technical review; nothing was pushed. It is not a deployment or release approval. The acceptance evidence below is recorded outside the frozen source commit.

**Corrected migration proof:** A fresh test-owned PostgreSQL 16 cluster reached `2026_11_10_0053` from empty. At that revision, the synthetic legacy research action used sect UUID `00000000-0000-0000-0000-000000000001` and the exact original no-focus hash `f830b0ce5583ae75e1797841e3f880e4917aa266fff9eff5642d85544d117e5a`. After upgrading to `2026_12_03_0054`, the same row, full saved receipt, timestamps, and hash survived. Before any truncating fixture, replay through the actual API route returned the saved 201 receipt; one action remained, Momentum stayed 60, and no growth record appeared. No post-upgrade replacement or correction of the seeded row occurred. A repeated head upgrade and API replay passed again. This focused migration check used test-only session/principal overrides; real authentication is exercised separately by the integration/browser suite.

**Candidate-bound verification:** The catalog verified 12 validated development constraints, four indexes, all 15 non-null columns, timestamp defaults, and agent-cascade/source-restrict foreign keys. The migrated PostgreSQL/real-browser matrix passed **17 tests, zero skips**, including focus off/on at 390x844 and 1440x900, committed response loss, identical retry, real worker resolution, and one source/award. The focused backend matrix passed **115 tests**. Ruff passed on all 31 changed Python paths; its only newly found defect was import ordering in migration 0054, fixed without changing DDL or behavior in a successor commit (no amendment). In separate temporary copies of this exact candidate, `npm run typecheck -- --incremental false` and `npm run build:validation` passed independently with `NEXT_PUBLIC_RESEARCH_FOCUS_ENABLED=false` and `true`. An independent, read-only code review of the frozen candidate reported no actionable high-confidence findings across the Wisdom service/migration, research-focus validation/idempotency, worker completion, owner-scoped development API/cache headers, frontend retry persistence, and narrative filtering. This is technical review, not Product, Player, Operations, or release acceptance. The private PostgreSQL cluster, test processes, and temporary build copies were stopped/removed, with the private TCP port confirmed unavailable.

**Validation identity:** Python 3.12.3; pytest 9.1.1; SQLAlchemy 2.0.52; asyncpg 0.31.0; Alembic 1.19.1; Node 24.20.0; npm 11.19.0; Next 15.5.25; React 19.2.8; TypeScript 5.9.3. Candidate manifest SHA-256: `pyproject.toml` = `772730820676aa8992e570f7907da7d38550e7b0c8b11a46b6b1c24ec216f4d1`; `frontend/package-lock.json` = `7191b550bdafd58ab22bb05699e05182de081d76b4574ec532599f278e567ba1`. A final content comparison confirmed the changed source files match the candidate; only this external acceptance record and the excluded generated build-info change differ.

**Read-only staging result:** `AUTO_REGISTER_PROVIDERS=false bash scripts/check_staging_rehearsal_access.sh` found the documented resource group `wuxia-staging-rg` in the currently authenticated subscription, but failed because `wuxia-api-staging` was absent. Follow-up resource, Container App, job, and Key Vault inventories were empty in that group. This is not proof about another subscription, nor permission to provision billable infrastructure. No Azure resources, providers, databases, secrets, or deployments were changed.

| Remaining decision/evidence | Status | Required owner action |
| --- | --- | --- |
| Candidate scope and freeze/review | Technical review complete; final release acceptance pending | The user approved candidate `60cd4987aafa7e80f3e9a8ab6852423050b3d9e0` for technical review. An independent read-only review found no actionable high-confidence findings. This does not constitute final release approval, push, deployment, or flag authorization. |
| `archive_records` / **Texts and records** | Approved by user (2026-12-09) | User approved this meaning: player-declared interest in texts/records, not a claim that records were found or research succeeded. This vocabulary decision alone does not enable focus or authorize deployment. |
| `natural_observation` / **Natural observation** | Approved by user (2026-12-09) | User approved this meaning: player-declared interest in observing nature, not a claim that an observation occurred or research succeeded. This vocabulary decision alone does not enable focus or authorize deployment. |
| `methods_and_practice` / **Methods and practice** | Approved by user (2026-12-09) | User approved this meaning: player-declared interest in methods/practice, not a skill, mastery, training outcome, or gameplay bonus. This vocabulary decision alone does not enable focus or authorize deployment. |
| Player acceptance | Deferred by user until all implementation sprints and new UI are complete | After that milestone, select the protocol/sample size and collect genuine anonymized, candidate-bound results. This is not a passed gate and does not block current operational preparation. |
| Staging execution | Deferred by user until all implementation sprints and new UI are complete | After that milestone, confirm the authoritative target and exact provisioning/deployment and cost authority. Then verify actual API/BFF/worker revisions and run the approved rehearsal. Missing resources remain unresolved, not a current implementation blocker. |
| Release decision | Deployed technical/operational decision deferred; public release held | After the implementation milestone, gather staging and recovery evidence for a separate technical/operational decision. Public/closed-alpha release additionally waits for deferred product/player acceptance. Neither decision is inferred from this work request. |

Focus remains disabled; no vocabulary approval, player outcome, staging success, or release authorization is inferred from the local candidate tests.

**Owner decision record:** The user approved the candidate's technical-review freeze and all three declared-focus labels, then deferred both player-experience/feedback work and real staging until all implementation sprints and the new UI are complete. The user now wants to work on completing the character-status system first. Current priority is local implementation and verification, not cloud authorization requests or hosted rehearsal. Exact billable provisioning/deployment authority will still be required after that milestone; no feature enablement or public-release permission is inferred.

### Sprint 19: Audit and Gate Character-Status Scope

**Historical baseline:** Wisdom-only/informational statements in this section describe Sprint 19's accepted scope. Sprint 20 adds Discovery; Sprint 21 adds the default-off Wisdom research-duration consumer. Refer to those later sections for current implementation status.

**Goal:** Audit the seven-attribute proposal, define an implementation-ready contract for supported development, and prevent unsupported attributes from becoming empty bars or decorative progression.
**Status:** Repository audit and draft contract recorded; the bounded Wisdom-only contract/presentation follow-up is implemented and locally verified (2026-12-21). The user accepted Sprint 19 review for this scoped work (2026-12-21). Product approval of expanded attribute scope is pending. No gameplay rules, persisted database schema, or growth behavior changed; API response validation was tightened without changing valid response shape. Wisdom remains the only supported growth attribute; artifact ownership/effects, staging, and player validation remain future work.
**Proposed attributes:** Exploration, Perception, Strength, Endurance, Wisdom, Survival, and Discovery. Luck and Resources are explicitly excluded as character attributes. A proposal is not permission to persist, display, or grant an attribute.

The Sprint 19 audit and source tables below describe the baseline before Sprint 20; their Wisdom-only and Discovery-proposed dispositions are superseded by the Sprint 20 implementation record.

| Task | Required work | Acceptance |
| --- | --- | --- |
| `LC-S19-01` | Trace each proposed producer to a canonical source, committed qualifying outcome, eligible participant role, stable source identity, and owner-scoped read. | The matrix states who may receive credit, the exact outcome predicate, uniqueness key, current availability, and whether another attribute may be awarded from the same event. No prose, memory, relationship delta, cultivation rank, or submission is proof. |
| `LC-S19-02` | Resolve gaps where a producer, participant provenance, or consumer does not exist. | Unsupported attributes are explicitly deferred and excluded from live persistence/API/UI; future work is conditional on a separate approved producer-and-consumer contract, not automatically assigned as deliverable scope. |
| `LC-S19-03` | Define exact growth, attribution, deduplication, and novelty semantics for each supported producer. | Wisdom's existing formula and action identity are documented exactly. No formula is generalized to another attribute without approval and tests. Duplicate delivery cannot award twice; repeatable-content eligibility requires an authoritative producer rule. |
| `LC-S19-04` | Specify presentation scope and distinct states. | The first status view includes only supported attributes. Wisdom `not_started`, recorded, and capped states are distinct; loading, stale, failed, and offline reads remain distinct. The current API has no per-attribute `unavailable` state: unsupported proposals are omitted, and read failures use the established error/offline states. |
| `LC-S19-05` | Decide whether each attribute is informational or has a deterministic gameplay consumer; defer milestone/specialization labels absent criteria. | Wisdom is explicitly informational and dossier-only in the current slice, with no simulation effect. Every other attribute needs an approved consumer before live storage/display. No label is inferred from attribute totals, prose, or cultivation rank. |
| `LC-S19-06` | Audit artifact source, ownership, equipment, action-consumer, and effect contracts using the pilot matrix below. | Identify a reachable canonical origin and a real eligible investigation consumer; otherwise record the missing prerequisites and keep acquisition/effects gated. Treat +2 Discovery and the 10-15% balance target as hypotheses, not approved rules. |
| `LC-S19-07` | Apply the Wisdom-only presentation contract to the existing dossier without changing response shape or growth behavior. | No visible raw score/delta; recorded, not-started, and capped states are clear; source event remains linked; repeated eligible research is described accurately; unsupported attributes remain absent. Focused browser coverage passes at mobile and desktop sizes. |

#### Repository Source Audit (2026-12-21)

This is an implementation inventory, not semantic approval. A persisted event with a matching name is insufficient unless it records the eligible person, committed outcome, and stable source identity required by the rule.

| Attribute / capability | Verified existing source | Audit conclusion | Sprint implication |
| --- | --- | --- | --- |
| Wisdom | Completed assigned research records actor/action, resolution event and evidence; worker awards bounded, diminishing, replay-safe Wisdom in the lifecycle transaction; owner-scoped read exposes recent source-linked growth. | **Implemented, narrow producer.** Research focus is optional context and does not affect the award. | Preserve as compatibility baseline; generalization must not alter existing hashes, awards, or history. |
| Strength | `TRAIN_DISCIPLE` is an executable action family and event repository has a training-event path. The inspected `create_training_event` call writes a founding-response consequence for a target, not a measured physical-training completion contract. | **No verified Strength growth producer.** Training-shaped naming does not establish a qualifying physical outcome. | Before awards, identify/implement an explicit deterministic training action result and actor provenance; otherwise leave unavailable. |
| Endurance | No inspected canonical sustained-effort or qualifying journey result feeds character development. | **Not implemented.** | Do not use waiting, elapsed time, routine tick, or narrative text; requires a committed qualifying outcome. |
| Exploration | Expedition resolver can produce a committed roster-linked result when the site/profile/source/date/ownership guards pass. It is not evidence that an agent traversed an unfamiliar route, and worker resolution is gated by `alpha_history_layer_enabled` (default false). | **No general Exploration growth producer; conditional expedition facts only.** | Define a narrow eligible exploration outcome or keep unavailable. Never award at submission/202 receipt. |
| Perception | No verified structured observation, clue-detection, or hazard-recognition outcome feeds the agent development ledger. | **Not implemented.** | Requires a deterministic producer with explicit detection result and participant provenance. AI interpretation is not evidence. |
| Survival | Expeditions persist deterministic outcome facts including injuries, but the inspected contract does not establish a successful mitigation, retreat, or emergency-response producer eligible for Survival growth. | **No verified Survival growth producer.** | Injury or exposure alone must not award. Add only when the simulation commits a qualifying response/outcome. |
| Discovery | Successful artifact recovery can emit a canonical discovery event with artifact IDs and explicit leader/participant data, subject to the same conditional site-resolution path. Generic discovery events do not prove person-level discovery ability. | **History/evidence exists conditionally; no Discovery attribute or growth rule.** | Define a specific qualifying investigation/recovery event and attribution before granting growth. Do not count generic events or site creation. |
| Personal/sect artifacts | `SiteArtifactProfile` and `KnowledgeArtifact` are profile/resolver data. Resolved expedition outcomes/discovery events contain recovered IDs/details. | **No independent ArtifactInstance, custody/inventory, equipment slot, or activation model found.** Recovery facts are not ownership records. | Do not expose equip/activate UI until canonical instance creation and same-sect custody are implemented. |
| Artifact capability effects | Site investigation progress is a site-profile input to expedition preparation power. No archive-analysis action or artifact-derived Discovery contribution to a committed action was found. | **No verified consumer for the proposed Lens or Forgotten Archive effects.** | Do not ship a bonus or “advanced analysis” unlock as prose/UI-only. First define and test a server-authoritative action consumer. |

#### Sprint 19 Attribute Contract

These are proposed semantics, not a claim that seven live stats or their gameplay consumers exist. Wisdom is the only supported attribute and is informational in the current dossier; it has no effect on simulation, action eligibility, costs, or outcomes. The other six are not live fields and must not be rendered as empty bars or zero values. Before any one is enabled, Product and the owning simulation domain must approve both its source/award contract and a useful consumer. A status bar alone is not sufficient justification to activate a new attribute.

| Attribute | Player-facing meaning | Eligible evidence contract | Explicitly not evidence |
| --- | --- | --- | --- |
| Exploration | Experience navigating unfamiliar places and completing a qualifying route. | A future canonical route/exploration completion with stable route identity, explicit participating agent, and a committed outcome. Repeated known route must be marked non-novel by authoritative route state before it can grant anything. | Expedition submission, site ownership, revisiting a known route, generated prose. |
| Perception | Experience noticing a specific relevant clue or hazard. | A future deterministic observation/resolution event with the detected clue/hazard ID, agent participant, and outcome persisted before narrative rendering. | A general observation action without a recorded detection, AI interpretation, or another person's finding. |
| Strength | Demonstrated physical exertion or training. | A future completed physical-training/challenge result with a selected agent, structured training class, and committed result. | A training-labeled founding response, meditation, research, or action submission alone. |
| Endurance | Demonstrated ability to sustain effort through a qualifying task. | A future completed sustained task/route whose required effort band and agent participation are explicit canonical outcome facts. | Time passing, idle/offline duration, login streak, or merely being assigned to a long task. |
| Wisdom | Applied learning from completed research. | Existing qualifying assigned-research lifecycle: resolved action, same-sect explicit actor as canonical event initiator, source event and action identity; award is persisted atomically and replay-safe. | Research focus, unassigned research, submitted/pending action, winning an argument, or generated text. |
| Survival | Effective response to a concrete danger. | A future committed mitigation, safe retreat, or emergency-response result with the agent and hazard/source event recorded. | Injury, exposure, danger severity, failure, or survival inferred from returning. |
| Discovery | Recovering or verifying new structured evidence. | A future qualifying investigation/recovery event with a structured recovered/verified evidence ID and explicit contributing agent(s). | Generic discovery event, site creation alone, artifact-shaped prose, or another member's discovery. |

#### Attribute Source and Award Matrix

The six non-Wisdom proposals have no current award path. The matrix defines the minimum fields a future producer must commit before it can be enabled; role names are contract requirements, not claims that current event schemas already provide them. New event-based producers deduplicate per `(agent_id, attribute_key, source_type, source_id, outcome_id)`. A single generic outcome cannot award multiple attributes. Multiple awards from one event require a distinct qualifying outcome ID and explicit eligible participant for each attribute.

| Attribute | Qualifying committed fact and eligible participant | Required source identity | Cross-attribute award rule |
| --- | --- | --- | --- |
| Wisdom | Completed assigned-research lifecycle; the action's explicit same-sect actor must match the canonical event initiator. | Existing `(source_action_id, attribute_key)` identity; retain canonical `source_event_id` for audit. | Wisdom award only under the current producer. Another attribute could qualify only from a separately structured outcome and an approved producer. |
| Exploration | Future successful unfamiliar-route completion; only agents explicitly recorded as route traversers/contributors qualify, not the full expedition roster by default. | Future route-completion `outcome_id` plus the route/source identity. Familiarity/novelty must be authoritative. | Route completion alone cannot also award Discovery; recovery must be a separate qualifying outcome with its own contributors. |
| Perception | Future structured clue/hazard detection result; only the explicitly recorded detecting agent qualifies. | Future detection `outcome_id` plus detected clue/hazard identity. | A detection is not Discovery; recovered/verified evidence needs a separate outcome and contributor attribution. |
| Strength | Future completed physical-training/challenge result; only the explicitly recorded trainee/performer qualifies. | Future training-result `outcome_id` plus the training/action identity. | One training result cannot award Endurance as well unless a separate sustained-effort outcome is recorded and independently qualifies. |
| Endurance | Future completed qualifying sustained-effort result; only agents explicitly recorded as meeting the effort condition qualify. | Future sustained-effort `outcome_id` plus the task/route identity. | Assignment duration or route completion is not a second attribute outcome; a distinct qualifying result is required. |
| Survival | Future committed successful mitigation, safe retreat, or emergency-response result; only the explicitly recorded responder qualifies. | Future response `outcome_id` plus the hazard/source-event identity. | The danger or injury event alone awards nothing and cannot be reused as a separate attribute outcome. |
| Discovery | Future completed investigation/recovery with structured verified evidence; only explicit evidence contributors qualify (leader status alone is insufficient). | Future recovery/investigation `outcome_id` plus the recovered/verified evidence identity. | Artifact recovery is not available until its source, ownership, and analysis consumer gates pass; no second attribute without a distinct outcome. |

#### Attribute Consumer and Activation Gate

| Attribute | Current approved consumer | Simulation/gameplay effect | Scope decision |
| --- | --- | --- | --- |
| Wisdom | Owner-scoped, source-linked development detail in the existing character dossier. | None. It is an informational record of completed assigned research, not a skill check, action modifier, or reward multiplier. | Supported now; preserve existing growth behavior. |
| Exploration, Perception, Strength, Endurance, Survival, Discovery | None approved. | None approved. | Deferred proposals. Do not add persisted keys, API values, or live UI bars until a canonical producer and a specific useful consumer are approved together. |

For any future attribute, its consumer contract must name the actual decision or player question it serves, the input state it reads, the deterministic effect (if any), and the no-source/no-effect behavior. If Product chooses informational tracking only, document the player-facing question it answers and explicitly state that it has no simulation effect. If neither a useful informational purpose nor gameplay consumer is defined, do not implement that attribute. No bonus or outcome dependency may be inferred from its name or bar.

#### Participant Attribution and Multi-Outcome Rules

- Every award must reference a committed canonical outcome and the exact eligible participant role recorded for that outcome. Roster membership, target status, event authorship, or being present in a narrative is insufficient unless the producer contract explicitly makes that role eligible.
- A multi-agent outcome awards only the agents explicitly listed as eligible contributors. It never credits every roster member by default.
- One event may support multiple attributes only when it contains a distinct, structured qualifying outcome for each attribute and each predicate is independently true. A generic success, shared event ID, or narrative sentence cannot award several attributes.
- Deduplicate on the stable identity of the qualifying outcome, per credited agent and attribute. For new event-based producers, define `(agent_id, attribute_key, source_type, source_id, outcome_id)` before implementation; retries/replays must preserve that identity. If the event model cannot identify a distinct outcome, it is not eligible.
- Wisdom retains its existing action identity: one award per `(source_action_id, attribute_key)` for the action's explicit same-sect actor, with the canonical source event retained for audit. Do not migrate or reinterpret existing Wisdom identities.
- Repeated or familiar content is not novel by default. A producer may grant for repeatable content only when its owning deterministic rules define and persist why the repeated outcome qualifies; otherwise the same canonical content identity cannot grant again.

**Exact existing Wisdom growth rule:** Values are bounded to 0-100, start with no assumed earned baseline (the first qualifying award calculates from current value 0), and use ruleset `wisdom_assigned_research_v1`. For current value `v < 100`, gain is `ceil((100 - v) / 20)`, equivalently `(100 - v + 19) // 20`; at `v = 100`, gain is 0. The award is computed from the locked current projection and recorded atomically with source action/event, before/after values, and ruleset version. The current action ID plus attribute key is the idempotency identity. This diminishing curve does **not** itself prevent a player from repeating eligible research; no generic novelty/farming protection is claimed.

**Future growth rule:** Do not reuse the Wisdom curve by default. Each newly supported attribute must choose and version its exact bounded formula, whether a zero-gain outcome is recorded, stable source/outcome key, eligibility/familiarity rule, and concurrent/replay behavior before its producer is implemented. No decay, passive daily increment, random/luck bonus, culture modifier, or reset on cultivation advancement.

**Identity labels:** Do not ship attribute bands, milestones, or specialization labels in the current Wisdom-only slice. If a future attribute uses qualitative range descriptors, its thresholds and source meaning require separate approval and tests. A specialization additionally needs a separately versioned deterministic evaluator, canonical multi-source criteria, and a supported projection; no attribute-total-only class assignment is in scope.

#### Sprint 19 Artifact Gate Decision

**Decision: DEFER the Archive Keeper's Lens / Forgotten Archive gameplay pilot from Sprints 20-27.** Repository evidence does not establish a normal reachable acquisition origin plus an implemented eligible analysis consumer. Existing `SiteArtifactProfile`/`KnowledgeArtifact` is site resolver input; expedition recovery records IDs/details on the resolved outcome and discovery event only when its guarded, `alpha_history_layer_enabled` path runs. No artifact-instance custody/equipment model or archive-analysis action exists. The existing site investigation progress is a site preparation input, not a sect-owned archive action and not an artifact modifier.

This is a scope gate, not a rejection of the concept. Do not add a generic inventory schema, +2 Discovery, default-off UI, or artifact tables without first scoping a complete source-to-effect vertical slice. Reconsider after an approved canonical site/artifact origin and a concrete, server-authoritative record-analysis action are available. The personal one-slot constraint remains a good future limit; the proposal of two sect slots remains unapproved, and one active sect slot would be a simpler pilot if revisited. Artifact equipment must not alter permanent character growth. Tentative +2 and 10-15% effect targets remain unvalidated and are not implementation constants.

#### Sprint 19 Player-Facing Status Contract

- Show only Wisdom in the current development section. Distinguish a supported producer with no qualifying event (**No recorded development yet**) from a recorded value and from loading, stale, failed, or offline reads. Unsupported proposals are not rendered as rows or empty bars; explain them only in roadmap/product material, not as live character state.
- Do not expose raw numeric values as the primary display or present the bar as a probability, combat statistic, cultivation meter, or promised action bonus.
- Explain the latest change as `person + committed activity/outcome + source`; link only canonical IDs returned by the owner-scoped API.
- Keep personal story, current cultivation stage, relationships, and recent recorded moment ahead of the optional status detail in the existing dossier. No new standalone inventory/dashboard for deferred artifacts.
- Keep individual character growth, temporary item contribution, sect-wide capabilities, and Momentum separate. Momentum remains the sect's canonical runtime resource; no Resources or Luck character attribute.

#### Sprint 19 Implementation/Acceptance Handoff

1. Sprint 20 completes Discovery's database, balance, and attribution acceptance while preserving Wisdom compatibility.
2. Sprints 21-26 implement one real outcome/consumer slice at a time under the outcome-first decision, with positive, near-miss, rollback, replay, concurrency, and ownership tests. Missing gates defer the attribute, not its correctness checks.
3. Sprint 27 renders only supported API-returned development and actual contextual capabilities in the dossier. No empty bars, demo values, inferred bands, or specialization labels.
4. Do not start Azure staging or player studies; both remain deferred until all implementation sprints and the new UI are complete.
5. Artifact pilot is outside the committed implementation path pending its own origin-and-consumer design.

**Sprint 19 completion boundary:** repository source audit, Wisdom baseline, proposed attribution rules, consumer gates, artifact go/no-go, and UI truth contract are documented; the existing Wisdom panel's presentation-only follow-up is implemented. This completes the audit/draft and bounded UI work only. Product approval of expanded attribute scope is still pending; neither the seven-attribute set nor its gameplay value is approved, and no new producer, artifact support, player value, or expanded gameplay implementation acceptance is claimed.

**Verification evidence:** read-only code tracing of `domain/momentum/models.py`, `application/backend_services.py`, `application/agent_development_service.py`, `api/schemas.py`, `api/public.py`, `domain/sect/evidence.py`, `domain/expeditions/ruins.py`, `domain/sites/source_predicates.py`, `application/historical_site_projection.py`, `application/expedition_resolution_service.py`, `application/simulation_service.py`, and `application/worker_plane.py`; ORM search found no separate artifact inventory/equipment model. The Wisdom panel follow-up removes visible numeric totals/deltas, preserves canonical source links, clarifies repeat eligibility, and rejects inconsistent status/value pairs. Focused API/schema and dossier browser tests, frontend typecheck, and Ruff passed; the browser view was inspected at 390x844 and 1440x900. No gameplay rules, database schema, or growth behavior changed, and no database or Azure operation was performed.

**Status/value contract follow-up (2026-12-21):** Wisdom `not_started` requires a null value and `available` requires a non-null value. Backend and frontend validation reject mismatched pairs; the panel presents a failed read instead of falsely claiming no development. Valid response shape and growth behavior are unchanged. Focused API tests and dossier browser tests cover both mismatches and valid states.

**Exit:** Contracts are recorded; code implementation must still honor producer/consumer gates. No cloud or player validation is part of this sprint.

### Sprint 20: Verify Discovery Attribution, Database, and Balance

**Goal:** Finish Discovery's PostgreSQL, balance, and contribution-attribution acceptance. Preserve Wisdom's existing data, awards, ownership/privacy, and replay guarantees; its new research consumer belongs to Sprint 21.
**Depends on:** Sprint 19 review accepted; owner-approved Discovery purpose/consumer, canonical producer and committed outcome, eligible participant role, exact growth rule, and stable source identity.
**Status:** Local implementation, the owner-approved deterministic Discovery design, and PostgreSQL acceptance are complete on an isolated local target. The explicit player-designated investigator is the contribution contract, and the bounded 1.00-1.05 Discovery effect is accepted for this sprint. This is not empirical population/player-balance evidence; player validation remains deferred. Combat contribution is not used to select Discovery growth recipients. The frontend accepts Discovery but its dossier presentation remains deferred to Sprint 27. This is not seven-attribute completion.

| Task | Required work | Acceptance |
| --- | --- | --- |
| `LC-S20-00` | Run the candidate entry gate before code or migration work. Name exactly which additional attribute, if any, is in scope. | Discovery is bounded to successful artifact recovery at a committed expedition site. A player may explicitly designate one roster member as evidence investigator; only that same-sect initiator may receive growth. Combat power and roster presence do not establish investigation. |
| `LC-S20-01` | Generalize domain validation from Wisdom only for the approved candidate and no broader set. | Domain, ORM constraints, API schemas, and frontend types support exactly Wisdom and Discovery with 0-100 bounds. Unsupported keys reject explicitly; Wisdom formula/ruleset and existing valid response remain unchanged. |
| `LC-S20-02` | Define persistence and idempotency for the selected producer before changing ORM/migration. | Wisdom retains `(source_action_id, attribute_key)`. Discovery uses the canonical artifact-recovery event ID, with `(agent_id, attribute_key, source_event_id)` uniqueness for event-backed awards. Discovery rows require a null action ID; no dummy action IDs or generic source framework. |
| `LC-S20-03` | Add a forward-only migration and transaction-safe projection/write path for the approved candidate. | Existing Wisdom state/history is untouched. State and append-only growth record commit atomically with the owning producer; explicit participant/sect checks, row locking, duplicate delivery, retry, rollback, and concurrent same-source attempts have deterministic outcomes. No producer stub or passive award is added if its canonical outcome is not implemented. |
| `LC-S20-04` | Extend the owner-scoped development API and both runtime contracts. | Response contains only supported attributes; status/value pairs are internally consistent; source links resolve to canonical IDs; owner authorization precedes data exposure; response remains `private, no-store`. Current Wisdom data and provenance remain readable. |
| `LC-S20-05` | Update frontend types/schema to accept the exact approved response while keeping Sprint 27 presentation scope. | Unknown/unsupported attribute keys or malformed status/value/source payloads fail validation. Do not display a new attribute bar or empty placeholder before its producer is live and Sprint 27 authorizes its presentation. |
| `LC-S20-06` | Prove compatibility and isolation with focused tests. | Domain/API positive and near-miss tests cover bounds, actor/participant attribution, ownership, status/value invariants, and source identity. PostgreSQL tests cover populated Wisdom migration, rollback, retry/replay, concurrent duplication, and owner isolation. Frontend typecheck and contract/E2E checks pass. |
| `LC-S20-07` | Keep artifacts outside this sprint under the Sprint 19 gate. | No artifact tables, equip/activation APIs, UI, or stat effects; reconsider only after a separately approved origin/acquisition/custody/consumer design. |
| `LC-S20-08` | Review recovery attribution separately from combat contribution. | Persist an optional investigator assignment. The server records `recovery_investigation.status=completed` and the recovered artifact IDs only when a selected roster member's expedition successfully recovers artifacts. Growth requires that committed result and matching initiator provenance; assignment alone, failed attempts, and artifactless successes award nothing. Keep legacy v1 provenance readable and never rewrite old attribution. |
| `LC-S20-09` | Complete the disposable PostgreSQL matrix. | Apply 0056 after 0055 on populated Wisdom state; prove schema/FK parity, transaction rollback, duplicate replay, concurrent same-source and different-source awards, cap, and owner isolation. Record candidate/database revision. An unset URL or skipped test is not a pass; never mutate shared/unapproved targets. |
| `LC-S20-10` | Measure and approve the Discovery modifier. | Compare designated-investigator values 0/1/50/100, mixed/reordered rosters, both strategies, success/recovery thresholds, and rounding boundaries with identical other inputs. Prove 1.00-1.05 bounds, no effect outside profiled expeditions, and pre-award snapshots. Record actual result changes; formula tests alone do not establish balance approval. |

#### Discovery Vertical Slice and Remaining Gates (2026-12-21)

The selected slice supports only Wisdom and Discovery and reuses the event-backed expedition pipeline; it adds no artifact inventory/equipment model. New Discovery growth is `+1` per successful artifact-recovery event, capped at 100, under `discovery_designated_recovery_v2`; a capped outcome records no zero-gain row. The profiled-expedition effect uses only the explicitly assigned investigator's pre-award Discovery value (`multiplier = 1 + value / 2000`, bounded to 1.00-1.05), and persists the consumed investigator, value, and effect ruleset. The resolver commits a structured `recovery_investigation` completion with the recovered artifact IDs; the award writer and read API require that completed outcome, not the submission assignment alone. Other roster members' scores and combat power do not affect attribution. If no investigator is assigned, the expedition can record artifact recovery, but emits no Discovery growth event. Legacy `discovery_artifact_recovery_v1` records remain readable under their original combat-provenance contract; no historical rows are rewritten.

**Owner decision (2026-12-21):** Treat the selected roster member as the evidence investigator of record; do not claim the simulation independently observes which person physically found or identified the artifact. The server records completion only after a committed successful artifact recovery, binds the evidence to the exact recovered artifact IDs, and requires that investigator to be the same-sect event initiator. Accept the existing capped 1.00-1.05 modifier as the deterministic Sprint 20 candidate. This decision does not claim population balance, player comprehension, or retention evidence.

| Blocker / prerequisite | Disposition | Evidence or exact next requirement |
| --- | --- | --- |
| Unsupported attributes/fields were silently accepted by development response validators. | **Fixed.** | Backend and frontend reject unknown fields at development, Wisdom, and growth-record levels. A dossier receiving an unsupported attribute shows the established read error rather than rendering or silently accepting it. |
| Backend allowed out-of-range Wisdom, a changed/nonpositive cap, and boolean scores. | **Fixed.** | Read schemas enforce integer values in 0-100 and the fixed cap of 100; the frontend retains the same bounds. Consistent `not_started/null`, recorded zero, and capped values remain valid. |
| Growth records could claim a transition inconsistent with the persisted ledger constraints. | **Fixed.** | Both contracts require a previous value below 100, a positive gain, bounded new value, and `new_value = previous_value + gained_value`; backend also rejects empty ruleset versions. No growth formula, ledger identity, or historical row was changed. |
| Explicit investigator assignment, resolved outcome, and growth attribution. | **Owner-approved; PostgreSQL matrix passed locally.** | The owner accepts a player-designated roster investigator as the attribution contract; completion is recorded only for committed artifact recovery with matching evidence IDs and same-sect initiator provenance. This is a declared role, not a claim that the simulation independently detects an individual's physical action. The submission persists the optional investigator; the canonical artifact-recovery event carries the completed evidence object. Assignment alone, failure, or no recovered artifact produces no award. Migration 0056 adds the nullable submission input. |
| Legacy Discovery records and active award/effect rulesets. | **Compatibility and migration/replay proof passed locally.** | New awards use `discovery_designated_recovery_v2` and effects use `discovery_expedition_investigator_v2`; historical v1 rows retain their prior combat-provenance read validation. The migrated PostgreSQL integration matrix and focused compatibility tests passed; no retroactive attribution rewrite is performed. |
| Combat power as Discovery contribution. | **Removed from new-award attribution and validated locally.** | Combat power remains an input to expedition resolution, not evidence that a character identified/recovered an artifact. PostgreSQL and focused tests cover the explicit investigator provenance, actor role, ownership, replay, and committed event evidence. |
| Strength, Endurance, Exploration, Perception, Survival sources and consumers. | **Still blocked.** | Existing generic training is not a measured physical result; no sustained-effort completion, unfamiliar-route novelty, explicit clue detection, or successful hazard-response outcome is available. Implement each smallest legitimate gameplay action/outcome first, with participant facts and a specific consumer; do not infer from names, injuries, attendance, or prose. |
| Discovery gameplay weight/balance evidence. | **Deterministic candidate accepted; empirical balance remains unmeasured.** | The owner accepts the capped 1.00-1.05 modifier for Sprint 20. Tests cover values 0/1/50/100 for both strategies, selected-vs-other roster values and order, both strategy success crossings, and a near-threshold rounding case. Sample threshold cases change effective power 86.4→90.72 (grouped) and 85.785→90.07425 (split), crossing the 90% recovery threshold and changing artifact recovery. These deterministic results do not imply population balance or player acceptance; player studies remain deferred. |
| Migration compatibility, concurrency, rollback, and PostgreSQL replay proof. | **Passed on isolated local PostgreSQL 16.** | On a fresh temporary database, migration to 0055 was followed by the populated-Wisdom upgrade test to 0056 (1 passed); the remaining historical-site and Discovery integration matrix passed on 0056 (28 passed, none skipped). Coverage includes replay, rollback, cap, owner isolation, exact investigation provenance, and concurrent same- and different-source awards. This is local engineering evidence, not staging or production evidence. Migration 0056 remains additive and nullable. |
| Artifact origin, custody, equipment, and action consumer are absent. | **Intentionally deferred, not fixed.** | Preserve the Sprint 19 artifact gate. Recovery evidence alone is not inventory or an effect consumer; a separate approved end-to-end slice is required. |
| `Resources` as a permanent character attribute. | **Not added.** | Repository policy identifies Momentum as the sect's canonical runtime resource; the game-design resource list is sect-level (Momentum, reputation, knowledge, supplies, territory influence). No character-level Resources attribute or source/consumer is defined. Keep it out of the character ledger pending a separate domain decision. |
| Real staging and player validation. | **Deferred by the existing user decision, not passed.** | These remain final acceptance gates after implementation/UI work. No cloud writes, deployment, feature enablement, or player study was performed. |

**Local verification (2026-12-21):** 82 focused domain/application/API tests pass; Ruff passes; frontend typecheck passes; all five historical-sites Chromium E2E tests pass. An isolated temporary PostgreSQL 16 cluster was bound to loopback and a new `wuxia_sprint20_acceptance` database. Migration to 0055, populated-Wisdom migration to head, and the current-head integration matrix passed (29 total; 0 skipped); the verified head is `2026_12_21_0056`. The database was not shared with or connected to staging/production. The existing deterministic balance matrix and owner decision are recorded above; no population/player study or deployment acceptance is claimed.

**Candidate identity:** The tested code baseline is commit `60e2b5a14d7d98244d28851ee1b332607312e853`, plus the uncommitted `tests/integration/test_historical_sites_postgres.py` patch with SHA-256 `a1167bdb69f96a3747c3576d5e6c1e5f794fee57de18f981e8f549c052209da5`. This identifies the exact code/test candidate used for the local verification above; the sprint-plan documentation edits are excluded from that code/test fingerprint. Database revision: `2026_12_21_0056`.

**Re-entry and sequencing:** Discovery's database, deterministic balance, and attribution gates are closed for local engineering acceptance. Player/population balance and staging/release validation remain deferred and are not passed. Sprint 21 adds Wisdom's research consumer; Sprints 22-26 add the missing outcome slices individually. Discovery is backend-readable now, but keep its new dossier presentation hidden until Sprint 27.

#### Sprint 20 Implementation Sequence

1. **Gate and source boundary:** Keep Discovery limited to committed successful artifact recovery and an explicitly selected, rostered investigator; never award from combat power, submissions, or generic discovery labels.
2. **Implement and verify the vertical slice:** The domain rule, source facts, event-backed ledger identity, transactional growth, expedition consumer, owner-scoped API, and runtime validation are implemented. Preserve Wisdom unchanged.
3. **Prove database behavior:** Apply the migration chain through 0055 on a fresh temporary PostgreSQL 16 database; seed Wisdom, upgrade through 0056, then verify Discovery award/replay, rollback, concurrent same-source and distinct-source, cap, and owner-isolation cases. **Complete locally (29 passed, 0 skipped).**
4. **Review and measure:** The owner-approved contract treats the selected roster member as investigator of record only after committed artifact recovery. The deterministic 1.00-1.05 effectiveness matrix is accepted for this sprint; player/population validation remains deferred and historical awards remain unchanged.
5. **Continue incrementally:** Add Wisdom's consumer next, then individual outcome slices. Keep dossier bars deferred to Sprint 27; no staging/cloud writes/player study here.

**Exit:** Sprint 20's local engineering and owner-design gates pass on the tested worktree, including the migration and PostgreSQL matrix. This is not staging, production, or player-study acceptance. Other attributes remain unavailable until their own producer, contributor, growth, consumer, and replay tests exist.

### Sprint 21: Make Wisdom Matter in Research Scheduling

**Goal:** Use existing Wisdom to reduce the server-authoritative eligibility duration of a newly scheduled research action, without changing Wisdom progression or inventing research rewards.
**Priority / status:** P0, implemented locally with isolated PostgreSQL verification; default-off. The user-provided formula and safeguards define the implementation contract. An explicit rollout decision is still required to enable the setting outside local tests; staging/player acceptance is not claimed.
**Depends on:** Sprint 20 acceptance. Preserve the existing assigned-research lifecycle, source evidence, action idempotency, and worker boundary.

| Task | Required work | Acceptance |
| --- | --- | --- |
| `LC-S21-01` | Confirm the existing duration baselines, schedule commit boundary, assigned-actor validation, and effective worker cadence before implementation. | Current baselines are 15 minutes (sect age through day 7), 4 hours (days 8-13), and 12 hours (day 14+). Worker defaults and deployment workflow wiring use a 2-second poll interval; measure actual eligibility-to-completion lag locally and do not equate saved duration with guaranteed wall-clock savings. |
| `LC-S21-02` | Apply the bounded Wisdom calculation exactly once in the existing research scheduling transaction. | For a valid pre-award Wisdom value `W` in 0-100, calculate `effective_seconds = ceil(base_seconds * (2000 - W) / 2000)` with integer arithmetic. Maximum reduction is 5%. Persist an immutable snapshot/audit object and derive the authoritative `expected_return_at` from the effective duration. |
| `LC-S21-03` | Carry committed calculation facts through the existing completion worker and canonical event. | The worker uses persisted `expected_return_at`; it never rereads Wisdom or recalculates. Completion, research evidence, and the unchanged Wisdom growth remain atomic. Old actions/events without the new audit object remain readable and keep their original timestamps. |
| `LC-S21-04` | Expose truthful owner-scoped scheduled/completed feedback and verify compatibility. | Show saved/effective duration and the submitted-time Wisdom input for new schedules; distinguish eligibility from actual worker completion and link completed outcomes to their canonical source. Keep polling after transient status-read failures until a terminal state is received. Test flag-off, missing/zero Wisdom, no assignment, legacy records, ownership, rounding, replay, response loss, transient status-read failure, rollback, and concurrency. Keep the effect default-off and separate from the research-focus flag. |

**Demo / exit:** With the setting enabled in a local test configuration, compare otherwise identical assigned research schedules at Wisdom 0/60/100 and show their persisted eligibility timestamps and source-linked explanations. Prove worker completion cannot occur before the persisted timestamp, retries do not recalculate or add growth, and old schedules remain unchanged. No staging, player validation, or default-on release is implied.

#### Sprint 21 Implementation Plan (2026-12-21)

**Repository-grounded lifecycle:** `SectActionService.execute_action` in [backend_services.py](../../src/wuxia/application/backend_services.py) validates an optional same-sect actor, spends Momentum, computes the era-dependent duration, and persists `expected_return_at` plus the response payload. The current payload is stored in the existing `sect_action_idempotency.response_payload` JSONB column. `SQLAlchemySectActionIdempotencyRepository.complete_due` in [repositories.py](../../src/wuxia/infrastructure/database/repositories.py) selects rows whose persisted `expected_return_at <= now`, creates the scheduled research event and initiator, and records the actual worker `completed_at`. [worker_plane.py](../../src/wuxia/application/worker_plane.py) runs evidence projection and existing Wisdom growth in the same transaction. The completion event's `occurred_at` currently uses the expected-return time while the row's `completed_at` records actual processing time; keep UI wording precise and preserve existing event chronology semantics.

The worker's default poll is 2 seconds (`worker_poll_seconds`); deployment workflow configuration also sets `WORKER_POLL_SECONDS=2`. This is the configured interval, not a completion-time guarantee: backlog and processing latency can add delay. At Wisdom 100, the formula saves 45 seconds from 15-minute research, 12 minutes from 4-hour research, and 36 minutes from 12-hour research (22.5, 360, and 1080 nominal poll intervals respectively). At Wisdom 60, 4-hour research saves 7 minutes 12 seconds and becomes eligible after 3 hours 52 minutes 48 seconds. Validate actual worker lag locally; if cadence/load makes those deltas ineffective, report the measured issue and recommend only the smallest compatible scheduling adjustment.

**Calculation contract:** Read only an authoritative stored Wisdom integer in `0..100`; reject booleans and invalid persisted values. Missing state maps to zero for calculation and is recorded as missing; an existing zero is recorded as zero. For integer `base_seconds > 0`, calculate:

```text
wisdom_input = recorded_value if state exists else 0
effective_seconds = (base_seconds * (2000 - wisdom_input) + 1999) // 2000
saved_seconds = base_seconds - effective_seconds
```

This is ceiling division to whole seconds; it never grants more than the 5% maximum reduction. Use the existing base durations without floats or a new scale. Bound duration input to the currently supported schedule range (15 minutes through 12 hours), and test minimum, maximum, non-divisible values, and result validity before timestamp addition. Do not add a generic arbitrary-duration API.

**Committed audit object:** For each newly scheduled research action, persist a server-generated `research_timing_effect` object in the existing action response payload, containing:

```json
{
  "ruleset_version": "wisdom_research_duration_v1",
  "effect_enabled": true,
  "effect_applied": true,
  "researcher_id": "canonical assigned agent UUID",
  "wisdom_snapshot": 60,
  "wisdom_state": "recorded",
  "base_duration_seconds": 14400,
  "effective_duration_seconds": 13968,
  "saved_duration_seconds": 432,
  "reduction_basis_points": 300
}
```

`wisdom_state` distinguishes `recorded` (including recorded zero), `missing` (assigned actor has no state row), and `unassigned`; for missing/unassigned cases the snapshot is null and timing remains baseline. `effect_enabled` snapshots the server setting; `effect_applied` is true only when the setting is enabled and whole-second rounding actually shortens eligibility. When disabled, still record the flag state and applicable snapshot, but set `effect_applied=false`, reduction to zero, and effective duration to base. The basis-point field is the nominal reduction derived from the committed Wisdom value when enabled; saved seconds remain the authoritative realized benefit after rounding. The containing idempotency row is the canonical action identity; do not add a competing action ID or expected timestamp to this object. The existing `expected_return_at` column remains authoritative for eligibility. No client-supplied Wisdom, modifier, or duration is accepted. Copy this immutable object into the canonical completion event context. The existing action `response_payload` and event context are JSONB, so no new table or column is expected; add a forward-only migration only if an implementation test proves the existing structures cannot preserve the required contract. Legacy schedules lacking the object remain on their persisted baseline and remain readable.

**Implementation order:**

1. **Confirm cadence and source behavior (`LC-S21-01`).** Keep the source facts above in tests and implementation notes. Exercise baseline timings, configured polling, due-row backlog behavior, and `expected_return_at` versus actual `completed_at`. Avoid changing polling infrastructure unless measured local evidence shows the effect is not meaningful.
2. **Add the default-off setting and pure calculation (`LC-S21-02`).** Add a server setting using the existing settings/feature-flag pattern, proposed `WISDOM_RESEARCH_EFFECT_ENABLED=false`. Do not reuse `RESEARCH_FOCUS_ENABLED`, which gates player-declared context only. Add a pure integer-seconds helper and boundary tests; do not alter the existing Wisdom growth formula.
3. **Snapshot and schedule atomically (`LC-S21-02`).** In the existing action transaction, retain sect ownership and assigned-research validation. For an assigned researcher, lock the actor row and then the Wisdom state row in the same order used by the growth writer, including when the state row is absent; compute from the pre-award snapshot. If unassigned, missing, zero, or disabled, use exact baseline timing. Persist the audit object and derive both the idempotent response payload and `expected_return_at` once. The existing idempotency request hash must remain byte-for-byte compatible: do not include Wisdom, flag state, or calculated duration.
4. **Carry facts through completion (`LC-S21-03`).** The worker reads due rows only by their already committed `expected_return_at`; it must not recompute the modifier, re-read Wisdom, or apply a second reduction. Copy the persisted audit object into the canonical event. Preserve event/action IDs, initiator provenance, research focus, event/evidence/wisdom-growth transactionality, and old schedule behavior. A flag change after commit affects only new schedules.
5. **Expose honest owner-scoped feedback (`LC-S21-04`).** Extend the existing action and lifecycle schemas only as needed for the optional audit object. In Daily Decisions distinguish scheduled eligibility from worker-committed completion. Show base duration, Wisdom snapshot/status, benefit, saved time, and effective duration for new records; at Wisdom 60 and 4 hours, show 3%, 7m12s saved, and 3h52m48s effective. Never imply a pending action has completed. For completed results link the canonical event and distinguish persisted eligibility from actual `completed_at`. For legacy records with no audit object, omit modifier claims rather than inventing evidence. Keep owner-scoped `private, no-store` behavior and existing response-loss retry handling; no dossier redesign or offline mutation queue.
6. **Verify and record (`LC-S21-04`).** Run focused formula, scheduling, worker, API, and frontend tests, followed by migrated disposable PostgreSQL verification. Record exact commands, candidate identity, database revision, pass/skip counts, and remaining gates. No staging, deployment, or player validation is part of this sprint.

**Required acceptance cases:**

- Formula: Wisdom 0/1/50/100, missing state, minimum/maximum supported duration, non-divisible whole-second ceiling, invalid/bool/out-of-range persisted values, unsupported duration rejection, no overflow at the maximum supported duration, and no floating-point arithmetic.
- Eligibility: non-research actions and unassigned research remain unchanged; whole-second duration addition preserves the original schedule timestamp precision.
- Scheduling: flag on/off, assigned/unassigned research, invalid and foreign-sect actors, same-transaction Wisdom snapshot, concurrent growth/scheduling, duplicate key, and no additional Momentum spend.
- Completion: persisted deadline blocks early processing; later flag or Wisdom changes do not recalculate; exact committed facts reach the canonical event; duplicate worker delivery/replay cannot add time reductions, events, or growth.
- Compatibility: exact legacy request hashes, committed same-key replay after flag changes, response loss/retry, existing scheduled rows without audit fields, unchanged research focus, Wisdom growth/source history, and Discovery behavior.
- Database: atomic Momentum/action/audit/eligibility persistence, rollback, row-lock/concurrency ordering, migration/schema compatibility, owner isolation, and concurrent same-key submission using an explicitly disposable migrated PostgreSQL target.
- Frontend/API: scheduled versus completed states, correct integer duration formatting, absent/legacy/disabled audit behavior, malformed audit rejection, source links, private/no-store response, and no invented Knowledge/clue/research-achievement reward.
- Cadence: with a controlled clock, test just-before, at, and after the committed eligibility timestamp; compare actual `completed_at - expected_return_at` with the configured 2-second polling interval and report any local backlog separately.

**Completion boundary and report:** Mark only what evidence proves: `IMPLEMENTED LOCALLY`, `DATABASE VERIFIED`, `STAGING VERIFIED`, and `PLAYER VALIDATED` are separate states. Local acceptance requires higher Wisdom to move server eligibility earlier, capped at 5%; immutable pre-award facts; no change to growth, Momentum, ownership, replay, or historical records; truthful source-linked feedback; and passing targeted tests plus disposable PostgreSQL verification. Report lifecycle findings, formula/rounding, worker cadence, changed files, persistence/API/frontend changes, Wisdom regression, replay/concurrency, database status, candidate/database revision, and remaining gates. Staging/player validation and Sprint 27 dossier work remain deferred and not passed.

#### Sprint 21 Implementation/Acceptance Handoff (2026-12-21)

**Disposition:** `IMPLEMENTED LOCALLY` and `DATABASE VERIFIED`. `WISDOM_RESEARCH_EFFECT_ENABLED` remains false by default. `STAGING VERIFIED` and `PLAYER VALIDATED` are not passed.

- The pure integer timing rule lives in [research_timing.py](../../src/wuxia/domain/agents/research_timing.py). Scheduling snapshots owned actor/state under transactional locks; worker completion validates and copies the immutable audit without recalculation. Strict action/lifecycle response contracts expose the evidence, enforce actor/deadline consistency, and retain private/no-store behavior. Wisdom growth, Momentum cost, Discovery, legacy action hashes, and historical records remain compatible.
- Daily Decisions renders recorded/missing Wisdom and base/effective/saved duration from server evidence only. Pending schedules are not outcomes; completed receipts link their canonical source and show actual worker completion separately. Legacy records omit unsupported benefit claims.
- Persistence reuses the existing action JSONB payload, event context, and eligibility column. No migration or new table was required.
- Backend verification: **189 tests passed** across character development, Momentum, founding-choice scheduling, scheduled evidence, research focus, development writer, worker, action API, development API, and tenant-isolation tests. Focused Ruff and `git diff --check` passed.
- Frontend verification: `cd frontend && npm run typecheck` passed. `PLAYWRIGHT_PORT=13521 npx playwright test tests/e2e/smoke.spec.ts --project=chromium --workers=1 --grep 'research timing contract|research actor selection'` passed **6 tests**, and the same selector with `NEXT_PUBLIC_RESEARCH_FOCUS_ENABLED=true` passed **6 tests**. Cases cover malformed contracts, scheduled/completed/disabled/missing/legacy feedback, same-key response-loss retries, canonical links, and mobile/desktop viewports. Mocked browser proof is not live transport-loss proof.
- PostgreSQL verification: a fresh isolated loopback PG16.16 database migrated from empty to `2026_12_21_0056`. **27 tests passed, 0 skipped**: timing/deadline/replay (16), malformed audit rollback (3), concurrent state writers including absent state (2), transactional growth/rollback (1), ownership/cap (1), and existing action-idempotency matrix (4). The temporary cluster was stopped and removed; no shared service, staging, or production database was mutated.

**Controlled-clock cadence evidence:** At Wisdom 100, 900/14400/43200-second baselines became 855/13680/41040 seconds (45/720/2160 seconds saved). Each case refused completion one microsecond before eligibility and persisted completion at eligibility or two seconds afterward. This proves persisted deadline behavior and controlled 0/2-second processing lag, not autonomous polling or load performance. No infrastructure/cadence change was made.

**PostgreSQL reproduction selectors:** After explicit disposable-target approval, matching database URLs, expected database/schema checks, and migration to the required revision, run:

```bash
.venv/bin/pytest \
  tests/integration/test_auth_abuse_postgres.py::test_research_timing_committed_api_replay_and_controlled_worker_deadline \
  tests/integration/test_auth_abuse_postgres.py::test_audited_research_completion_rejects_corruption_atomically \
  tests/integration/test_auth_abuse_postgres.py::test_research_snapshot_serializes_concurrent_state_writer \
  tests/integration/test_auth_abuse_postgres.py::test_assigned_research_growth_is_transactional_replay_safe_and_owner_scoped \
  tests/integration/test_auth_abuse_postgres.py::test_research_wisdom_rejects_foreign_actor_and_skips_unassigned_or_capped_growth \
  tests/integration/test_sect_action_idempotency_postgres.py -q
```

**Candidate identity:** Base commit `60e2b5a14d7d98244d28851ee1b332607312e853` plus the tracked source/test/frontend/guidance worktree patch, SHA-256 `c12308f52e45dfc4b8b42e1adc9ddb828d6c406741465a3db205515fd4c30225` (generated with `git diff --binary -- src tests frontend .github`), and the added `src/wuxia/domain/agents/research_timing.py`, SHA-256 `3cd4969266d9eff5dc935beba909af4ea2a1188e883bd70e43591bc565d20386`. Documentation edits are excluded from this code/test fingerprint. Database revision: `2026_12_21_0056`. No commit, push, deployment, or feature enablement was performed.

**Remaining gates:** An actual transport-response-loss injection with the new timing effect and autonomous worker load/cadence measurements are not claimed; committed same-key receipt replay and mocked browser response-loss recovery are verified. Rollout/default-on approval, staging, and player/population validation remain separate deferred acceptance work. Sprint 27 still owns the dossier integration.

### Sprint 22: Authoritative Route Traversal and Exploration

**Goal:** Build the first new complete attribute slice around a reachable traversal of an authored route, not expedition attendance.
**Priority / status:** P1, `IMPLEMENTED LOCALLY` behind default-off route flags. Initial PostgreSQL acceptance passed at `0057`; the `0058` foreign-source regression retest is pending. Focused backend, frontend typecheck, and browser checks pass. Staging, player validation, balance/feature enablement, and release gates remain deferred and not passed.
**Depends on:** Sprint 21 shared contract; approved route inputs, per-agent familiarity scope, traversal result, growth rule, and consumer.

| Task | Required work | Acceptance |
| --- | --- | --- |
| `LC-S22-01` | Extend the owning journey/expedition flow with stable authored routes and familiarity. | Persist route identity, traversability, explicit selected participants, and access/ownership rules. Novelty comes from committed per-agent familiarity, never a client boolean, prose, or site creation. No automatic historical-site creation. |
| `LC-S22-02` | Add reachable submission-to-worker traversal resolution. | Committed completion records route/outcome IDs, actual traversers, verified novelty, inputs, and result. Failed/pending/blocked traversals do not establish completion/familiarity. Outcome, familiarity, outbox, and growth share a transaction. |
| `LC-S22-03` | Connect Exploration growth and one bounded route consumer. | Approve concrete route effectiveness or cost behavior and record pre-award inputs/actual results. Only novel qualifying traversers gain; known routes may consume capability without novelty growth. Stable identity/locking prevents repeated or concurrent novelty awards. |
| `LC-S22-04` | Extend exact ledger/read contracts and existing route/result feedback. | Owner sees route, qualifying novelty, source, and actual effect. Test first/repeat/mixed-familiarity rosters, foreign actors, failed/pending results, concurrent first visits, cap, rollback, and replay. No map framework or unsupported dossier bars. |

**Demo / exit:** Complete a new route, inspect attributed growth and effect, revisit without novelty growth, and retry safely. The producer is reachable gameplay, not a test-only event writer.

#### Sprint 22 Implementation Plan (2026-12-21)

**Scope:** Deliver one authored route through the existing owner-selected expedition journey: route read/selection -> durable submission -> worker traversal -> canonical traversal result -> per-agent familiarity and Exploration growth -> owner-scoped feedback. Preserve existing expeditions without route data. Do not implement a map framework, automatic site creation, artifact equipment, Perception detection, Survival responses, Strength combat, or Sprint 27 dossier bars.

**Implementation anchors at Sprint 22 start:** [ExpeditionSubmissionORM](../../src/wuxia/infrastructure/database/orm/expedition_submissions.py) persisted the selected leader/roster, player-scoped idempotency key/hash, and pending/resolved expedition receipt, but had no route identity, traversal lifecycle, or per-agent familiarity. [ExpeditionResolutionService](../../src/wuxia/application/expedition_resolution_service.py) claims pending submissions with `FOR UPDATE SKIP LOCKED` and requires persisted site/profile/participant facts before materializing outcomes. Traversal is integrated into the existing worker journey without treating the ruin resolver's result as route completion. At the start of Sprint 22, [character_development.py](../../src/wuxia/domain/agents/character_development.py) and [agent_development.py](../../src/wuxia/infrastructure/database/orm/agent_development.py) supported Wisdom and Discovery only; the growth-source check excluded Exploration. The migration baseline was `2026_12_21_0056`; Sprint 22 adds forward-only migrations `2026_12_21_0057` and `2026_12_22_0058`.

**Design gate before implementation (`LC-S22-01`):**

- Approve one persistent, authored route linked to an existing eligible site, with stable identity, versioned inputs, positive base traversal duration, explicit traversability, and an authorized authoring/provisioning path. The route is not a historical-site producer. Missing/unsupported route facts leave traversal unavailable; do not infer terrain or access from names/prose.
- Novelty is scoped to `(agent_id, route_id)`, across submissions, not to roster, request, expedition, or profile version. Cosmetic route revisions never reset familiarity. Define access at submission and completion, roster eligibility, and how an unavailable route blocks rather than succeeds.
- **Implemented numerical pilot, not balance/release approval:** At the user's direction to implement this plan, the proposed rule was used behind default-off flags: Exploration is an integer in `0..100`; one first successful traversal of a route grants `+1`, capped at 100. Pre-award Exploration reduces each traverser's eligibility duration by at most 5%, using `(base_seconds * (2000 - exploration) + 1999) // 2000`. Missing state means zero with explicit missing provenance. For grouped traversal, eligibility is the maximum of participants' effective durations; the server persists each input and the group-duration saving. High Exploration on a non-limiting participant is not presented as shortening the group schedule. Known routes may use the consumer but grant no novelty growth.
- These values remain a pilot, not inherited balance approval from Wisdom or Discovery. Keep the rollout disabled until the separate product/release decision; if a different consumer is selected, revise the rule and acceptance matrix rather than adding another consumer.
- A successful traversal and later ruin investigation are separate outcomes. A failed investigation does not erase an already committed traversal, but an expedition receipt, pending traversal, blocked route, or failed traversal never establishes familiarity. Do not award Exploration for attendance, arrival labels, combat, artifact recovery, or an entire roster without explicit actual-traverser provenance.

**Implementation sequence:**

1. **Persist route and source identities (`LC-S22-01`).** Add the smallest route/profile and familiarity persistence needed, plus optional route selection and a traversal lifecycle on the existing expedition submission. Keep stable route IDs separate from profile versions. Snapshot the accepted route inputs, explicit traversers, pre-award capability, ruleset version, and eligibility deadline at the scheduling boundary. Extend player-scoped request hashing only for route-bearing requests; preserve old hashes and exact committed retries. Do not backfill legacy submissions as successful traversals.
2. **Build the deterministic resolver (`LC-S22-02`).** Validate authored route/access and explicit same-sect participants; calculate the approved duration once and persist it. The worker never recalculates a committed deadline or capability snapshot. Before eligibility, leave the traversal pending. At the boundary, revalidate required ownership/access, then record success/failure/blockers with a stable canonical event identity, actual traversers, route/profile references, expected eligibility and actual completion time. Do not resolve the containing expedition solely because traversal completed.
3. **Commit familiarity and growth atomically (`LC-S22-03`).** On successful traversal only, claim first familiarity per agent/route, record its source event, and award qualifying Exploration with pre/post values and the approved ruleset. Serialize participant/state updates in stable agent-ID order and enforce a database uniqueness boundary on familiarity: two concurrent first visits may both complete but only one establishes novelty/growth for the same person/route. Preserve a familiarity record even at cap, where no positive growth row is created. Outcome, familiarity, positive growth, and outbox must commit or roll back together.
4. **Extend exact contracts (`LC-S22-04`).** Add Exploration to domain validation, ORM and forward-only migration checks, event provenance validation, and the owner-scoped development read. Extend the growth-source constraint deliberately for event-backed Exploration without weakening Wisdom action-source or Discovery event-source checks. Preserve the existing event-based replay index and add any route-specific uniqueness needed; verify both migrated schema and ORM parity. Older records remain readable; no arbitrary attribute keys or generic event labels qualify.
5. **Expose the reachable player flow (`LC-S22-04`).** Extend the existing expedition API, BFF schemas/hooks and result screen with eligible authored route selection and explicit selected participants. Show submitted/pending, blocked/failed, and canonically completed traversal separately from the ruin investigation outcome. Feedback lists actual traversers, first/known familiarity, pre-award input, realized duration effect, and canonical source IDs. Keep private route/familiarity/status reads online-only and uncached; offline mode remains read-only. Do not derive novelty, durations, or growth in React.
6. **Prove compatibility and close locally.** Use a separate default-off traversal rollout switch, compatible with the existing history gate. Disabling new route submissions must not prevent exact committed retries or draining already accepted traversals. Run the focused matrix below; keep Wisdom, Discovery, legacy expeditions, and historical-site provenance unchanged. Update owning API/architecture documentation and frontend/ops agent/skill guidance with the implemented contracts.

**Focused verification matrix:**

| Boundary | Required proof |
| --- | --- |
| Pure rules | Approved min/max and non-divisible durations; Exploration 0/60/100; missing/invalid values; actual group-saving versus per-person nominal saving; cap |
| Attribution | First route, repeat route, different route, mixed familiar/novel roster, excluded/non-traversing member, foreign actor; route version changes do not reset novelty |
| Lifecycle | Reachable authenticated submission -> normal worker path -> canonical traversal event; no early completion; blocked/failed/pending traversal grants nothing; traversal success is distinct from expedition investigation success |
| PostgreSQL | Upgrade from 0056 preserving Wisdom/Discovery; ORM/check/index parity; concurrent first visits and overlapping rosters; event/outbox/familiarity/growth rollback; replay and one-award uniqueness |
| Transport and UI | Lost submission response with exact retry; initial status-read failure then completion; truthful pending/blocked/completed feedback; owner isolation; no private offline cache or mutation queue |
| Rollback compatibility | Flag-off baseline unchanged; legacy submissions/hash replay unchanged; accepted route submissions drain without recomputation after new submissions are disabled |

Use `.venv/bin/pytest` for focused domain/application/API tests and an explicitly approved isolated disposable PostgreSQL database for destructive integration verification. Run frontend typecheck and the route-selection/result browser slice. Do not use shared database writes or claim an intercepted browser response proves the real worker path.

**Local implementation evidence (2026-12-22):** Focused backend API/domain and worker-plane tests passed together (**107 passed**), including route-drain coverage for both history-enabled and history-disabled cycles; Ruff passed on the database fixes and tests. Frontend typecheck passed previously. Default-off API-contract/historical-site browser selection passed (**8 passed, 1 route test skipped**); the opt-in route traversal browser test passed (**1 passed**) and checked pending-to-completed feedback plus offline hiding at mobile/desktop widths. The latest migration head is `2026_12_22_0058`; its PostgreSQL acceptance remains pending.

**PostgreSQL acceptance closeout (2026-12-22):** At the user's direction, a fresh isolated loopback PostgreSQL 16.16 cluster was created; no existing/shared service or staging database was used. It migrated from empty to `2026_12_21_0056`, then the populated-upgrade test migrated to `2026_12_21_0057` and preserved Wisdom/Discovery state and the existing Discovery ledger exactly. **13 tests passed, 0 skipped**: populated upgrade (1), first/repeat traversal (1), cap and just-before/at-deadline (2), blocked route/foreign roster with no award (2), failure after outbox enqueue with atomic rollback and single retry/replay (1), migrated schema/default/index/constraint-name parity (1), migrated duration and receipt-shape checks (2), authenticated submission and exact receipt replay through the normal worker with new submissions/history projections disabled (1), and concurrent first/overlapping-roster visits with one award per agent (2).

The live checks exposed and fixed an unbalanced traversal-shape constraint in migration/ORM, growth insertion preceding its required event row, and the missing canonical site-source causation link. The owning ORM also now preserves migrated defaults and foreign-key names. The worker-path case verifies the immutable eligibility snapshot and a canonical event/outbox, while the enclosing expedition remains independently pending. This is controlled-clock local persistence/ASGI evidence, not autonomous polling/load proof or actual socket-response-loss injection. The isolated clusters were stopped and removed. Product balance/rollout approval, staging, player validation, and release readiness are not claimed; both route flags remain default-off.

**Shared-site route finding follow-up (2026-12-22):** Route listing, creation, and route-bearing expedition submission now require the canonical site source to belong to the requesting sect. Regional/world visibility alone no longer permits a cross-sect causal parent; the API returns `CROSS_SECT_ROUTE_PROVENANCE_UNSUPPORTED` while preserving site visibility for non-route use. Migration `2026_12_22_0058` permits a durable terminal blocked receipt without a traversal event when no same-sect canonical date/source exists; the worker does not infer a date or enter retry/dead-letter cycling. Existing rows already in dead-letter state remain subject to explicit operational repair/replay. Added `test_authored_route_regional_foreign_source_is_rejected_and_blocked` to the PostgreSQL suite, covering API rejection and that defensive worker path, plus a focused API rejection test. Focused API/domain/worker tests pass (**35 passed**), Ruff and frontend typecheck pass, and the opt-in Playwright route/shared-site regression passes (**1 passed**); offline migration SQL rendering succeeds. PostgreSQL was not configured in this environment, so the new integration test was skipped; the earlier 13-test PostgreSQL result predates this guard and does not verify it.

**Reproduction on explicitly approved disposable targets:** First migrate a fresh target to `2026_12_21_0056` and run `.venv/bin/pytest tests/integration/test_historical_sites_postgres.py::test_sprint22_migration_preserves_populated_development -q`; that test upgrades through `0057` to `0058`. Then run `.venv/bin/pytest tests/integration/test_historical_sites_postgres.py -k authored_route -q`. Both stages require matching `DATABASE_URL`/`POSTGRES_INTEGRATION_URL`, the expected database/schema variables, and `POSTGRES_INTEGRATION_DESTRUCTIVE_APPROVAL=approved`. Do not run the complete historical-sites file in this target: older fixtures require earlier revisions and some legacy fixtures rebuild tables.

**Local exit / handoff:** All four task IDs require the approved rule, a reachable route source and API-to-worker producer, canonical source-linked traversal, exactly-once per-agent familiarity/growth, one demonstrable bounded consumer, compatible reads/UI, and the focused matrix. Report actual commands/results and unresolved blockers; a proposal or test-only route writer is not completion. Sprint 23 may then extend the committed traversal with authored detection facts. Player studies, real staging provisioning/deployment/load rehearsal, feature enablement and release acceptance remain deferred, not passed.

### Sprint 23: Source-Backed Clue/Hazard Detection and Perception

**Goal:** Resolve a source-backed site-origin clue or explicitly active passage hazard in route traversal and attribute it to the actual detector, only with canonical source-authored difficulty. Detection never implies mitigation.
**Priority / status:** P1, locally implemented default-off explicit producer, source validation, API, worker and UI. Valid canonical difficulty enables reachable authoring/attempts; missing/inactive/mismatched sources fail closed. Existing accepted snapshots still drain without recomputing rules. No automatic hazard producer caller exists. Isolated PostgreSQL hazard/API/migration acceptance passed; product/balance and staging/player/release gates remain open.
**Depends on:** Sprint 22 flow; exact same-sect canonical site-origin facts; an approved server-authored detection difficulty and growth rule.

| Task | Required work | Acceptance |
| --- | --- | --- |
| `LC-S23-01` | Define authoritative clue inputs and resolution. | A same-sect canonical site-origin fact and its source-authored approved difficulty supply the clue and deterministic detectability. Client thresholds, prose, and hazard inference are rejected. Record detector, subject/outcome identity, confirmed/missed status, and inputs. |
| `LC-S23-02` | Consume Perception and award qualified growth. | Pre-award capability changes an approved bounded detection threshold/output. Only confirmed eligible detections award under the approved repeat rule; misses and another agent's detection grant nothing. Detection does not imply Discovery recovery. |
| `LC-S23-03` | Commit outcome/outbox/growth and authorized feedback atomically. | Existing result surfaces distinguish confirmed fact, missed/unknown state, detector, and actual effect. Undetected private facts do not leak in previews, errors, or offline caches. |
| `LC-S23-04` | Verify deterministic and privacy behavior. | Positive/near-miss, threshold, duplicate detection, competing detectors, foreign actor, rollback, concurrent/replay PostgreSQL cases pass. AI/narrative never selects facts or detectors. |

**Demo / exit:** Invoke the explicit canonical source command with structured difficulty, author a route using only `detection_kind`, select a rostered investigator, and inspect committed detector/outcome. Compare clue/hazard positive and near-miss outcomes, then inactive/mismatched rejection and exact replay. Keep default-off and do not claim database or release acceptance from unit/browser results.

#### Sprint 23 Implementation Plan (2026-12-22)

**Scope:** Add one structured detection outcome to the existing route traversal/investigation flow, connect pre-award Perception to a bounded deterministic effect, and attribute any growth to the committed detector and detection fact. Do not add a general perception score, hazard response/mitigation (Sprint 24), Discovery recovery, or Sprint 27 dossier bars.

**Current evidence and blockers:** The [route model](../../src/wuxia/infrastructure/database/orm/exploration_routes.py) retains `site_origin_record` and `active_site_hazard` facts validated by [source rules](../../src/wuxia/domain/agents/route_detection.py). `SiteOriginEventProducer.record_source_outcome` can explicitly supply integer `perception_difficulty`; its separate `record_site_hazard` emits canonical `historical_site.hazard_recorded` state for an existing site. `site_hazard_facts` must match site/subject/region/sect/visibility and explicit exposure, with `hazard_type=unstable_passage`, `active=true`, and valid difficulty for new attempts. No automatic caller, client threshold, fallback difficulty, or inferred hazard exists. Real PostgreSQL acceptance passed on a fresh task-owned loopback-only cluster at head `0061`.

**Required product/rollout gate (not met by this local default-off implementation):**

- Approve one concrete clue or hazard fact family, stable fact ID, structured detectability inputs, canonical source/provenance, and an authorized authoring path. Missing facts leave detection unavailable; they are not generated from an expedition or its narrative.
- Define owner/sect visibility for the fact and its unknown/detected states. Unknown private facts must not appear in previews, validation errors, offline caches, or owner-ineligible responses.
- Approve a pure deterministic rule mapping pre-award Perception and authored inputs to confirmed, missed, or explicitly unavailable. Specify bounds, threshold boundaries, ruleset version, and deterministic tie-breaking; do not introduce unstated randomness or use prose/model output.
- Decide how the actual detector is selected from eligible participants and how competing detectors are resolved. Detector identity must come from an authorized roster participant and a committed outcome, never the full roster, a client-confirmed result, or highest-stat inference unless explicitly approved.
- Approve the repeat/novelty rule and bounded Perception growth. Confirmed eligible detection alone may award; misses, pending/blocked cases, duplicates, attendance, and another person's detection award nothing. Detection does not imply investigation success or Discovery recovery.

**Implementation sequence:**

1. **Persist authored facts and visibility.** Add only the selected structured fact contract and explicit authoring/provisioning path. Keep stable fact identity separate from revisions; do not mutate historical site origin or let expeditions create facts.
2. **Implement pure detection rules.** Validate supported inputs and deterministically resolve positive, near-miss, and unavailable cases. Snapshot pre-award Perception and the ruleset at submission; workers must not recalculate accepted inputs or deadlines.
3. **Integrate with the existing worker.** Resolve only due, eligible traversals/investigations. Persist the actual detector, fact ID, inputs, outcome, and source-linked canonical event/outbox; misses or blocked facts must not claim detection.
4. **Commit attribution and growth atomically.** Enforce replay and uniqueness for the approved repeat rule; commit outcome, event/outbox, and any growth in one transaction. Preserve source, actor, previous/current capability, and ruleset provenance.
5. **Expose owner-scoped feedback.** Show only committed detections and actual detector/effect. Keep unknown facts private, online-only, uncached, and out of offline UI; do not calculate outcomes in React.
6. **Prove compatibility and privacy.** Keep default-off behavior and legacy route/investigation flows unchanged. Add schema/API/read parity and rollback-safe forward migration coverage if persistence requires it.

**Focused verification:** Explicit canonical clue/hazard difficulty; threshold override rejection (422); missing/inactive/foreign/site/subject/region/visibility near-misses; rostered detector snapshot acceptance; positive/near-miss/known worker results; exact retry and legacy snapshot drain; rollback/concurrent uniqueness; default-off and online-only privacy. Actual disposable PostgreSQL verification passed populated `0056`→`0058` (1 test), migration through head `0061`, and `tests/integration/test_historical_sites_postgres.py -k 'authored_route or perception_detection' -q` (30 tests). This includes SQL NULL compatibility, source/outbox rollback and replay, latest inactive hazard rejection, immutable accepted hazard snapshots after later deactivation and flag-off, threshold boundaries, provenance rejection, growth and migration/ORM parity. Focused backend regressions passed (115 tests), as did focused Ruff. Hosted CI, staging/load and release acceptance are separate and not claimed.

**Local implementation status (2026-12-29):** Corrective migration `2026_12_29_0061` permits explicit active-hazard facts alongside existing clue/legacy rows without rewriting accepted snapshots. The explicit source commands, conditional canonical difficulty validation, reachable APIs, and clue/hazard UI are implemented behind default-off flags. Exact retries precede new-input gates; accepted snapshots drain without recomputing Perception/deadlines. Legacy markers remain content-free. No Survival response/mitigation or automatic hazard inference is implemented.

The default-off flags remain `PERCEPTION_DETECTION_ENABLED` and `NEXT_PUBLIC_PERCEPTION_DETECTION_ENABLED`. Valid explicit source difficulty permits new attempts; no client override or inferred balance default is accepted. The local inclusive threshold, first-detection +1 and cap 100 still require product/balance rollout approval. Misses, known facts, blocked traversals and skipped attempts grant no growth. Confirmed content remains owner-scoped, online-only and uncached. Local PostgreSQL hazard/API/migration acceptance passed; product/balance and deferred staging/player/release gates are not waived.

### Sprint 24: Hazard Response and Survival

**Local contract / implementation (2026-12-29):** The user authorized the smallest
SafeRetreat vertical slice, not product balance or rollout approval. Existing
explicit `record_site_hazard` may carry independent optional
`retreat_difficulty` (integer 0–100); existing sources without it stay unchanged.
New enabled route submissions snapshot roster Survival (missing → 0) and
preparation 0 with `missing_producer` provenance. A known/detected active passage
hazard pauses traversal before familiarity, Exploration growth or expedition
resolution. An explicitly chosen currently owned immutable-roster responder
succeeds iff snapshotted Survival + 0 − difficulty ≥ 0; success withdraws the
entire passage permanently, failure leaves it unresolved with one committed
response and no retry. Only the successful responder gains +1 capped at100,
once per responder/canonical hazard source. No Luck, randomness, inferred
detector, client preparation, automatic hazard production or prose evidence.

Migration `2026_12_29_0062` stores exposures, responses, first-success receipts
and nullable submission snapshots. Atomic synchronous response writes canonical
event/outbox, consequence, receipt and growth under group/submission/exposure
and stable-agent locks. Accepted exposures and exact retries drain even with
flags off; legacy accepted snapshots are not rewritten. The existing
owner-scoped historical-sites results provide online-only uncached response,
pending, failure, withdrawal, growth and canonical source feedback.
`SURVIVAL_RETREAT_ENABLED` and `NEXT_PUBLIC_SURVIVAL_RETREAT_ENABLED` default off.
See the canonical historical-sites contract. Executed verification is tracked
separately; balance/staging/player/release gates remain open.

**Final local verification:** At migrated head `2026_12_29_0062`, the coordinator
executed the combined route/Perception/SafeRetreat PostgreSQL selector:
**47 passed, 30 deselected** (**17 retreat + 30 legacy compatibility cases**).
Focused backend tests passed **71**, existing historical-sites/API-contract
Playwright tests passed **11**, and frontend typecheck/Ruff passed. Final CI YAML
validation and CRLF-aware whole-worktree diff checks passed; these are static
checks, not a hosted CI result. The task-owned PostgreSQL instance was stopped
and its port verified unresponsive after acceptance. No production, hosted CI,
balance, staging, player or release approval is implied.

**Goal:** Make an explicit responder's successful mitigation or safe retreat change a real hazard's consequences.
**Priority / status:** P2, implementation locally complete and verified. Product/balance approval, hosted CI, staging, player validation, and release acceptance remain open.
**Depends on:** Sprint 23's explicit `unstable_passage` canonical hazard producer/visibility contract plus an approved response, resolution, growth and consumer. Sprint 23 implements detection only; detection does not imply successful response.

| Task | Required work | Acceptance |
| --- | --- | --- |
| `LC-S24-01` | Extend the existing flow with one authorized response and hazard resolver. | Persist hazard/source identity, selected eligible responder, inputs, and success/failure. No inferred hazards from injury/prose; missing facts leave responses unavailable. |
| `LC-S24-02` | Consume Survival in mitigation/retreat and award qualifying growth. | Pre-award capability affects an approved bounded loss/injury/retreat result; record base/effective consequences. Only successful qualifying responders gain. Exposure, failure, returning, and roster presence grant nothing. |
| `LC-S24-03` | Commit and explain the response atomically. | Outcome, canonical consequences, outbox, growth, and any supported memory hooks share the owner transaction. Feedback names responder and changed consequence; no invented relationships or safety guarantee. |
| `LC-S24-04` | Verify response edge cases. | Unknown/foreign hazard, unauthorized responder, failed/already-resolved response, cap, replay, rollback, and concurrency pass. Detection and mitigation have distinct outcomes/awards. |

**Demo / exit:** Detect a hazard, choose a response, inspect actual mitigation and source-linked growth, then retry without extra effects.

### Sprint 25: Measurable Sustained Effort and Endurance

**Goal:** Resolve one genuine sustained-effort task from measured simulation work and make Endurance useful in it.
**Priority / status (2026-12-30):** P2 feature, P0 implementation-entry
prerequisite. A concrete design is specified below; Product/Simulation approval,
runtime implementation and acceptance are pending. No approved alpha exclusion
exists. Until its producer and consumer are implemented together, do not add
persisted Endurance state, API output, growth, or UI.
**Depends on:** Sprint 22 route/task model; Sprint 21 award contract; approved effort and consumer rules. Strength is not a prerequisite.

| Task | Required work | Acceptance |
| --- | --- | --- |
| `LC-S25-01` | Implement one authored sustained task/route with measured work. | Persist required effort band, actual completed workload/steps, contributors, and outcome identity. Wall time, offline time, waiting, and assignment duration do not qualify. |
| `LC-S25-02` | Consume Endurance and award qualified growth. | Approve a bounded completion/fatigue/consequence effect from existing domain facts; do not invent a fatigue subsystem for a counter. Pre-award inputs, result, cap, and repeat qualification are explicit. |
| `LC-S25-03` | Integrate transaction, source history, feedback, and tests. | Outcome/outbox/growth are atomic. Test below/at effort qualification, interruption/failure, passive participants, ownership, replay, rollback, concurrency, and consumer bounds. Route novelty is a separate Exploration outcome, not automatic dual growth. |

**Design gate before implementation:** Approve one reachable task with a canonical outcome, required measured work, per-agent contribution facts, interruption/failure semantics, and a bounded deterministic Endurance effect. Also approve the qualification threshold, cap, growth repeat rule, stable source identity, and ruleset version. Wall/offline time, waiting, assignment, attendance, route completion/novelty, and narrative prose are not qualifying evidence.

#### Bounded sustained route-work design for approval

**Task and reachability.** Add one explicit `sustained_route_work` task to the
existing owner-scoped historical-site route workflow, not a new world system
or a generic training award. It requires an existing same-sect site and authored
route, and a player-selected currently owned performer from the eligible roster.
Its concrete operation is maintaining authored route waymarkers: each checkpoint
records the performer's completed maintenance operation. Waymarker work must be
explicitly authored as task data; current site names, danger or narrative do not
prove that maintenance is needed. It creates no site, artifact or detection fact.
Route authoring must explicitly record a separate work profile with immutable
checkpoint IDs and work units; the current route's duration/detection fields
do not establish this profile. Missing profile means unavailable, not a generated
default. An eligible player can submit the task without first having Endurance;
submission is not completion. It does not submit or resolve an expedition.

**Profile and inputs.** Proposed ruleset `endurance_route_work_v1` allows 8-10
ordered checkpoints of exactly 10 work units each (80, 90 or 100 required
units). Profile identity includes route ID, route version and a profile version.
The server snapshots profile, performer ID, pre-award Endurance, committed
simulation date and rule version when accepting the task. Endurance is an
integer 0-100; an absent pre-first-award state uses 0 for this calculation with
explicit `not_started` provenance, not a persisted/displayed invented score.
Invalid/corrupt existing values fail explicitly. These proposed numbers require
Product/Simulation acceptance; they are not approved balance.

**Command boundary.** Extend the owner-validated route authoring/read path with
this optional versioned work profile, preserving no-profile legacy routes.
Task submission takes route/profile version, explicit performer ID and a durable
idempotency key; clients never supply completed units, Endurance, budgets, dates,
growth or outcomes. Separate owner-scoped task reads and an idempotent cancel
command expose persisted lifecycle state. A changed payload with the same key
conflicts before writes; a confirmed terminal task cannot be cancelled or
resubmitted as a new result. Profile edits create a new immutable version and
do not rewrite accepted task snapshots. Final API paths/schema additions are
owned by the existing sect/site router and must be specified with its validation
and privacy tests during implementation, not treated as already available APIs.

**Useful consumer.** The task-local work budget is
`80 + floor(pre_award_endurance / 5)` units, bounded to 80-100. Each successfully
committed checkpoint consumes exactly 10 units from this budget. A checkpoint
cannot execute without enough remaining budget. This changes achievable work
and success for the same profile, not time or an unrelated stat:
an 80-unit task can succeed without prior growth; a 90-unit task requires
Endurance at least 50; a 100-unit task requires 100. Record base budget 80,
effective budget, Endurance contribution, actual completed units, and result.
No global fatigue, injury, speed, combat, resource regeneration, or equipment
system is added; Exploration duration and other attributes are unchanged.

**Measured operation and lifecycle.** Reuse the normal worker execution plane,
with a dedicated deterministic checkpoint handler in its existing transaction
cycle. Each checkpoint is a real committed task-local effort operation, not a
claim that a fictional journey occurred because a deadline passed. Persist its
ordinal, checkpoint ID, work units, performer and source task. At most two
checkpoints are processed per task per worker cycle; cycles merely schedule work
and are not evidence. Durable checkpoint uniqueness prevents replay from adding
work. Completion requires all authored checkpoints. If budget cannot cover the
next checkpoint, commit `failed` with exact partial work; partial work grants
no growth. No countdown or configured poll interval is advertised as measured
effort or guaranteed completion time.

**Failure and interruption.** Transport failure leaves a submission uncertain
and retryable with its original payload/key. Worker/database failure rolls back
the current operation, retains earlier committed checkpoints, and uses the
existing bounded retry/dead-letter policy; it does not imply task failure.
An explicit owner cancellation serializes with checkpoint execution and records
`cancelled`; completed partial work is retained, with no growth. If current
performer ownership or source-route/profile validity fails before an operation,
record `blocked` without new work or growth. No auto-selected replacement,
recomputed snapshot, or automatic resumption under changed facts is permitted.
New profile versions alone do not invalidate an accepted immutable snapshot;
blocking refers to missing/corrupt source or lost ownership, not later edits.
Read failures are not terminal task outcomes.

**Attribution and repeat qualification.** Only the explicit performer of a
successful complete task with at least 80 committed work units earns +1 Endurance,
capped at 100. Other roster members, failed/cancelled/blocked tasks, and ordinary
traversals earn none. Source identity is the task outcome ID with route/profile
version and performer; a receipt permits at most one award for that source.
Accept at most one new task per performer and committed simulation date,
regardless of profile, with concurrent submissions serialized before acceptance.
Exact idempotency retries remain valid after the daily limit or rollback.
This proposal has zero Momentum cost and no rewards besides qualifying Endurance;
it neither uses nor changes the existing paid physical-challenge price.
The daily limit prevents unlimited zero-cost growth. A new committed date permits
another task; wall-clock midnight is not a new simulation date.

**Persistence and authority.** Extend the existing async PostgreSQL/outbox
architecture with task, checkpoint and award-receipt persistence; do not store
progress only in process memory. Final task outcome, canonical source event,
event participant, WorldEvent/outbox, growth receipt and attribute update commit
atomically. Partial checkpoint writes remain task-local work records, not new
discovery/Exploration evidence. Lock task and stable performer state consistently
with the other attribute writers. A forward-only migration must preserve legacy
routes and accepted submissions; do not modify applied migrations or backfill
invented profiles/Endurance. No AI/culture/prose establishes units or outcomes.

**Presentation and rollback.** Integrate task choice/status into Historical
Sites and source-linked Endurance detail into the existing dossier only after
implementation. Show required/completed units, performer, server-authored budget
effect, pending/failed/cancelled/blocked/completed and cap feedback; distinguish
task completion from traversal/expedition completion. Keep reads owner-scoped,
private/no-store, online-only and excluded from service-worker caches.
Proposed paired `ENDURANCE_ROUTE_WORK_ENABLED` /
`NEXT_PUBLIC_ENDURANCE_ROUTE_WORK_ENABLED` flags default off. Disable new profile
authoring/submissions on rollback while compatible workers drain accepted tasks
and exact retries using immutable rules. Do not enable flags in this design task.

**Acceptance cases before entry.**
- 80-unit bootstrap success from absent state; 90-unit failure at 49 and success
  at 50; 100-unit failure at 99 and success at 100 with no cap overflow.
- Same profile with different snapshotted Endurance changes only actual budget/
  completed work/result; no elapsed-time, attendance or dual-attribute award.
- Cancellation before work and after partial work; checkpoint/retry/dead-letter
  rollback; source/ownership changes; no silent fallback to another performer.
- Repeated worker cycles, concurrent task/daily-limit writers, cancellation
  racing completion, and exact response-loss retries cause no extra units/award.
- Migration/legacy preservation, flag-off drain, cross-owner denial, API-to-worker
  provenance, bounded private history and honest offline/mobile UI.

**Approval and implementation handoff.** Product/Simulation must accept or
revise the task, budgets, checkpoint semantics, zero cost, daily limit, +1/cap
rule and failure meanings as one contract. Then implement `LC-S25-01` producer/
work records, `LC-S25-02` consumer/growth, and `LC-S25-03` transaction/tests plus
`LC-S25-UI`; verify on an approved disposable migrated database. Document review
does not prove a runtime outcome or authorize staging/player work. Sprint 25
remains an entry blocker until this implementation and acceptance are complete.

**Demo / exit:** After the design gate, complete measurable sustained work and show its actual effect plus source-linked growth; idle or merely assigned agents receive nothing. Until then, Sprint 25 remains deferred and must not ship an empty attribute.

### Sprint 26: Completed Physical Challenges and Strength

**Goal:** Resolve one actual physical challenge/training result and make Strength improve a concrete physical outcome.
**Priority / status:** P2, engineering complete and locally verified behind default-off flags. Ruleset v3 blocks duplicate failed attempts and post-success same-date attempts before charging; its PostgreSQL regression is closed. Product/balance approval for the existing 30 Momentum attempt cost, hosted CI, staging, player validation and release acceptance remain separate open/deferred gates; generic training events do not qualify.
**Depends on:** Sprint 21 award contract; authored reachable challenge and approved performer, completion, growth, and consumer rules. Endurance is not a prerequisite.

**Sprint 26 local pilot contract (2026-12-29; ruleset v3):** Implementation authorization
selects a weighted-form physical training challenge, with foundation (required
force 50) and advanced (60) variants. Force units are normalized simulation
measurements, not claims about real-world exercise. The server executes the
selected form synchronously: achieved force = 50 + floor(pre-award Strength / 2),
bounded 50–100. Missing Strength is explicitly snapshotted as 0; foundation
permits initial development without seeding a counter. Advanced succeeds at
Strength 20. This is a local ruleset, not product/balance or release approval.

The player chooses a currently owned performer. Each accepted attempt costs the
existing `elite_training` Momentum cost (30); a successful, qualified attempt
grants that performer +1 Strength capped at 100. Each challenge can be attempted
once per performer per canonical simulation date. A failed challenge consumes
its cost, and that same challenge cannot be repeated that date; the performer
may try a different available challenge before a success.
After a successful challenge (including a success at the attribute cap), or
after another same-date Strength award, new attempts for that performer are
rejected before cost, event or receipt. The rejection says no Momentum was
charged. Thus a failed first challenge can still be followed by the distinct
foundation/advanced option, while no same-date paid retry loop is possible. A
later canonical simulation date permits a new attempt. Exact idempotency
replays return the original receipt without charge; changed inputs conflict.
No skill XP, Endurance, injuries, relationship changes, or combat bonuses are
produced. Foundation remains an intentional bootstrap challenge for missing
Strength; its guaranteed initial success is bounded by the attempt rule and
attribute cap, not by random rolls.
At the current 30-Momentum price, development from missing/zero Strength to 20
requires at least 20 award-bearing simulation dates and 600 Momentum; to 100
requires at least 100 such dates and 3,000 Momentum, assuming each growth attempt
succeeds on the first accepted attempt for that date. A distinct failed
challenge before success can add another 30 Momentum. These are lower-bound
local rule costs, not real-time duration or player-retention claims. Product/
population tuning of the inherited `elite_training` price remains a separate
gate; this slice does not alter daily Momentum generation.
The run identity, immutable inputs/ruleset, measured result, Momentum debit,
canonical training event, outbox and growth share one transaction. There is no
scheduled/interruption state in this synchronous slice: interrupted requests
either roll back or replay the already committed receipt.

Default-off backend/frontend flags gate new attempts and presentation. Accepted
receipts replay with the backend flag off. Owner-scoped, online-only uncached
catalog/history reads and the existing Daily Decisions UI expose requirements,
cost, performer, pending versus committed results, source links and growth.
`PHYSICAL_CHALLENGES_ENABLED` and `NEXT_PUBLIC_PHYSICAL_CHALLENGES_ENABLED`
remain false. Recorded history remains visible after flag rollback; uncertain
browser attempts preserve their owner/sect/performer/key across reload and
never become an offline queue. Session reset purges that retry state.
Canonical dates use the existing committed-simulation/founding-scene anchor;
missing anchors reject without spending Momentum, rather than inferring a date
from wall-clock time.

**Prior ruleset v1 verification:** A fresh task-owned PostgreSQL database migrated through
`2026_12_29_0063`. The combined physical challenge/route/Perception/retreat
selector passed **58 tests** (**11 physical + 47 compatibility**, 30 deselected),
including paid repeated training, cap, ownership, immutable response replay,
duplicate canonical append, outbox rollback, independent concurrent writers,
missing-date rejection, migration reexecution and ORM constraint parity.
Browser fixtures passed success/failure, pending and growth feedback, desktop
response-loss/reload with the same key, mobile no-overflow/offline privacy, and
flag-disabled committed history. These are local fixture and database results,
not hosted deployment or player validation. Dossier-wide Strength presentation
remains Sprint 27 work.

Final focused backend regressions passed **102 tests**; changed-file Ruff,
frontend typecheck, CI YAML and scoped whitespace validation passed.
The enabled challenge/retreat/site/API-contract browser selection passed
**13 tests**, with three feature-specific cases skipped; the physical
flag-disabled history case separately passed. `alembic check` reported no new
upgrade operations on the private migrated database. The task-owned PostgreSQL
process was stopped, its port checked closed, and its temporary data removed.
No shared database or running player browser server was modified.

**Ruleset v2 final local acceptance, superseded by v3 (2026-12-29):** A newly created task-owned
PostgreSQL 16 database, `s26_closeout` / `public`, used a private Unix socket and
no TCP listener. It migrated from empty through head `2026_12_29_0063`.
The physical-challenge suite passed **14 tests**; the combined physical/route/
Perception/retreat selector passed **61 tests** (**14 physical + 47 compatibility**,
30 deselected). This supersedes the earlier unexecuted v2 SQL gate.

SQL proves same-date and cross-challenge limits, independent performers,
next-date eligibility from a committed simulation run, replay across date
changes, legacy v1 awards/flag-off receipts, failed-attempt eligibility, cap,
ownership, concurrent same/distinct keys, canonical/outbox uniqueness and
outbox-failure rollback followed by a qualifying same-key retry. Immutable v2
inputs now include daily qualification and the prior growth source event ID;
legacy receipts are not rewritten. `alembic check` reported no new operations;
no new migration was necessary.

Focused domain tests passed **9**; changed Python files passed Ruff and scoped
MyPy passed for the domain/service; frontend typecheck passed. The enabled
browser/contract selection passed **10 cases**, with the flag-off case skipped.
The separate flag-off legacy v1 history case passed. Browser checks cover pending,
success/failure, daily-limited/capped feedback, recorded simulation date,
response loss/reload, offline privacy, v2/v3 qualification contracts, and the
no-charge duplicate-attempt rejection. Browser APIs are fixtures, not proof of
a deployed browser/API/database path.

**Ruleset v3 follow-up:** A new private PostgreSQL 16 target migrated from empty
to head and passed **16 physical-challenge tests**; the combined physical/route/
Perception/retreat selector passed **63 tests** (**16 physical + 47 compatibility**,
30 deselected), followed by a clean `alembic check`. Coverage now proves a
rejected post-success attempt has no charge, receipt, event, outbox, or growth;
same-date retry of a prior failure is rejected without another charge; a
different failure can still be followed by the other challenge; a success at
the attribute cap also blocks further charges; a legacy v1 growth receipt
or v2 capped-success receipt blocks a new v3 attempt without charge, while
exact legacy replay remains unchanged; and concurrent distinct-key
submissions commit exactly one outcome/charge/growth while exact-key replay
returns the same receipt. Next-date eligibility and outbox rollback/retry remain
covered.

The CI PostgreSQL job includes a separately named physical-growth/replay step.
Its local SQL equivalent passed; no dirty-worktree candidate was pushed or
executed on hosted CI. CI YAML/wiring checks and CRLF-aware worktree whitespace
checks passed. The task-owned PostgreSQL process was stopped, its private socket
verified closed, and the task-owned database and isolated frontend scratch
directories were removed. No shared database or shared browser server was
modified.
Product/balance approval remains open; staging, player validation and release
remain deferred until the remaining implementation/UI sprints and final
acceptance prerequisites are satisfied. Both flags stay off.

**API:** `GET /api/v1/sects/{sect_id}/physical-challenges` returns the enabled
catalog and up to ten committed owner results, including a truncation marker.
`POST` to that path accepts only `challenge_id` and `performer_agent_id` plus
`Idempotency-Key`; force, Strength, cost and outcome are never client inputs.

| Task | Required work | Acceptance |
| --- | --- | --- |
| `LC-S26-01` | Extend the owning challenge/training flow with a completed physical result. | Persist challenge/class, explicit performer, measurable required/achieved result, committed outcome, and stable source. Founding-response labels, scheduling, meditation, and research do not qualify. |
| `LC-S26-02` | Consume Strength and award growth. | Same authored challenge has a measurable approved bounded pre-award capability effect. Record actual base/effective result; enforce one award per performer/simulation date and test the date boundary; no universal combat/PvP bonus. Endurance requires a distinct sustained-effort outcome, not a second award by default. |
| `LC-S26-03` | Integrate transaction, source feedback, and tests. | Outcome/outbox/growth commit together. Test incomplete/failed/unsupported challenges, nonperformers, ownership, threshold/cap, replay, rollback, concurrency, and legacy training compatibility. |

**Demo / exit:** Complete a physical challenge, explain actual contribution/growth, and replay safely. Without a genuine approved challenge/consumer, explicitly defer Strength rather than ship a counter.

### Sprint 27: Complete the Supported Development-Status UI

**Goal:** Explain permanent development, why it grew, and what it actually changes in the dossier without unsupported effects, milestones, or specialization.
**Depends on:** Sprints 20-26 completed or explicitly deferred with recorded consequences, and stable owner-scoped reads. Only accepted complete slices appear.
**Status:** Engineering complete and locally verified. Product/player, staging and release acceptance remain separate deferred gates.

| Task | Required work | Acceptance |
| --- | --- | --- |
| `LC-S27-01` | Integrate development into the existing dossier, not a parallel dashboard. | People, recent moments, relationships, and history remain primary; status detail is optional/discoverable. |
| `LC-S27-02` | Separate permanent growth, canonical history, and contextual effective capability. | Supported attributes have accessible text and eligible-activity explanations. Actual effects cite committed result facts; previews are not outcomes. An expedition multiplier is not probability or universal combat power. No fabricated scores or empty/demo bars. |
| `LC-S27-03` | Keep milestones, specialization, equipment, and PvP outside scope. | No class picker, automatic class assignment, temporary artifact bonus, public opponent stat feed, or prose-derived labels. |
| `LC-S27-04` | Verify responsive, accessible, and honest states. | Loading/not-started/recorded/cap/stale/error/offline/truncated history, keyboard/screen-reader labels, touch targets, mobile/desktop checks pass. Unsupported attributes are omitted, not shown as zero. |
| `LC-S27-05` | Preserve privacy through account/session and PWA transitions. | Owner-scoped reads remain private/no-store, outside service-worker storage, and cannot retain another user's records across account changes. |
| `LC-S27-06` | Prepare and locally verify the explanation path for player validation. | Canonical fixtures answer who improved, which outcome qualified, and what changed. Genuine comprehension/recall research waits for Sprint 28; browser tests are not player understanding. |

**Exit:** Integrated UI is locally verified and shows only accepted source-to-consumer slices. Record explicit deferrals, never silently count them complete. Player research and staging remain deferred to Sprint 28.

**Local implementation record (2026-12-29):** The existing owner-scoped
development read now includes typed Perception and Strength projections alongside
Wisdom, Discovery, Exploration and Survival. New projections reconcile permanent
state and source-linked growth against committed canonical events and explicit
participant attribution, with legacy physical v1/v2/v3 history retained.
No new attribute producer, growth rule, migration, equipment or combat effect is
introduced. Endurance remains deferred; Luck and Resources are excluded.
Agent impact is read-only development integration; Relationship and Memory
rules are unchanged. Event impact is a tightly coupled provenance correction:
paused traversal detection now persists the actual detector as a canonical
witness even when SafeRetreat exposure clears completed-traverser IDs. This
does not imply completed traversal, expedition resolution or Exploration growth.
Paused Perception reads validate immutable exposure/detector facts, not mutable
submission status. Legacy paused sources without a witness participant row remain
readable only when the canonical detector, detection receipt, and immutable
exposure roster all agree. Other missing or inconsistent provenance fails
explicitly; no participant backfill or data repair is performed.

The existing dossier now presents optional development detail after recorded
deeds, not a parallel dashboard. Each returned attribute renders independently
with its permanent value/cap, qualifying activity, bounded recent growth and
canonical event links. Conditional consumer explanations are distinct from
applied effects and feature enablement; the UI does not compute effective scores
or infer effects from growth. Actual numeric effects remain in the linked
committed action records, not a new aggregate capability score.

Development requests are private/no-store, online-only, outside service-worker
persistence and keyed by player/agent. Discarded requests receive cancellation
signals. Offline and session-reset states hide retained values and source links;
authorization/not-found failures also hide previously available private records.
Transient read failures preserve explicitly stale same-account records and offer
retry. Unsupported or absent attributes are omitted, not shown as zero.

The isolated dossier/contract/session/PWA browser selector passed **16 tests**,
including 390x844 and 1440x900 reflow, keyboard disclosure, cap/truncation,
transient failure/recovery, access loss, account reset, logout, session expiry and
matching-owner offline cache boundaries, with primary controls measured at
least 44px high. A separate BFF development success/failure case passed, preserving
`private, no-store` headers. Frontend typecheck and the isolated validation
production build passed. Real Playwright screenshots were inspected
at both viewports using local API fixtures; those fixtures do not establish
player comprehension or a live browser/API/database deployment.
The focused development/tenant/Strength/traversal unit selector passed **100
tests**. Changed Python files passed Ruff; scoped MyPy passed for the new
projection module and API schemas. Including the existing public API module in
MyPy still reports its nine pre-existing diagnostics; no new diagnostics were
introduced there. A fresh task-owned PostgreSQL 16 database migrated from empty
to head `2026_12_29_0063`. The combined physical/route/Perception/retreat SQL
selector passed **63 tests**, with 30 unrelated cases deselected, including
positive development reads, canonical source checks and paused detection/retreat
compatibility. The repeated-retreat SQL case now also removes the detector
witness row after commit and confirms the legacy canonical detection receipt
and immutable exposure roster still support the development read without
participant backfill. `alembic check` reported no new upgrade operations.
The task-owned database was stopped, its private socket verified closed, and
its database/frontend/screenshot scratch directories removed; shared databases
and browser servers were not modified.
Default-off gameplay flags remain unchanged. The Sprint 26 attempt-price balance
decision and hosted CI, player research, staging and release gates remain open
or deferred; local dossier integration does not pass them.

#### Artifact Concept: Deferred Pilot Contract

**Recommendation:** A small number of historical artifacts can strengthen attachment when a player can say who found one, whom it helps, and what decision it changes. Do not build a generic loot treadmill or assume artifacts improve retention before player validation. The first proposed slice is one personal item and one sect-held archive; later systems are not prerequisites for this pilot.

**Current code, not proposed behavior:** `KnowledgeArtifact` and `RuinSpec` in `src/wuxia/domain/expeditions/ruins.py` describe site-profile artifacts. `ExpeditionResolutionService` materializes recovered artifact IDs and details in resolved outcome/discovery events and the submission result; this is not an owned inventory, equipment slot, or artifact stat bonus. An expedition receipt is pending, not a recovery. Resolution already requires an existing qualified site, a persisted profile, selected/validated roster, canonical dates and inputs; missing profiles, missing dates, and foreign-origin disclosure restrictions can block it. Archive-fire is an explicit command without an ordinary gameplay caller. Wisdom and Discovery are the implemented development attributes, and the ledger supports exactly those keys. Discovery has locally accepted growth and a bounded profiled-expedition consumer; Sprint 21 implements Wisdom's default-off research-duration consumer with isolated PostgreSQL verification. The current research focus is declared context, not an observation, artifact acquisition, or bonus. Do not claim existing production reachability for the proposed pilot.

| Pilot concept | Proposed holder / action | Proposed player value | Required source and consumer |
| --- | --- | --- | --- |
| Archive Keeper's Lens | One character may equip one personal artifact; unused items remain in sect custody. | Tentative: +2 **temporary effective Discovery** for a defined archive investigation, not +2 permanent growth. | An explicitly authored pre-existing artifact with a separate canonical origin, then a committed eligible acquisition; a real server-side investigation must define and consume Discovery. No effect while that attribute or consumer is unavailable. |
| Forgotten Archive | A sect-owned collection, distinct from a historical-site entity; one active sect artifact in this pilot. | Tentative: permit a defined advanced record-analysis option for an eligible owned member. It does not create records, discoveries, or a historical site. | The archive's own canonical origin/acquisition and explicit contents, plus an implemented, authorized analysis action with a committed outcome. A declared research focus or generic research completion is not proof of analysis. |

Names, +2, activation limits beyond the personal one-slot rule, and the precise investigation action are **proposals**, not claims of existing content or approved balance. Start with one active sect artifact as the simpler pilot recommendation; evaluate two slots only as a separately reviewed expansion. Zero or one personal item may be equipped: equipping another atomically replaces the previous item, which returns to storage. Only same-sect eligible members may equip it; a personal instance cannot be equipped twice. No character-bound Resource or Luck stat, new maintenance currency, culture-dependent mechanics, paid power, or paid active slots.

**Minimal authority and lifecycle:**

1. **Origin and acquisition:** The server accepts only explicitly authored artifact identities with a qualifying canonical origin, and materializes ownership only from a committed, successful acquisition event containing those IDs. A qualifying expedition may recover existing artifacts from an already-created site; it cannot invent a site or an unsupported artifact history. No pending, failed, artifact-free, foreign, or duplicate delivery grants ownership. If existing production sources cannot supply the origin and result, first implement and test the missing legitimate producer; never silently seed a reward or promote a test fixture to live content.
2. **Custody:** For the pilot, each instance has exactly one owning sect; personal versus sect category and character assignment/activation are separate state, not competing ownership records. Store the stable instance/definition ID, owning sect, category, explicit source-event ID, and permitted state; use only the tables needed to enforce constraints. A same-sect equipment reference is optional and unique both by character and by artifact. Sect activation has a database-enforced or transactionally serialized one-slot limit. No cross-sect transfer, trading, loss, inheritance, or public disclosure is included in the pilot.
3. **Transactions and history:** The owning domain service validates authorization and source facts, locks rows in a documented stable order, and atomically persists the canonical acquisition/equip/replace/unequip/activation event and state projection through the existing event/outbox transaction. Unique source-event/artifact identities and the existing durable command-idempotency pattern prevent duplicate acquisition or spend; concurrent slot changes have one consistent winner, with conflicting or stale commands surfaced explicitly. Artifact history is append-only, owner-scoped, source-linked, and does not imply an unrecorded past.
4. **Effect boundary:** Add a separate, explicitly authorized archive-investigation action or extend a separately defined eligible consumer; do not reinterpret existing generic research or its declared focus. The server computes its effect in one versioned, bounded investigation rule using explicit eligible inputs, including the actual equipped and activated instance IDs. Permanent earned attributes and growth records never change when equipment changes. Capture the effective artifact IDs, effects, and ruleset in the accepted action's durable payload; resolution and same-key retry use that snapshot even if equipment changes later. Previews and mutation validation call the same server rule. Existing saved requests, Wisdom awards, focus-off behavior, and action costs remain unchanged. No general relationship/specialization bonus or global effective-stat formula is assumed.
5. **Balance and presentation:** Compare no artifact, Lens only, archive only, both, unavailable attribute, cap, mismatch, and high/low base values against the same fixed eligible investigation scenarios. Treat the proposed 10-15% total outcome contribution as a hypothesis requiring a defined metric and measured cases; do not claim a cap has been met by a +2 display value. Show temporary contribution and actual action result separately from permanent growth, and never describe a bonus as applied when the consumer did not use it.
6. **Security and visibility:** API reads and mutations authorize the player, sect, artifact, and selected character; no foreign or private site history is revealed through a source link. Use `private, no-store`, no service-worker caching for private artifact data, and no queued offline writes. An expired session or account switch must not expose another player's items. UI uses the existing dossier/sect routes, 44px touch targets, accessible labels, and honest pending/empty/error/offline states.

**Verification and rollout:** Focused domain tests cover value boundaries, eligibility, stacking/cap and no-artifact compatibility. PostgreSQL integration on an explicitly approved disposable target proves migration from populated Wisdom state, duplicate event delivery, rollback, simultaneous equip/replacement/activation, stale requests, owner isolation, and one source per acquired instance. API/worker and browser tests prove accepted-command snapshot on retry, unequip restoring the prior effective contribution, unchanged earned growth, and 390x844 plus desktop presentation. Compare flags off/on with existing action hashes and old persisted payloads. Plan separate default-off artifact API/frontend exposure flags; these do not replace or enable the existing research-focus flags. Rollback disables new equip/activation/submission first while compatible workers finish already accepted actions with their stored snapshots; it never deletes provenance, rewrites history, or strands committed actions. Record actual supported operations and blockers; test fixtures alone are not player-facing completion.

**Future only:** Additional artifact types, two-or-more sect slots, crafting/generation, transfers, inheritance, lost/recovered ownership, deterministic evolution, legendary items, specialization synergies, diplomacy/trading, and PvP need separately scoped source, privacy, fairness, counterplay, and balance contracts. Historical significance does not automatically add power. Visual cosmetics may be considered later, but no purchase may grant stats, better odds, or extra active slots. Culture and AI remain presentation-only. Do not treat any of these future phases as implemented or a current release promise.

**Decision after implementation:** Player comprehension and attachment testing remains deferred until all implementation sprints and the new UI are complete. Then ask whether players understand origin, ownership, choice and actual effect; do not claim player value before real results. Engineering may use synthetic fixtures now, but those do not establish player understanding or justify expanding the system.

### Sprint 29: Core Reading, Theme Contrast and Accessibility

**Goal / priority:** P0 first: make Today readable and essential navigation usable without changing the approved parchment/ink direction.
**Status / dependencies:** Implemented locally with focused browser/build verification (2026-12-30); manual screen-reader and actual browser 200% zoom checks remain unverified. Independent of Sprint 24's unresolved hazard-response rules.
**Audit mapping:** UX-01, UX-02, UX-08; baseline dark Today text 2.14:1, metadata as low as 1.07:1, light mobile navigation approximately 2.48-3.06:1.

| Task | Required work | Acceptance |
| --- | --- | --- |
| `LC-S29-01` | Correct Today Chronicle and shared navigation surface/foreground token contexts; repair Sect primary link and Archive badge contrast. | Same fixtures in light/dark: normal text >=4.5:1, large text >=3:1; essential control states remain discernible. Existing fonts/palette/components retained. |
| `LC-S29-02` | Adopt existing accessible control variants for essential guide/actions; repair page headings and form error associations. | Primary hit areas >=44px; meaningful page h1; keyboard focus visible; registration errors associated with fields. Do not report missing h1 alone as a WCAG failure. |
| `LC-S29-03` | Verify Decisions dialog focus entry/containment/Escape/restoration, mobile reflow and reading comfort. | Keyboard/manual screen-reader checks plus axe, 390x844 and narrower mobile, 200% zoom, reduced motion and forced colors. Record unverified checks explicitly. |
| `LC-S29-04` | Capture before/after theme evidence and focused regressions. | Typecheck, affected behavioral/visual tests and measured contrast pass; no gameplay, auth, feature-gate or source-link regression. Screenshots alone are not passing behavior tests. |

**Local implementation evidence (2026-12-30):** Today Chronicle now uses the
theme's opaque semantic surface instead of a fixed translucent parchment
background. Shared mobile navigation uses the matching theme surface. The
existing button variants have a dedicated white on-accent foreground on the
existing deep-jade background and keep that background on hover; essential
guide controls, Sect Mastery Ladder links, registration submit and Decisions
confirmation reuse those variants. Guide icon controls and primary links have
44px hit areas. Archive season badges use semantic foregrounds on raised
surfaces rather than hard-coded teal/blue colors, and Archive has a meaningful
page h1. Registration invalid fields reference their error IDs; the password
hint remains associated. Decisions uses a native modal dialog for focus entry,
containment, background inertness and Escape, with explicit trigger restoration;
the existing pending-mutation close guard remains unchanged.

Measured Chronicle primary/secondary/muted/gold contrast is respectively
**12.84 / 5.96 / 5.09 / 5.61:1 light**, and
**16.30 / 12.18 / 7.05 / 10.83:1 dark**, at 390px and 1440px.
Focused axe contrast checks pass for Chronicle/shared navigation, Sect links
and all four Archive seasons in both themes. Registration has no serious or
critical axe violations in the tested invalid-form state. Keyboard checks
verify visible focus, dialog containment, Escape and restoration; the dialog
also runs under reduced motion and forced colors. Reflow passes at 320px.
Actual screen-reader use, browser 200% zoom and comprehensive forced-color
visual inspection remain unverified; automated checks are not WCAG certification.

`cd frontend && npm run typecheck` and `npm run build:validation` passed.
The combined focused Chromium selector in `routes.spec.ts` and `smoke.spec.ts`
passed **17 tests**, including the **8 Sprint 29 cases**, Today/Annals navigation,
auth keyboard focus and six research selection/retry/legacy compatibility
cases. These are mocked browser API flows, not deployed database evidence.
Playwright saves four theme/viewport after screenshots and explicitly named
original-hero-surface reconstructions in its test output; those reconstructed
images are not pre-edit candidate captures or snapshot-baseline acceptance.
Mobile dark and desktop light after images were visually inspected.
No gameplay, API/auth, flags or navigation destinations changed; Decisions/More
hierarchy remains Sprint 31, and standing/progression remains Sprint 30.

**Exit:** Critical reading/navigation defects repaired locally. No redesign, new framework, replacement design system, or claim of participant/retention acceptance.

### Sprint 30: Truthful Progression and Outcome Feedback

**Status:** Implemented locally; PostgreSQL runtime acceptance remains pending.
Local browser fixtures are not deployed, database or player-comprehension proof.

**Goal / priority:** P1: make standing, completion and consequences consistent with canonical state.
**Depends on:** Stable authoritative reads; Sprint 29 for legible presentation. Any missing durable projection is implemented by its owning backend service, not inferred in React.
**Audit mapping:** UX-03, UX-04, UX-06.

| Task | Required work | Acceptance |
| --- | --- | --- |
| `LC-S30-01` | Remove invented Social Standing fallback and Momentum-to-prestige substitution. | Zero/absent prestige and nonzero lifetime Momentum never create reputation; render authoritative standing or explicit unavailable state. |
| `LC-S30-02` | Unify founding completion, navigation and evolution eligibility using one durable milestone contract. | Six-response completion before day 20, old founding events outside a recent window, stale/failed reads and all gated destinations agree. Preserve exact retries and existing founding behavior. |
| `LC-S30-03` | Align action names and proposed/eligible/pending/blocked/committed language across Decisions, Diplomacy and Sites. | Training is not institution funding; proposed treaty status is not enactment, while active/terminal status is reported only when returned by the server; non-null site profile is not guaranteed resolver readiness; completed traversal can coexist with pending expedition. |
| `LC-S30-04` | Correct relationship direction/unchanged labels and unsupported Gossip faction interpretation. | Directional source rows remain directional; zero delta is unchanged; UI grouping never asserts unsupported faction/motive or historical truth. |

**Exit:** Canonical fixtures explain actual state and missing evidence. No new mechanics, inferred readiness, private-data exposure or waived source/balance gate.

#### Local implementation and verification

- **`LC-S30-01`:** Today uses only returned prestige for standing. Missing prestige
  displays unavailable; authoritative zero stays zero. Lifetime Momentum and
  sect tier do not create reputation. The Sect model has no authoritative
  prestige producer, so player summaries and public dossiers return nullable
  prestige; Archive displays missing prestige as unavailable rather than zero.
- **`LC-S30-02`:** The owner-scoped player repository loads
  `founding_responses_completed` from all persisted same-sect events satisfying
  `context.system=founding_era` and `context.resolution_mode=immediate`.
  The action producer now reads the same all-history count through an
  owner-scoped repository query instead of counting only the latest 50 events;
  that keeps response chapter selection aligned with the read projection.
  The player value remains a query-only ORM expression, not a new column or
  migration. Repeated reads refresh the projection in an existing identity map.
  Summaries also expose UTC calendar age from creation, not invented simulation
  progress.
  Today, navigation and evolution eligibility share the milestone evaluator:
  six responses complete founding before day 20; authoritative zero overrides
  recent-event estimates. Missing legacy counts retain the existing event-based
  and day-20 compatibility rules. Recent-history failure cannot erase a returned
  durable count. The event writer, founding choices and exact retry contract
  remain unchanged; only the canonical count used to select the next chapter
  changed.
- **`LC-S30-03`:** Decisions labels describe training/expedition actions rather
  than institution funding or unsupported benefits. Diplomacy distinguishes
  returned `proposed` from returned active/terminal status. The current
  deterministic proposal producer can return `active`; the UI must not falsely
  call that record unenacted. Missing status surfaces a recoverable error and
  preserves the same proposal payload/idempotency key. Sites explain that a
  non-null profile does not guarantee resolver readiness or success; a submission
  remains pending independently of a committed route traversal.
- **`LC-S30-04`:** Relationship rows show source toward target and zero delta as
  unchanged. Social records group only by source (relationship change or event
  context); removed inferred Admiration/Tension/Suspicion/Rumor labels and the
  faction-conflict filter. No category is derived from relationship type, delta,
  severity or free-form context. Recorded context remains distinct from
  historical truth.

#### Review remediation

- The first implementation left chapter selection in the action producer on a
  latest-50 event read. It now obtains the same owner- and sect-scoped durable
  predicate count used by the player projection. A focused unit regression
  returns five persisted responses with an empty recent-page result and verifies
  the next action records the final founding chapter. The PostgreSQL read-query
  regression also covers old responses beyond 51 newer scene events.
- Gossip previously mapped rival/enemy types and event attributes to
  `Suspicion`, `Tension`, or related labels. It now presents neutral source
  groups and factual recorded direction only; the social UX contract and the
  frontend guidance were aligned.

| Verification | Result / limit |
| --- | --- |
| Targeted Chromium run across `app-shell-policy`, `routes`, `realm-surfaces` and `historical-sites` | **19 passed**: missing/zero/nonzero prestige, durable/legacy milestones, failed recent reads, gated destinations, directional/unchanged social rows, proposal status/retries, preview and founding-recap compatibility, profile-present pending expedition. |
| `NEXT_PUBLIC_EXPLORATION_ROUTE_TRAVERSAL_ENABLED=true PLAYWRIGHT_PORT=13000 npx playwright test tests/e2e/historical-sites.spec.ts --project=chromium --workers=1 --grep 'player records a route and sees traversal and shared-site feedback'` | **1 passed**: committed traversal and pending expedition remain distinct. The flag was enabled only for the task-owned fixture run; rollout defaults unchanged. |
| `.venv/bin/pytest tests/unit/api/test_public_tenant_isolation.py -q` | **27 passed**; player projection/ownership API behavior uses stubs, not a PostgreSQL query run. |
| `.venv/bin/pytest tests/unit/application/test_founding_choice_journey.py -q` | **32 passed**; includes final-chapter selection from durable count when the recent-page fake is empty. |
| `.venv/bin/pytest tests/unit/application/test_founding_choice_journey.py tests/unit/domain/test_momentum_economy.py -q -k 'not replays_same_idempotency_key_without_double_spend and not rejects_idempotency_key_reuse_with_changed_payload'` | **54 passed, 2 deselected**. The two idempotency tests have existing fake action records without the `id` expected by result serialization; this change does not modify that unrelated fixture behavior. |
| Focused Social Records Chromium run in `tests/e2e/routes.spec.ts` | **2 passed**: directional/unchanged relationship copy and rival/enemy plus event entries with neutral source labels and preserved canonical links. |
| Frontend `npm run typecheck` and `npm run build:validation` | **PASS**. |
| Ruff on changed backend files and focused tests | **PASS**. |
| `.venv/bin/mypy src/wuxia/application/backend_services.py src/wuxia/application/ports.py src/wuxia/infrastructure/database/repositories.py --follow-imports=silent` | **PASS**, 3 source files. Broader API checking still has the previously recorded unrelated nullable `kind` diagnostic in `api/v1/sects.py`; no clean workspace-wide type-check is claimed. |
| New PostgreSQL regression `test_player_founding_count_is_durable_owner_scoped_and_refreshed` | **1 collected, not executed**. Covers six old responses behind 51 newer scene records, another owner's count, authoritative zero and same-session refresh. Requires explicit approval of the existing destructive fixture's disposable target. |

Browser fixtures do not prove a live BFF/backend connection; unrelated unmocked
reads logged connection refusals during the targeted run. No PostgreSQL target
was touched. The new durable-query regression remains an explicit database
acceptance gate, alongside existing unexecuted SQL gates. No economy cost, event
schema, migration, authorization boundary, feature default or release sequencing
changed. Action chapter selection now consumes the durable count.
Manual screen-reader, player, hosted, staging and release acceptance remain
unclaimed and deferred under the existing Sprint 28 entry decision.

### Sprint 31: Mobile Insight-to-Action and Decision Hierarchy

**Status (2026-12-30):** Implemented and verified locally. Device, player and
release acceptance remain separate; pending Sprint 30 PostgreSQL acceptance is
not waived by these frontend checks.

**Goal / priority:** P1: make the next supported action obvious on a phone without displacing the Chronicle or People.
**Depends on:** Sprints 29-30 and existing action preview/submission contracts.
**Audit mapping:** UX-05; UX-09's orientation and expedition-form hierarchy only.

| Task | Required work | Acceptance |
| --- | --- | --- |
| `LC-S31-01` | Provide labeled thumb-accessible Decisions access and coherent secondary More/Settings navigation. | Founding and returning states preserve allowed routes; active destination is clear; compact percentage pill is not the only discoverability cue. Back/return paths remain available. |
| `LC-S31-02` | Reduce competing pre-action promotions; compact budget and make the action list primary. | Compare same mobile fixture against first action at y approximately 646; the primary task is recognizable in the initial viewport. Preserve server cost/requirements/risks and confirmation. |
| `LC-S31-03` | Make orientation milestone-specific; separate required expedition choices from optional approach/detection detail. | No founding-response dead end for returning players; selected roster/investigator and retry payload survive disclosure changes; no hidden required fields or client-calculated outcomes. |
| `LC-S31-04` | Verify navigation, long names, touch keyboard, scroll end and safe-area behavior. | 390x844 plus desktop/narrower viewport; focused controls not stranded behind fixed navigation; route/gate/preview/replay regressions pass. Prepare an unprompted next-action task with a <=3-interaction hypothesis, not a claimed player result. |

**Exit:** Locally verified mobile action path, not measured usability/retention improvement. More contains secondary destinations; operator eligibility is finalized in Sprint 33.

#### Implementation and local acceptance

- **`LC-S31-01`:** Returning mobile navigation has Today, Chronicle, Decisions,
  People and a native More disclosure. Eligible secondary routes, Annals and
  Settings remain accessible without crowding the primary row. Early founding
  keeps Today/People and exposes Decisions only under the existing explicit
  milestone eligibility. More marks a secondary current destination, closes on
  navigation, and supports Escape with focus restored to its summary. Desktop
  navigation and authorization are unchanged; operator eligibility remains
  Sprint 33.
- **`LC-S31-02`:** Compacted the existing Momentum budget, shortened the header
  and moved the Realm promotion and physical-challenge panel after the standard
  action list. The 390x844 fixture asserts the first action's top is at most
  **440 CSS px** and its entire card is above the bottom navigation; the earlier
  audit reported approximately 646px. This is a local fixture comparison, not
  a new pre-edit capture or measured player improvement. Server cost,
  availability, ETA, risks, actor selection and native confirmation are retained.
- **`LC-S31-03`:** Both Today variants pass the shared milestone state into
  orientation. Returning/explicitly eligible keepers are directed to Decisions,
  not the missing founding response anchor; founding guidance names the current
  chapter. Required expedition leader/roster/strategy controls stay outside
  native optional approach/detection and evidence-investigator disclosures.
  Their selected values persist when collapsed and reopened.
  The retry regression exposed a pre-existing fresh-key-per-call submission
  hook. The caller now retains a player/sect/payload-scoped key until confirmed
  success, payload change or account/sect reset, and passes it to the hook.
  A failed transport retry after disclosure changes sends exactly the same body
  and key. This is mounted-session retry protection, not reload persistence.
- **`LC-S31-04`:** Verified 390x844 mobile, 320px reflow, 768px tablet and desktop,
  long sect and
  roster names, keyboard More recovery and last-action focus above fixed
  navigation. Navigation height and content/scroll padding include safe-area
  insets, including an explicit tablet breakpoint assertion that bottom padding
  is at least 112px rather than being overridden by general vertical spacing;
  actual nonzero hardware insets and soft-keyboard behavior were not
  measured. Inspected mobile/desktop Decisions screenshots generated by the
  focused route test; these are current after images, not Figma or visual-baseline
  acceptance.

| Local check | Result / limit |
| --- | --- |
| Targeted Chromium selector across `app-shell-policy`, `routes`, `realm-surfaces` and `historical-sites` | **31 passed**: Sprint 31 navigation/threshold/orientation plus Sprint 29/30 accessibility/truthfulness, preview failures/timing, founding gates/recap and expedition disclosure/retry compatibility. |
| Route-enabled historical-site traversal test | **1 passed**, including route-selection retention after collapsing/reopening the optional disclosure, offline boundaries and committed traversal versus pending expedition. |
| Focused mobile/desktop Decisions evidence rerun | **1 passed**; current after screenshots retained. This repeats a case in the 31-test integrated run, not an additional distinct acceptance case. |
| Frontend `npm run typecheck` and `npm run build:validation` | **PASS**. |

The primary next-action hypothesis is **Today -> Decisions -> choose action ->
confirm**: at most three interactions after reading, with server preview loading
between selection and confirmation. Prepare this as a later unprompted player
task, not a successful usability result. Browser fixtures include unrelated
unmocked BFF reads that logged backend connection refusals; no live database,
staging, player, balance or release proof is claimed. Existing feature defaults,
API/auth contracts, deterministic gameplay and deferred Sprint 28 entry gates
remain unchanged.

### Sprint 32: Character Attachment, Growth and Consequence Hierarchy

**Goal / priority:** P1/P2: make supported people and changes easier to recognize while preserving the living-story experience.
**Depends on:** Sprints 29-31 and stable owner-scoped reads. Sprint 27 owns new attribute integration; this sprint may improve existing supported records without waiting for unavailable attributes.
**Audit mapping:** UX-07; UX-09's dossier, Today, Sect/Evolution and Archive hierarchy.

| Task | Required work | Acceptance |
| --- | --- | --- |
| `LC-S32-01` | Lead person cards/dossiers with one recorded latest deed or stake and compact supported development change. | Who changed, actual value/delta where returned, qualifying outcome and source are accessible; absent history stays absent. No invented personalities, biographies, starting stats or seven-attribute placeholder bars. |
| `LC-S32-02` | Reuse existing consequence components for what happened / who / what changed / supported next step. | Narrative remains available; committed facts, interpretations and pending work stay distinct; every link uses an authorized returned ID. |
| `LC-S32-03` | Deduplicate hooks/source actions and progressively disclose empty/evidence-heavy history panels. | Canonical evidence and contested/absent states remain reachable; no loss of chronology or source provenance; no new standalone inventory/discovery screens. |
| `LC-S32-04` | Verify rich/sparse/error states and prepare later attachment/comprehension comparison. | Focused fixture/tests and viewport comparisons pass; prepare person recall, change/source finding and next-day recall hypotheses without recruiting or claiming human outcomes. |

**Exit:** Clearer supported person/change hierarchy, not proven attachment. Permanent development remains separate from any future contextual equipment effects.

**Status (2026-12-30):** Implemented and locally verified. Attachment,
comprehension, player, staging, balance and release acceptance remain open.

#### Implementation and local acceptance

- **`LC-S32-01`:** People cards lead with the latest *returned*
  participant-linked event type, simulation date, participant role and available
  recorded account. Missing events say unavailable in this record; a card never
  substitutes inferred personality or a fabricated deed. The dossier leads with
  one sourced latest event and puts supported server-returned attribute values,
  caps, change deltas and canonical source links in a compact at-a-glance panel.
  Full activity/rules/history explanation remains available in the existing
  development detail disclosure. Unsupported/absent fields stay omitted.
- **`LC-S32-02`:** The dossier uses `EventSourceLink` for its recent event and
  existing relationship/development sources. Returned participant role and
  event context are presented as recorded account, not evidence of hidden cause
  or gameplay outcome. The action-free UI does not alter server results, API
  contracts, permissions or feature defaults.
- **`LC-S32-03`:** Removed the duplicate latest-event context panel and duplicate
  source action. Additional context remains in a native disclosure; older
  participant-linked events remain in a separate disclosure and preserve
  chronology. The bounded-feed notice is shown once. Missing participant
  history remains explicit and does not appear as an empty lifetime claim.
- **`LC-S32-04`:** Verified a rich current event plus older record, sparse
  no-event card and dossier, existing event-read failure/retry, roster/identity
  flow, and one canonical event's continuity across Today, Chronicle, People
  and Story Thread. Keyboard Enter opens/closes the context disclosure. Captured
  and inspected 390x844 and 1440x900 dossier renders; both had no horizontal
  overflow. Screenshots are current synthetic-fixture renders, not Figma or
  player acceptance. No 320px, dark-theme, native screen-reader, 200%-zoom,
  hardware safe-area or soft-keyboard claim is made for this sprint.

| Local check | Result / limit |
| --- | --- |
| Targeted Chromium route selection (`Sprint 32`, People bonds, event continuity, and dossier read-failure retry) | **6 passed**. |
| Frontend `npm run typecheck` | **PASS**. |
| Frontend `npm run build:validation` | **PASS**. |

Browser fixtures logged unrelated unmocked BFF requests refused at
`127.0.0.1:18000`; targeted tests passed and do not claim a live backend path.
Later person-recall, supported-change/source-finding and next-day recall tasks
remain hypotheses only until real player validation is allowed by the Sprint 28
sequencing decision.

### Sprint 33: Recoverable Boundaries and Interface Consistency

**Goal / priority:** P2/P3: remove misleading success states and secondary-route friction.
**Depends on:** Sprints 29-32 and existing authentication/export/route contracts.
**Audit mapping:** UX-10, UX-11; account recovery remains bounded by the actual backend capability.

| Task | Required work | Acceptance |
| --- | --- | --- |
| `LC-S33-01` | Make operator navigation eligibility-aware without weakening authorization. | Ordinary players are not offered an operator dead end; approved operators retain access; backend/BFF 401/403 checks unchanged. |
| `LC-S33-02` | Distinguish local logout cleanup from confirmed server sign-out and surface clipboard/export failure. | Failed responses never show success; actionable retry/recovery; cache/session privacy preserved. Password recovery never implies an email was sent when the service is absent. |
| `LC-S33-03` | Unify Chains/Threads, Annals/Archive, active-route matching and appearance copy. | Deep links and labels agree; only the appropriate nested destination is active; settings describe the actual theme and controls. Preserve existing routes. |
| `LC-S33-04` | Consolidate candidate evidence and check Microsoft skill discovery after refresh. | Record invoked versus manually applied skill honestly; before/after functional/visual/accessibility evidence retained; Figma, screen-reader and human checks are not silently marked passed. |

**Exit:** Recoverable, consistent existing interface. No new dependencies or gameplay, no wholesale component replacement. Carry unverified checks and deferred player/staging gates into Sprint 28.

**Status (2026-12-30):** Implemented and locally verified. No candidate freeze,
deployment authorization or player/release acceptance is established.

#### Implementation and local evidence

- **`LC-S33-01`:** Desktop and mobile Operations navigation consumes authenticated
  `/api/auth/operator-eligibility`, keyed by the current player, online-only and
  private/no-store. The server verifies the player through the existing player
  API, then checks server-only `OPERATIONS_PLAYER_IDS` and configured
  `ADMIN_API_KEY`. Empty allowlists, unavailable/invalid reads, offline state and
  session reset hide the entry. The player projection has no operator-role
  field, so this explicit navigation allowlist avoids inventing a role from
  founding progression. It is **not** an authorization grant: existing direct
  Operations, BFF and backend admin guards are unchanged.
- **`LC-S33-02`:** Settings checks sign-out HTTP success. Network/HTTP failure
  purges local private cache/query data, stays on Settings, explicitly warns
  that the server session may remain active and permits retry. The logout BFF
  preserves retry cookies on backend revocation failure and clears cookies only
  after success. Clipboard absence/rejection and download-start exceptions have
  visible errors plus selectable recorded-text fallback; copy success is
  announced only after `writeText` resolves. Download means a browser download
  was started, not confirmed disk persistence. Password recovery still states
  that no email was sent and returns to sign-in; no reset service was added.
- **`LC-S33-03`:** Story Threads and Annals names agree across navigation and
  screen headings without changing routes or URL state. Segment-aware matching
  keeps unrelated prefixes inactive and selects Evolution without also selecting
  Sect. Settings describes the actual light/dark header toggle and mobile More
  menu. Sign-out and export controls reuse shared 44px button variants. The
  header Momentum label no longer reduces text opacity.
- **`LC-S33-04`:** The pre-review selected Chromium run passed **37 cases**, including
  **15 Sprint 33 cases**, existing admin/BFF refresh and CSRF checks, navigation,
  Sprint 29 contrast/reflow, Annals and sign-out cache-purge regressions.
  `npm run typecheck` and `npm run build:validation` passed.
  `.venv/bin/pytest tests/unit/api/test_admin_authorization_guards.py
  tests/unit/api/test_admin_metrics_api.py -q` passed **11 cases**. No database
  migration or destructive PostgreSQL test was required.
- **Post-review findings:** Logout now returns an explicit partial-session error
  whenever the refresh cookie is absent, whether or not an access cookie remains;
  local cookies are cleared, but server revocation is not claimed. Operator eligibility retries through the
  refresh-capable player BFF after an expired access token and only retries for
  the same player. The focused post-review Chromium selector passed **21 cases**,
  including all **17 Sprint 33 cases** and the existing BFF single-flight
  refresh regression. Typecheck, validation build and the 11 backend admin
  tests passed after these fixes.

Final frontend command (from `frontend/`):

```sh
npm run typecheck
PLAYWRIGHT_PORT=13000 npx playwright test tests/e2e/admin-authorization.spec.ts tests/e2e/routes.spec.ts --project=chromium --workers=1 --grep 'Sprint 33|admin operational dashboard'
npm run build:validation
.venv/bin/pytest tests/unit/api/test_admin_authorization_guards.py tests/unit/api/test_admin_metrics_api.py -q
```

Settings, Annals recovery and sparse Story Threads were captured at 390x844
and 1440x900 in both themes. Automated axe
WCAG 2 A/AA and 2.1 AA checks passed for those fixture states, with keyboard
focus, operator/reset/error visibility and horizontal reflow checks. Current
captures and the production-build runner output are retained in the task session's
`files/sprint33-verification/`. Pre-edit screenshots were not captured; source
findings and the initial failing contrast run are not a visual before/after
comparison. Microsoft's installed `frontend-design-review` skill was
**successfully invoked** in this session; the original audit's discovery failure
remains historical evidence, not the current invocation result. Figma canvas,
native screen reader, actual zoom/hardware, player comprehension and hosted
acceptance remain unverified. Synthetic BFF fixtures and the local stub backend
are not live-product proof; adjacent fixtures logged refused unmocked requests
to `127.0.0.1:18000`.

### Sprint 28: Final Candidate Acceptance and Closed-Alpha Readiness

**Updated entry (2026-12-29):** Final acceptance executes after Sprints 29-33 as well as the existing implementation/UI scope. Historical `LC-S28-*` identifiers remain unchanged. Include the remediation report, measured contrast, truthful progression/state tests, mobile navigation, person/change feedback and failure recovery in the candidate evidence manifest.

**Superseded interim PostgreSQL run (2026-12-09):** The initial dirty-worktree run passed the selected 17-test PostgreSQL/browser suite but did not prove that the exact matching legacy row survived migration. A first replay attempt correctly returned 409 because its sect UUID did not match the fixed hash; a later current-head replay used a replacement row and was not migration proof. These interim results motivated the corrected candidate-bound rerun documented in “Immutable Local Candidate And Remaining Owner Gates” above. Do not use this interim run as the legacy migration acceptance result. Both private clusters were test-owned, stopped, checked for closed ports, and removed; shared services were untouched.

**Current status (2026-12-30): Local readiness preparation executed; final
candidate acceptance remains blocked by incomplete implementation/UI scope
and external authority.** Sprint 25 has a concrete design for approval, not an
implemented or accepted result; no approved alpha exclusion exists. Historical
candidate freezes/reviews do not cover the current worktree. Real staging and
player studies remain deferred until all implementation sprints and the new UI
are complete. Dispositioning unfinished work does not satisfy entry or authorize
staging/player work. No current candidate freeze, hosted CI, staging, player,
balance, or release acceptance is claimed. Public release remains held.

**Goal:** After Sprints 19-27 and 29-33 and the integrated UI are complete,
validate one authorized candidate, including the growth/effect/history
explanation and UI remediation. Carry Sprint 13 hosted proof and Sprint 14/
player-feedback gates into this final phase. Unfinished work dispositioned as
no-go does not meet entry. Operational results alone do not authorize release.

**Entry gate:** All implementation sprints, including Sprint 25 character-status
work and UI, must be complete before real staging or player studies begin.
Deferral/exclusion does not satisfy this milestone; a scope change requires a
new explicit owner decision. The Sprint 25 design is not such a decision.
Sprint 18 historical local technical checks, independent review,
technical-review freeze, and vocabulary decisions are recorded; they do not
freeze the current candidate. After the milestone, confirm the authoritative
staging subscription/region, approved resource/cost scope, deployment candidate,
and rollback ownership before cloud writes. Staging technical/operational
approval requires actual deployed evidence; public release remains held.

| Task | Status | Required evidence or next action |
| --- | --- | --- |
| `LC-S28-00` Candidate and evidence manifest | Local preparation recorded; final freeze blocked | Earlier reviewed candidate predates the outcome work. Freeze/review a new candidate and rerun engineering gates with accepted/deferred attribute scope, database, balance, and attribution evidence. No push/release authorization. |
| `LC-S28-01` Staging preflight | Deferred by user | After implementation/UI completion, obtain target and provisioning/deployment approval. Prior inventory was empty. Verify actual revision, database/migration identity, configuration, scheduler, health, and rollback ownership; never expose secrets. |
| `LC-S28-02` Compatibility rehearsal | Deferred by user | On approved staging verify deployed API/BFF/worker ownership, replay, lifecycle, observability, and rollback. Rehearse attribute-effect controls and legacy compatibility; no automatic feature/focus enablement. |
| `LC-S28-03` Operational rehearsal and recovery | Deferred by user | Record cohort identity, `created_count`, `existing_count`, `missing_players`, outbox/activity, Chronicle attempts, retries/dead letters, drain/recovery, revisions, and thresholds. Zero Chronicle attempts fails the activity gate. Preserve redacted evidence; a report alone is not completed work. |
| `LC-S28-04` Product and player validation | Deferred by user | Approve the protocol only after implementation/UI completion. Gather genuine evidence that players understand why an agent grew, what changed in gameplay, and how to trace its source, including next-day recall. Synthetic fixtures/cohorts do not count. |
| `LC-S28-05` Final decisions | Deferred by user | Record separate candidate-bound Engineering/Operations/Deployment and Product/Narrative/Player/public-release decisions. Unresolved source/attribution, balance, privacy, database, or comprehension findings are explicit no-go/scoped deferrals, not silent promotion. |

#### Local readiness record and gated execution runbook (2026-12-30)

This is preparation evidence, not an immutable candidate manifest. The inspected
base is `60e2b5a14d7d98244d28851ee1b332607312e853` (`sprint 19`); the worktree
contains modified and untracked implementation files. The base SHA does not
identify those changes. Source Alembic head is `2026_12_29_0063`; no database
revision or migration parity was measured during this preparation.

| Check | Executed result | Limit |
| --- | --- | --- |
| `bash scripts/check_deploy_hardening.sh` | PASS | Static workflow contract only; no Azure connection or deployed proof. |
| `.venv/bin/pytest tests/unit/api/test_agent_development_api.py tests/unit/api/test_admin_authorization_guards.py tests/unit/api/test_admin_metrics_api.py -q` | 66 passed | Focused development/admin behavior, not full candidate acceptance. |
| `cd frontend && npm run typecheck && npm run build:validation` | PASS | Type contracts and local production build only; no hosted CI, staging, accessibility, or player proof. |
| `.venv/bin/pytest tests/integration/test_survival_retreat_postgres.py::test_repeated_hazard_first_responder_success_only --collect-only -q` | 1 collected | The latest wrong-role rejection/absent-legacy-row SQL regression is unexecuted. |

Execute the remaining gate in this order:

1. **Close entry prerequisites:** complete Sprints 29-33 and remaining
   implementation/UI work, including Sprint 25 after its design approval.
   A design specification, exclusion or deferral does not pass entry; changing
   the sequencing/scope requires a new explicit owner decision.
   Record Product/Balance's decision on the physical
   challenge attempt cost; preserve default-off flags pending separate rollout
   approval. Obtain explicit disposable PostgreSQL target approval before
   executing the pending regression and combined
   physical/route/Perception/retreat selector at `0063`, followed by
   `alembic check`. Collection does not close this gate.
2. **Bind the candidate:** freeze an authorized revision only after final edits.
   Record candidate SHA, scope/deferrals, exact verification commands/results,
   database target identity/head, and reviewers. Include Sprints 29-33 functional,
   visual, measured contrast, accessibility and failure-recovery evidence.
   Rerun applicable engineering/build/browser and hosted CI gates for that
   revision. Any subsequent code change invalidates the affected evidence.
3. **Approve staging before access:** record subscription, region, resource
   scope, cost owner/budget, provisioning/deployment authority and rollback owner.
   Only then use `scripts/check_staging_rehearsal_access.sh` with explicit target
   names and `AUTO_REGISTER_PROVIDERS=false` for non-registering preflight.
   Do not inherit a script's default resource names as approved targets.
4. **Rehearse the deployed candidate:** verify actual API/BFF/worker revisions,
   database identity, configuration, scheduler ownership, health, legacy replay,
   accepted-work drain and rollback. Keep feature/focus flags unchanged without
   explicit rollout authority.
5. **Measure operations:** after approved synthetic cohort bootstrap, retain
   `created_count`, `existing_count`, `missing_players` and actual enqueue/work
   evidence. Run `scripts/staging_alpha_rehearsal_report.sh` only against the
   approved target with owner-agreed thresholds and metric date. Retain the
   redacted report and raw samples, chronicle attempts, retry/dead-letter and
   drain/recovery evidence. Zero chronicle attempts fails the activity gate;
   default zero retention thresholds are not product acceptance.
6. **Validate with real players:** after entry and protocol approval, assess who
   improved, the qualifying event, actual bounded gameplay effect, source
   tracing and next-day recall. Record genuine participant evidence and
   owner-agreed success criteria; fixtures and synthetic cohorts do not qualify.
7. **Decide separately:** Engineering, Operations/Deployment, Product/Narrative/
   Player and public-release owners record candidate-bound decisions. Each
   missing or failed gate is no-go or an explicit scoped deferral, not a pass.

No staging access, provisioning, deployment, database writes, player sessions,
feature enablement, commit or push occurred in this preparation. The existing
`scripts/local_alpha_readiness_gate.sh` was not run: its broad backend and browser
execution is not a substitute for approved database targets and candidate-bound
verification.

**Focus branch:** All three labels are user-approved and Sprint 18 technical verification is complete. Local compatibility checks may continue; rehearse compatible readers/workers with focus off on explicitly authorized staging only after all implementation sprints and the new UI are complete. Enabling either focus flag requires separate explicit validation/rollout approval. Rollback disables new submissions first while compatible workers drain committed actions. Player-facing paired-flag comprehension/feedback is deferred with the other studies.

**Local evidence organization (2026-12-03):** `git status --short` shows a dirty worktree with modified and untracked files; `git log -1` reports base commit `a7c10979d8d773b1a04b738f6606147952a2f853`, not an approved candidate. `.venv/bin/alembic heads` reports source head `2026_12_03_0054`; this is not a database revision or migration proof. Sprint 18 local checks and skipped real-browser cases are recorded above. No staging, migration, database write, participant session, deployment, or flag change was performed for final acceptance.

**Exit:** After all implementation/UI is complete, including Sprint 25, owners
decide staging readiness from candidate-bound evidence.
Missing infrastructure, failed thresholds, unmeasured work, unresolved
privacy/source/attribution or balance, and ambiguous revisions are no-go.
Product/Player and public-release acceptance remain required. Execute local
verification first, then obtain staging/cost authority; private-database proof
never grants shared-target authority.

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
| 19 | `LC-S19-UI` | Specify attribute labels, source links, status states, and mobile hierarchy before expanding the panel | Contract distinguishes numeric storage from labeled-bar presentation, unavailable from not-started, and supported labels from inferred identity |
| 20 | `LC-S20-UI` | Verify existing Wisdom compatibility and Discovery contracts without new dossier bars | Attribution/balance review is not a UI-only correction; no unverified effects or private caching |
| 21 | `LC-S21-UI` | Explain committed research output and Wisdom contribution in existing results | Pre-award capability, real output change, and permanent growth are distinct; focus/legacy behavior preserved |
| 22 | `LC-S22-UI` | Expose eligible traversal and committed novelty/result feedback | Pending/blocked/completed, first/repeat traversal, participants, and actual effects are distinct |
| 23 | `LC-S23-UI` | Explain confirmed detection and detector without leaking unknown facts | Only authorized detection facts appear; predictions are not committed outcomes |
| 24 | `LC-S24-UI` | Present supported hazard response and actual mitigation/retreat | Responder, failure/success, and changed consequence explicit; no safety guarantee |
| 25 | `LC-S25-UI` | Explain measured sustained route-work and its actual budget effect after implementation | Performer/work/outcome/source explicit; pending is not completion; omit Endurance until supported, never add an empty bar |
| 26 | `LC-S26-UI` | Explain supported physical challenge, performer, and result | Training label/submission is not completion; omit Strength if deferred |
| 27 | `LC-S27-UI` | Integrate accepted growth, history, and contextual capability into the dossier | Unsupported attributes omitted; accessible, private, honest mobile/desktop states |
| 29 | `LC-S29-UI` | Repair measured theme/contrast and accessibility defects | AA contrast, essential 44px targets, headings/focus and reflow; retain existing tokens/components |
| 30 | `LC-S30-UI` | Make progression, standing and lifecycle presentation truthful | Canonical milestone/standing inputs; no invented reputation, readiness or outcomes |
| 31 | `LC-S31-UI` | Make mobile Decisions and secondary navigation discoverable | Clear labeled action entry; required choices, previews, retry state and source paths preserved |
| 32 | `LC-S32-UI` | Surface people, supported growth and consequences concisely | Actual deed/change/source visible; absent/contested history remains explicit |
| 33 | `LC-S33-UI` | Make account/export/operator boundaries recoverable and consistent | Honest success/failure, authorization intact, consistent route/theme language |
| 28 | `LC-S28-UI` | Evaluate integrated UI on the final candidate after remediation | Candidate-bound evidence; actual later player/staging decisions separate from fixture checks |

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