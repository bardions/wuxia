# Living Chronicle Sprint 0: Readiness Record

**Date:** 2026-11-04
**Scope:** Evidence audit, candidate scenario contract, research preparation, and read-only staging preflight.
**Original exit recommendation:** `REWORK THE SCENARIO`.
**Current technical recommendation:** `READY WITH NAMED BLOCKERS` for the bounded local Phase 1 slice; not product acceptance or deployment authorization.
**Current status:** The user subsequently directed implementation of the bounded plan. Local gameplay code and default-off gates are implemented; 69 focused backend unit/API tests, frontend typecheck, enabled/disabled view-model tests, and mocked browser transitions pass. The earlier live clean-account walkthrough predates the gates; enabled-flag live retest, product acceptance, human research, and staging remain outstanding.
**Sprint 0 boundary:** No gameplay code, migration, Azure resource, deployment, or participant session was created or changed during the original Sprint 0 audit itself.

## Initial Audit Snapshot (Before Implementation)

At the time of the original evidence audit, the existing founding opening was only a candidate: it lacked a structured situation key, its response effects did not establish the later implemented record dispositions, the next scene was not selected by the prior branch, and no family-specific closure predicate was wired. The existing training response also cost Momentum. The bounded follow-up implementation and its current status are recorded below.

The focused existing founding-journey test module passes. That verifies service-level event, relationship, memory, and deterministic fallback behavior; it does not prove a clean-browser walkthrough, player comprehension, attachment, or retention.

## Baseline Evidence At Initial Audit

| Surface | Verified behavior | Status for this sprint |
| --- | --- | --- |
| Opening scene | Registration creates a canonical `founding_era` ritual event and participants. Its text is selected from persisted cast-profile fields; the selected lead and elder are introduced by the scene. The scene and its tension are prose fields, not a structured issue/situation identity. | Implemented; candidate baseline, not a frozen universal scenario |
| Response UI | Today presents a target disciple and response options, then submits `train_disciple`, target ID, response kind, and an idempotency key. | Player-reachable in code; not browser-walked in this pass |
| API authority | The route checks sect ownership; the service checks target belongs to the sect and allowlists the three founding response kinds. | Implemented; focused behavior tests pass |
| Immediate event | The service charges the existing Momentum cost and writes an immediate training event with response kind, participant target, consequence, and response-specific context. | Implemented; resource gate and generic training event classification are risks to review |
| Relationship | The event links a relationship event. `stay_with_them` uses `SHARED_TRAINING`; both `ask_what_they_saw` and `invite_them_to_speak` use `PUBLIC_PRAISE`. | Implemented; two player responses currently share one interaction kind |
| Memory | Source-linked hooks are written for the selected person and elder when available. They are generated from the response-specific deterministic summaries. | Implemented; source-linked, but not proof that the content was independently witnessed |
| Later founding scene | The next chapter index is derived from completed founding-event count. The next scene content is chosen for that chapter, not selected by the previous response; earlier response facts are copied into the scene context. | Implemented; does not yet prove branch-conditioned later canonical continuation |
| Story Issue lifecycle | Bounded Story Issue API/projection and an internal explicit outcome service exist. The founding response handler does not itself declare this opening as a situation-keyed issue or establish its family-specific closure. | Reusable infrastructure; opening-thread contract not implemented |
| Research | Prior Playtest #3 protocol and setup artifacts exist. The study is not evidence that this proposed branch passes Phase 1; no new Sprint 0 participant session was run. | Protocol adapted below; player acceptance remains outstanding |

Evidence sources: [founding scene provisioning](../../src/wuxia/application/auth_service.py), [action and consequence producer](../../src/wuxia/application/backend_services.py), [Today response flow](../../frontend/components/dashboard/today-container.tsx), [owner-checked action route](../../src/wuxia/api/public.py), [founding memory hooks](../../src/wuxia/domain/agents/memory_hooks.py), and [focused founding journey tests](../../tests/unit/application/test_founding_choice_journey.py).

### Initial Evidence Classification

- **Implemented and tested:** persisted cast-specific opening event; owner-checked targeted response; immediate response-context event; linked relationship event; source-linked memory hooks; deterministic Chronicle fallback; idempotency behavior covered in adjacent focused tests.
- **Player-reachable but not validated here:** clean-account Today response and source/person navigation. No browser account walkthrough or participant observation was run for this record.
- **Internal/reusable but not connected to this opening:** Story Issue explicit outcome service and bounded issue projection.
- **Proposed:** situation identity linked to an exact root; truly distinct response semantics; a canonical later fact that differs by prior response; an explicit closure producer/predicate.
- **Blocked:** staging access and any staging acceptance; participant comprehension/recall evidence.

**Verification run:** `.venv/bin/pytest tests/unit/application/test_founding_choice_journey.py -q` -> `18 passed in 0.03s`.

## Original Candidate Scenario Card (Before Implementation)

This was a candidate only at the time of the initial audit. It used one authored founding opening variant as a source to inspect, not as a universal situation or evidence of prior attachment. The implemented V2 situation contract is described in the implementation follow-through section.

| Field | Candidate / status |
| --- | --- |
| People | The persisted founding elder and selected lead disciple from one clean test fixture. The opening event introduces them; do not call them familiar before the player has met them. |
| Concrete disagreement | In one authored variant, the elder challenges the disciple's account of a courtyard incident; the disciple says an important detail was missed. Other persisted lead profiles encode different situations, so the exact fixture must be selected and inspected before recruitment. |
| Current response choices | Stay with the disciple; ask the elder about the concern; invite the disciple to answer publicly. These are currently represented by `stay_with_them`, `ask_what_they_saw`, and `invite_them_to_speak`. |
| Immediate canonical source | The existing targeted response event, linked relationship event, participant, and available source-linked memory hooks. |
| Situation key/root link | **Missing.** Opening event ID is available as a root, but no structured situation/object key currently distinguishes the disputed account from other pair episodes. |
| Later branch consequence | **Missing as a demonstrated causal contract.** The next chapter follows completed-response count and its own response; copying prior response text into the next scene is continuity, not proof that the earlier choice changed a later canonical action. |
| Still unresolved | **Product decision required.** Specify the exact factual condition that remains open after each response; a generic question about trust is not sufficient. |
| Closure predicate | **Missing.** Define a canonical follow-up fact that can acknowledge, contest, or withdraw the disputed detail. Relationship score movement, memory text alone, or a Chronicle line must not close it. |
| Momentum | The existing response action spends Momentum and can fail for insufficient balance. Decide whether this is an optional existing action cost or an unacceptable gate on understanding/response; do not silently waive or increase the cost in implementation. |
| Unknown/not asserted | Whether the elder intentionally omitted the detail, whether the disciple is correct, what a witness remembers absent source evidence, and whether either person trusts or forgives the other. |

### Current Branch Semantics

| Response | Current event/relationship behavior | Sprint 0 assessment |
| --- | --- | --- |
| `stay_with_them` | Immediate event says the disciple explains the detail; relationship interaction is `SHARED_TRAINING`; memory category is friendship. | Relationship kind describes an activity, not specifically the listening/solidarity represented by the situation. |
| `ask_what_they_saw` | Immediate event says the elder explains his concern and the disciple listens; relationship interaction is `PUBLIC_PRAISE`; memory category is friendship. | The action label is ambiguous about whose account the player hears; distinct from the third branch in prose, not in relationship interaction kind. |
| `invite_them_to_speak` | Immediate event says the disciple answers publicly; relationship interaction is also `PUBLIC_PRAISE`; memory category is promotion. | Different audience/recording context is plausible, but its canonical effect and future implication need explicit approval. |

The service writes all three as training events. Do not interpret text differences as sufficient proof of a mechanically or socially distinct outcome. Any future branch must preserve refusal or continued disagreement as a legitimate result and must not make positive bond movement synonymous with closure.

## Initial Source And Ownership Map (Before Implementation)

| Flow step | Current owner | Sprint 0 finding |
| --- | --- | --- |
| Persisted opening and cast profile | `AuthService._record_foundation_scene`; cast-profile fields are stored during roster provisioning | Root event and participants exist; situation key/object identity does not |
| Select person and response | Today `Response` / `supportChosenAgent` | Player chooses one of up to three disciples and one of three response kinds; action remains Momentum-priced |
| Validate and execute | `/api/v1/sect-actions` -> `SectActionService.execute_action` | Ownership and target-in-sect checks exist; normal command is reachable; responses are founding-specific |
| Canonical response | `SectActionService` plus event repository | Immediate event records chosen response/consequence; chapter progression counts events, not a typed episode state machine |
| Relationship | `RelationshipService.apply_interaction` | Event linkage exists, but two choices map to the same interaction kind |
| Memory | `build_founding_response_memory_hooks` and memory service | Hooks cite the response event; memory is a projection, not independent evidence that the scene occurred |
| Issue lifecycle/read | Story Issue projection/outcome/read services | Existing bounded machinery is available, but this founding episode is not explicitly opened/closed through it |
| Player proof | Existing Playwright/unit suites and moderated protocol | Automated checks are not a substitute for clean-account browser walkthrough or participant measures |

## Research Packet

The [Phase 1 follow-up addendum](people-before-sect-playtest-protocol.md#living-chronicle-phase-1-follow-up-addendum) records the current proposed sample and primary gates: 5-10 moderated usability participants; at least 80% identify the affected person and supported change within 60 seconds; at least 80% distinguish committed choice from the unchosen alternative and name the consequence; at least 70% recall one person and a specific encounter at next-day follow-up.

These are predeclared targets, not results. The older Playtest #3 protocol remains historical evidence and uses different thresholds. Do not merge samples or relabel its results. Recruit only after Product/Narrative reviews the implemented V2 fixture, both response meanings, the still-open condition, and the `dispute_preserved` closure. No participant was recruited or contacted as part of the audit or subsequent local walkthrough.

## Operations Record

- Workspace check: existing modified/untracked work was present before Sprint 0 edits; it was preserved. No clean-worktree claim is made.
- Migration head: `2026_11_03_0043`.
- Read-only command: `AUTO_REGISTER_PROVIDERS=false bash scripts/check_staging_rehearsal_access.sh`.
- Result: Microsoft.App, Microsoft.KeyVault, Microsoft.ContainerRegistry, and Microsoft.DBforPostgreSQL were already registered; `wuxia-staging-rg` exists; check stopped because `wuxia-api-staging` was not found. Provider registration was disabled. No cloud resource was created or changed.
- Consequence: staging deployment, staging performance, and enabled staging usability remain blocked. This does not block local deterministic Sprint 1 engineering after its semantic contract is approved.

## Original Audit Decision

### `REWORK THE SCENARIO`

This was the correct recommendation before implementation and clean-account evidence existed. The user then directed implementation of the bounded slice. The questions below were the original blockers and now have these local dispositions:

1. **Resolved locally:** The situation key and exact root are persisted for the compatible V2 opening kernel and validated by the response service.
2. **Resolved locally:** Record-both and defer-for-review are distinct canonical choices; defer permits the dispute to continue, and review may close only as `dispute_preserved`.
3. **Resolved locally:** The review condition and explicit completion event are persisted; neither branch declares factual truth.
4. **Resolved locally:** The separate response command costs zero Momentum, including when the sect has none.
5. **Bounded:** The immediate record decision and same-session review are implemented. A later branch-conditioned daily continuation remains Sprint 2 scope.

The clean-account browser walkthrough is complete, as recorded below. A formal Product/Narrative interpretation review, moderated comprehension and next-day recall, and staging evidence remain open.

## Current Exit And Remaining Gates

**Technical recommendation:** `READY WITH NAMED BLOCKERS` for this bounded local slice.

- Local domain/API behavior, replay, projection visibility, and both clean-account browser branches passed before the paired default-off rollout gates; the enabled-flag live rerun remains open.
- Product/Narrative still needs to accept the two dispositions as understandable player choices.
- Moderated comprehension and next-day recall have not been run; no attachment or retention claim is made.
- Staging is blocked because the last read-only preflight did not find `wuxia-api-staging`; no resource was provisioned.
- Sprint 2's later daily continuation remains unimplemented; do not infer it from the immediate branch-specific scene.

Do not broaden content or start Phase 2 until applicable player-value and operational gates pass.

## Implementation Follow-Through

The subsequent implementation is recorded in [the sprint plan](living-chronicle-next-evolution-sprint-plan.md#implementation-follow-through). The scenario is available to default V2 casts only when the simulation-owned `overlooked_detail` kernel is selected. V1 and other V2 openings are unchanged. The new route has owner validation, a strict situation/root contract, stable idempotency, no Momentum cost, and an atomic event plus Story Issue projection. `record_both_accounts` closes the record-handling question without resolving factual truth; `defer_for_review` remains open; `complete_review` may close only as `dispute_preserved`.

No relationship or memory mutation is emitted because current domain vocabularies would misrepresent this act. The opening and response events preserve the people, choice, and canonical record state.

**Verification completed:**

- `.venv/bin/pytest tests/unit/application/test_founding_situation_contract.py tests/unit/application/test_founding_cast_version_selection.py tests/unit/application/test_auth_founder_roster.py tests/unit/api/test_story_issue_api.py tests/unit/application/test_story_issue_contract.py tests/unit/application/test_founding_choice_journey.py -q` -> 69 passed.
- Isolated Postgres: `tests/integration/test_founding_situation_postgres.py tests/integration/test_story_issue_query_postgres.py` -> 3 passed, including foreign actor/sect root rejection, ineligible/malformed roots, repeated/terminal responses, injected rollback and retry, and bounded issue visibility.
- Frontend `npm run typecheck` passed; `f12-view-models.spec.ts` passed 9 tests; the new courtyard Today browser test and the existing founding-response browser test passed.

## Clean-Account Walkthrough (2026-11-04)

**Environment:** Disposable, volume-free Postgres on `localhost:5433`, migrated to head; eight bootstrap accounts split across V2 seeds 1 and 2; API on `127.0.0.1:8000`; separate frontend on `127.0.0.1:3022`; Chromium at 390x844. Existing containers and the earlier 3021 preview were not touched. The disposable database and temporary credentials were removed after the walk.

**Eligible V2 seed:** Login -> Arrival -> Today showed the courtyard record and two responses. `record_both_accounts` returned HTTP 201, cost 0, unchanged Momentum, and no relationship event. The consequence stated both accounts remained disputed. Proceeding showed the branch-specific next scene preserving both without confirming either claim.

**Deferred V2 seed:** Login -> Arrival -> Today -> `defer_for_review` returned HTTP 201, cost 0, unchanged Momentum, and no relationship event. The next scene offered `complete_review`; submitting it returned HTTP 201 and closed the review as `dispute_preserved`, explicitly leaving the factual disagreement unresolved.

**Result:** Both player-reachable paths passed on separate fresh accounts against the real local API/database before the paired default-off rollout gates were added. This is historical functional evidence, not verification of the currently gated configuration. Rerun with `STORY_ISSUES_ENABLED=true` and `NEXT_PUBLIC_STORY_ISSUES_ENABLED=true` against disposable Postgres. It does not measure comprehension or attachment; no participant took part.

**Remaining external gates:** Moderated comprehension and next-day recall, product review of whether the two record dispositions are understandable, staging deployment/performance, and any production rollout. The last read-only staging preflight found `wuxia-api-staging` absent. This implementation is not player-acceptance or deployment sign-off.