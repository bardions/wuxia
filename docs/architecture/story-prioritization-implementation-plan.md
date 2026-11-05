# Story Prioritization System: Implementation Plan

**Date:** 2026-11-03
**Status:** Repository validation slice implemented; default-off rollout, staging calibration, and broader source-domain acceptance remain gated. See Section 10.
**Design source:** [Story Prioritization System](../design/story-prioritization-system.md)
**Scope:** Add a deterministic, read-only persistent StoryThread projection to post-founding Today. A snapshot is anchored to the latest canonically committed simulation date; thread progression is event-driven and independent of date boundaries. Do not change gameplay outcomes, Chronicle generation, or the founding chapter contract.

## 1. Goal and Guardrails

Build a bounded Today issue with one optional Main Story, 2-5 Secondary Stories, up to 8 Character Updates, and no exhaustive Background Life feed. It must remain bounded from 5 to 500 members.

- Rank only committed canonical events and explicit structured links.
- Keep candidate selection deterministic, versioned, replay-stable, and separate from gameplay and AI prose generation.
- Preserve source event IDs, participant IDs, and returned person/event destinations.
- Do not produce a filler story, a fabricated aggregate, or a claim based on missing data.
- Keep the existing six-chapter Arrival/founding/recap path intact.
- Keep the current Chronicle generation score and journal budgets independent of the player-facing tier policy.
- Do not add a new gameplay event, schedule, resource, activity gate, or simulation mutation.

## 2. Current Code Facts and Risks

- `frontend/components/dashboard/today-view-model.ts:getTodayViewModel` uses `events[0]` and can fall back to `agents.slice(0, 3)`, but it is called by `TodayContainer` for the early/founding flow. This work must not replace or alter that founding selector.
- `DashboardScreen` in `frontend/components/dashboard/dashboard-screen.tsx` routes early/founding players to `TodayContainer`; its post-founding branch renders the Chronicle-first dashboard and founding recap. The story issue belongs in this post-founding branch for v1.
- `frontend/lib/api.ts:getEvents` calls `GET /api/v1/events` without window, limit, or offset parameters. The API in `src/wuxia/api/public.py` defaults to 50 events and permits up to 200; it does not return the proposed four-tier story issue.
- `src/wuxia/application/chronicle_pipeline.py` ranks and budget-fits facts for Chronicle generation. Its score and limits are generation inputs, not a player-visible tiering contract.
- The current `src/wuxia/domain`/repository structures and event query/index behavior must be confirmed before choosing a new module or migration. Do not assume the existing page of events contains every candidate needed for the story window.

These facts support a new query/read-model boundary rather than a larger client-side ranking over whatever events happen to be cached. Existing tests include the founding view-model cases in `frontend/tests/e2e/f12-view-models.spec.ts`, route behavior in `frontend/tests/e2e/routes.spec.ts`, visuals in `frontend/tests/visual/core-routes.spec.ts`, and API ownership patterns in `tests/unit/api/test_public_tenant_isolation.py`.

## 3. Primary Code Surfaces

| Surface | Planned ownership |
| --- | --- |
| Pure selector | New deterministic selector module in the existing domain/application convention; confirm placement before coding. |
| Query and API | Sect-scoped read route in `src/wuxia/api/v1/sects.py`, response schema in `src/wuxia/api/schemas.py`, query/service wiring through `src/wuxia/application/ports.py` and `src/wuxia/application/backend_services.py`, and bounded SQL read in `src/wuxia/infrastructure/database/repositories.py`. Reuse existing ownership enforcement. |
| Frontend contract | `frontend/lib/types.ts`, `frontend/lib/api-schemas.ts`, `frontend/lib/api.ts`, `frontend/lib/query-keys.ts`, and `frontend/lib/hooks.ts`. |
| Post-founding Today | `frontend/components/dashboard/dashboard-screen.tsx` plus a dedicated story-issue view model and domain components. Do not change `today-view-model.ts` or `today-container.tsx` for v1. |
| Verification | Add selector/query/API cases in focused backend tests; extend `frontend/tests/e2e/f12-view-models.spec.ts` for pure frontend mapping, `frontend/tests/e2e/routes.spec.ts` for route states, and `frontend/tests/visual/core-routes.spec.ts` for bounded render states. |

## 4. Proposed Architecture

```text
canonical committed events + explicit participant/relationship/memory/thread evidence
  -> transactionally materialized StoryThread projection
  -> bounded, owner-scoped candidate query
  -> pure deterministic story selector (policy versioned)
  -> validated StoryIssue response
  -> Next.js BFF / TanStack Query
  -> Today story issue view model and bounded UI
```

The selector returns references and typed facts, not new canonical events. Initial summaries should use structured, already-authored factual fields; AI may render prose only after selection and only from the returned fact set. A narration failure must not change story membership or hide the canonical facts.

### Response contract to finalize in Phase 0

Read-only route: `GET /api/v1/sects/{sect_id}/story-issue`. The persistent `thread_id` identifies an ongoing situation; the `snapshot_id` identifies the bounded Today selection for a sect, latest committed simulation date, and policy version. `StoryIssue` returns:

- `snapshot_id`, `policy_version`, and `as_of_simulation_date` (the latest run with committed deterministic state, even if Chronicle prose is pending);
- `main_story`: one candidate or an explicit no-eligible-story state;
- `secondary_stories`: zero to five candidates;
- `character_updates`: zero to eight person-linked notices;
- each candidate's source event IDs, participant IDs, supported structured facts, and occurred-at value where available.

V1 omits `activity_summary`; add it only after a canonical, bounded count source is proven. Do not return internal scores to the UI or add opaque prose as evidence. Dormancy advances after three completed simulation dates without a meaningful linked event by default; it does not use UTC or rolling real-world time. The projection is persisted because continuity and lifecycle state outlive one snapshot.

## 5. Phased Implementation

### Phase 0: Freeze behavior and fixture set

**Work**

- **Accepted:** latest canonically committed simulation date anchors the snapshot and dormancy clock; StoryThread identity persists independently across dates.
- Confirm v1 applies only to post-founding Today. The founding path remains on `TodayContainer`; revisiting it requires a separate parity decision after v1.
- **Accepted:** Main Story eligibility requires a committed canonical event, an identifiable affected person, and an explicit unresolved question or consequence. Main ranking is human stakes, consequence visibility, relationship impact, explicit continuity, novelty, recency, then canonical event ID.
- **Accepted lifecycle:** `OPEN`, `ACTIVE`, `ESCALATING`, `DORMANT`, `RESOLVED`, `SUPERSEDED`. Only linked committed events advance/escalate; only explicit canonical resolution/supersession links close a thread. Pending chain rows do not establish issue state.
- Confirm which additional producer families emit explicit unresolved-question/consequence and thread-transition facts. Do not infer missing transitions from prose, severity, or participant overlap.
- Fix starter fixtures for 5, 50, and 500 members, including ties, missing relationships/memories, overlapping participants, multiple events in one thread, and a quiet window.
- **Accepted bounds:** evaluate at most 500 materialized candidates; staging target is 500 members, 5,000-10,000 canonical events, 500 relationship rows, and 365 simulated dates. Query targets: P50 <= 100 ms, P95 <= 250 ms, P99 <= 500 ms. Verify these against staging; do not claim them from unit tests.
- Calibrate the proposal's ordering against hand-reviewed examples; keep policy values versioned and out of player UI.

**Exit gate**

- Signed behavior table for tier capacities, tie-breaking, quiet state, story deduplication, diversity, and no-backlog behavior.
- Every candidate claim maps to a canonical source field.
- Product accepts that Chronicle prose does not choose the stories.

### Phase 1: Pure deterministic selector

**Work**

- Add a pure selector in the owning domain/application module after repository conventions are confirmed. Keep it independent of FastAPI, SQLAlchemy sessions, LLM providers, and frontend components.
- Proposed focused module/test pair: `src/wuxia/domain/story_prioritization.py` and `tests/unit/domain/test_story_prioritization.py`, subject to existing domain package conventions.
- Implement candidate grouping only through explicit canonical thread/root-event relationships.
- Apply deterministic ordering, stable tie-breaks, tier capacities, source-event deduplication, participant diversity, and bounded update rotation.
- Include policy version in selector output for reproducibility; do not expose scores.
- Define empty, partial-evidence, and no-eligible-main outcomes as typed states, not fabricated copy.

**Focused tests**

- Same input plus policy version yields byte-for-byte identical membership/order.
- Same-time events resolve by stable canonical ID.
- One source event cannot appear in multiple tiers.
- Main is optional; secondaries stay within 0-5; updates stay within 0-8 and at most one per person.
- Missing thread/relationship/memory facts do not create inferred links or claims.
- Repeated issues rotate eligible member updates without indefinitely excluding a low-frequency member; high-severity override is deterministic.
- Selection never mutates event, relationship, memory, or simulation state.

**Exit gate**

- Pure selector tests pass for 5/50/500-person fixtures and property-style cardinality/dedup cases.
- Scoring and ordering are approved using sanitized candidate traces.
- Run `.venv/bin/pytest tests/unit/domain/test_story_prioritization.py`.

### Phase 2: Bounded canonical query and read contract

**Work**

- Add a query service/repository read path over the materialized projection; do not reconstruct thread state by scanning raw/lifetime event history at request time.
- Implement the proposed route in `src/wuxia/api/v1/sects.py`; add a focused API test such as `tests/unit/api/test_story_issue_api.py` and a PostgreSQL query test such as `tests/integration/test_story_issue_query_postgres.py`.
- Enforce sect ownership using the existing authenticated API pattern. Use the same-origin BFF, cookies, schemas, and cache ownership conventions.
- Add indexes only if query-plan and volume tests show they are needed; migrations must be forward-only and idempotent.
- Prefer a dedicated read-only story-issue endpoint over assembling a complete story feed from multiple client requests. Do not silently reinterpret the current `GET /events` page as a complete candidate set.
- Validate the response with backend schemas and frontend Zod schemas. Return no aggregate unless its count is derived from the same supported bounded record set.
- Keep the issue read-only, private to the owning sect, and safe for replay. Do not cache additional private site/evidence data.

**Focused tests**

- API tests cover ownership denial, sect scoping, ordering, window boundaries, limits, and schema shape.
- PostgreSQL integration tests exercise the query against 5/50/500-member fixtures and a high-event-volume window; use the repository's `.venv/bin/pytest` convention.
- Query plans and returned candidate counts demonstrate bounded retrieval. If query cost grows with lifetime history, stop and revise the query before frontend integration.
- Run `.venv/bin/pytest tests/unit/api/test_story_issue_api.py tests/integration/test_story_issue_query_postgres.py` plus the ownership regression test `tests/unit/api/test_public_tenant_isolation.py`.

**Exit gate**

- Endpoint returns a deterministic, validated, bounded `StoryIssue` for the same canonical window.
- Cross-sect data is never returned; no gameplay write or outbox event is emitted.
- Query latency/row bounds meet agreed staging targets at 500 members.

### Phase 3: Frontend integration in Today

**Work**

- Add a query key, validated API client, and TanStack Query hook for the story issue.
- Add a dedicated Story Issue view model and components for Main Story, Secondary Stories, and Character Updates. Keep Background Life hidden in v1; only consider an aggregate in a later version if a canonical bounded count source is proven.
- Render the returned tiers in the post-founding `DashboardScreen` branch. Do not change `getTodayViewModel`, `TodayContainer`, or their `events[0]`/roster behavior in this v1 slice; that code serves the separate founding journey.
- If a story candidate has no resolved people, render only its supported event facts and do not substitute the first roster members.
- Keep the founding chapter path and its action submission/recap behavior unchanged. Do not adapt founding events into the new DTO in v1.
- Preserve links to the source event and person pages. Keep current Chronicle prose optional and separate from candidate selection.
- Add loading, genuinely quiet, stale, failed/retry, partial-data, and offline read-only states. No story mutation or offline queue is introduced.
- Keep the Today screen editorial and bounded: do not render all event pages, all 500 members, story scores, or an infinite feed.

**Focused tests**

- Extend `frontend/tests/e2e/f12-view-models.spec.ts` for tier counts, source links, missing people, duplicate suppression, and stable presentation.
- Extend `frontend/tests/e2e/routes.spec.ts` for loading/quiet/error/stale/offline and story-to-event/person navigation; run with `cd frontend && npm run test:e2e:chromium -- tests/e2e/routes.spec.ts`.
- Extend `frontend/tests/visual/core-routes.spec.ts` for representative 5-, 50-, and 500-member fixtures; run with `cd frontend && npm run test:e2e:visual -- tests/visual/core-routes.spec.ts` and assert rendered card counts remain capped.
- Run `cd frontend && npm run typecheck && npm run build` after focused behavior and visual checks pass.

**Exit gate**

- Existing Arrival/founding behavior remains unchanged in targeted tests.
- Today renders only returned tiers and keeps every visible claim linked to source data.
- All states remain readable and functional at the supported viewports.

### Phase 4: Staging calibration and rollout

**Work**

- Replay sanitized canonical traces through both old Today behavior and the new selector; review missed high-impact events, repeated cast, false clusters, quiet windows, and member coverage.
- Use counters/diagnostic logs for policy version, candidate count, tier count, and query duration. Do not log player prose or expose internal scores; follow existing privacy/telemetry policy.
- Roll out behind the repository's existing feature-toggle convention if one applies. Otherwise retain a reversible route/container switch until acceptance; do not add an unowned flag system.
- Compare behavior and query performance at staged rollout sizes. Keep Chronicle generation untouched.

**Exit gate**

- Owner approves representative issue samples and documented remaining edge cases.
- No increase in simulation writes, LLM calls, or outbox work.
- Stable replay, authorization, privacy, and performance checks pass.
- Rollback restores the prior Today selector without data migration or user-data cleanup.

## 6. Verification Matrix

| Risk | Required verification |
| --- | --- |
| Event importance confused with Chronicle-generation score | Unit tests assert independent policy/version; no use of LLM threshold as UI threshold. |
| Thread grouping invents causality | Only explicit source/thread IDs group events; near-miss fixtures remain separate. |
| Large rosters become dashboard/feed | 5/50/500 fixtures assert fixed caps and bounded DOM/card count. |
| Popular members crowd out other active members | Consecutive-window fixtures test deterministic rotation and high-impact override. |
| Hidden events are lost or altered | Compare canonical event/state hashes before and after read; query emits no writes. |
| Fabricated activity or quiet state | Empty and partial-query fixtures distinguish successful quiet from read failure. |
| Scope leak | API integration tests verify player/sect ownership boundaries. |
| Story or source duplicates | Cross-tier event/person identity assertions. |
| Expensive unbounded reads | PostgreSQL query plan, candidate/row bounds, and representative 500-member load test. |

## 7. Non-Goals

- Changing the event scoring formula used by `chronicle_pipeline.py`.
- Asking an LLM to choose, rank, cluster, or suppress stories.
- Changing simulation priorities, event severity, relationships, memories, Momentum, timing, or outcomes.
- Adding reactions, popularity ranking, social engagement metrics, or a full activity stream.
- Showing every hidden event through an expandable "all stories" list.
- Making a database migration unless Phase 0 proves persisted rotation state is necessary.

## 8. Rollback and Open Decisions

**Rollback:** Revert the Today route to its previous view-model path while leaving canonical event data untouched. The issue read is read-only, so rollback requires no compensation event or destructive data change.

**Remaining implementation risks:**

- Source coverage opens relationship-tension threads from negative relationship opportunities and discovery threads only from successfully materialized expeditions with acquired artifacts. The approved internal outcome command now produces explicit relationship resolution/absorption events; no score-based automation or player-facing closure control exists. Generic site/discovery eligibility and their question-specific closure predicates remain unsupported.
- The 500-candidate path passes local PostgreSQL integration tests. Representative staging query/HTTP latency, concurrent simulation workloads, full source-link truncation/fairness calibration, and player acceptance remain unverified. Read-only staging preflight found the expected API Container App absent.
- The API/runtime and frontend/build switches are implemented using existing configuration conventions and default off. Keep the prior Today presentation until the temporary validation switch meets its removal criteria in Section 10.

## 9. Remaining-Scope Closure Plan (2026-11-04)

**Status:** Closure checklist; Section 10 records implementation, accepted exceptions, and outstanding external gates. This checklist is not a staging-completion claim.

Implement in the order below. Existing successful artifact-recovery expedition issues remain supported; expanding eligibility must not reinterpret every site or discovery as an unresolved human situation. Production resolution and supersession require approved source-domain facts, not merely a callable projection method.

### A. Validate Canonical Transition Declarations

**Owner:** Story Issue application boundary and the owning event producer.

- Define one versioned structured declaration on canonical events: schema version, transition, target thread ID, source-family key, and any replacement thread ID or unresolved-fact reference required by that transition. Use a typed validator; reject malformed and unknown declarations.
- Update `StoryIssueProjectionService.apply_explicit_transition` to load and validate that declaration. Its requested transition, thread, replacement, and question must exactly match the canonical source. Same-sect event existence alone is insufficient authority.
- Validate root, consequence, participants, and replacement references against same-sect canonical records. Questions must be producer-authored from explicit facts, never inferred from summary text. OPEN requires an affected person and a declared unresolved fact, not an arbitrary event reference.
- Reject self-replacement, replacement cycles, terminal replacement targets, and conflicting replay of the same source event. Identical replay must preserve membership, state, and provenance without incrementing continuity.
- Persist the domain outcome, canonical declaration, thread transition, and provenance atomically in the producer's transaction. No commits inside the projection adapter and no extra outbox channel.
- Rebuild/replay must use the source's recorded simulation-date association and policy version, not the latest run date at replay time. Keep real-world timestamps separate from simulation dates.

**Tests/gate:** Add positive, malformed, missing-declaration, cross-sect, conflicting-replay, rollback, and replacement-cycle cases to the existing focused domain/API/PostgreSQL test homes. A forged service argument cannot resolve or supersede any thread, even when it names a valid same-sect event.

### B. Wire Resolution And Supersession At Their Owners

**Owner:** Relationship and discovery outcome services; product approves the predicates before coding.

- Inventory existing structured outcome producers and record a source-to-transition table. Start with relationship outcomes and the expedition/discovery interpretation boundary. Do not equate an expedition finishing with the human discovery question being resolved.
- For relationship resolution, require a canonical outcome that explicitly addresses the episode's original tension and names its source thread/root and affected people. Positive score movement, friendship status, successful training, elapsed time, and "possible reconciliation" prose are not resolution evidence.
- If no such owning outcome exists, approve a bounded deterministic resolution command and its factual inputs separately. Do not add a player "resolve story" control or make the presentation layer decide the outcome.
- Supersession requires an explicit canonical absorption/replacement outcome linking the original episode and an eligible replacement. A higher-ranked Main Story, same cast, or similar prose never supersedes a thread. Preserve both histories and cite the absorbing event.
- Wire one producer family at a time after A passes. Ensure delayed chain beats cannot reopen terminal episodes, new episodes remain distinct, and dormant threads reactivate only through supported source links.

**Tests/gate:** Producer-to-API PostgreSQL tests must prove open -> advance -> resolve, open -> supersede, dormant -> reactivate, and later independent episode creation. Include near misses and concurrent/retried delivery. Each supported closure must be reproducible solely from committed event declarations.

### C. Expand Site And Discovery Sources Without Filler

**Owner:** Historical-site, expedition, and discovery services, under the historical-sites architecture contract.

- Create an allowlist table for each proposed producer: qualifying outcome, affected person/role, unresolved fact, thread/root link, question template, visibility, and resolution owner. Unsupported rows remain disabled.
- Retain the successful-expedition predicate: materialized success, non-empty structured artifact UUIDs, persisted initiator/participants, existing site, and explicit producer-authored question. Add failure, artifact-free, malformed-artifact, missing-initiator, and replay near-miss tests.
- A site-origin event may establish a place without establishing a human issue. A generic discovery may record a fact without leaving a question. Keep both out unless their owning producer declares the additional supported human consequence.
- A question template must describe a genuinely open condition with a defined closure predicate; a generic "what does this mean?" sentence cannot by itself prove unresolved tension.
- Reuse a thread only through explicit source/entity links identifying the same situation. Do not cluster all events for a site, artifact, or person into one story. Expeditions never create sites, and public site existence never grants access to private issue evidence.
- Preserve supplied participant, relationship, memory, and event provenance. Do not fabricate Memories or alter Relationships or Agent goals to make an issue eligible.

**Tests/gate:** Add a positive case and near misses for each enabled source family, including foreign/private evidence and canonical state hashes before/after reads. Update the design and Figma source-coverage notes only after producer and API tests pass.

### D. Prove The Read Model And Performance In Staging

**Owner:** Query service and operations.

- Close known read-model exceptions first: standalone updates currently read a bounded date slice of canonical events. Materialize person-update candidates at owning write boundaries, or obtain explicit acceptance of that bounded exception; do not describe the whole endpoint as projection-only meanwhile.
- Ensure participant and provenance limits cannot silently omit the highest-ranked eligible thread or label truncated results quiet. Preserve cross-tier event deduplication using explicit source links, not just opening/latest IDs.
- Build sanitized 5/50/500-member fixtures, including 500 relationships, 365 simulation dates, 5,000-10,000 canonical events, many resolved threads, and more than 500 eligible candidates. Document deterministic candidate truncation and its fairness tradeoff.
- Capture `EXPLAIN (ANALYZE, BUFFERS)` for the candidate, participant, source-link, simulation-anchor, and update queries. Require indexed, sect-scoped retrieval without lifetime-history reconstruction; add a forward-only index migration only when the measured plan warrants it.
- Measure both database-query duration and authenticated endpoint duration separately. Use fresh sessions, cold/warm runs, and representative concurrent reads plus simulation writes. Report sample size, environment, load, and P50/P95/P99; a 20-read local fixture is not staging percentile proof.
- Acceptance remains P50 <= 100 ms, P95 <= 250 ms, P99 <= 500 ms for the agreed read-query workload, with at most 500 story candidates evaluated. Explicitly document any separate HTTP latency target.
- Record policy version, candidate/tier counts, truncation state, projection freshness, and query duration using existing privacy-safe metrics/logging conventions. Do not log prose, participant names, private site facts, or internal ranking values.

**Gate:** Commit a sanitized rehearsal report with fixture specification, query plans, latency distribution, concurrent/replay/ownership results, and remaining risks. Missing staging access is an explicit blocker, not a passed gate.

### E. Calibrate And Roll Out Reversibly

**Owner:** Product, narrative review, frontend, and operations.

- Hand-review sanitized ongoing-story examples for false closure, false clusters, hidden high-impact events, repeated cast, dormant reactivation, honest quiet, and missed-day returns. Review Agents, Relationships, Memories, and Events as separate provenance sources.
- Verify loading, quiet, stale, unavailable, partial, offline read-only, and event/person navigation states. Preserve Arrival, all six founding responses, and recap; no new styling decision is required by this plan.
- Use an existing rollout mechanism if verified. Otherwise explicitly approve a small reversible deployment/container switch; do not invent a general-purpose flag system. Keep the prior Today presentation available until acceptance.
- First compute comparison selections in staging without showing them or creating LLM calls/gameplay work. Then enable for internal owners, a bounded invited cohort, and finally the accepted population, reviewing errors, latency, projection freshness, and factual correctness at each gate.
- Pause or roll back on any privacy leak, unsupported claim/closure, unexpected gameplay mutation, duplicate canonical event, or sustained latency-budget breach. Restore the prior Today presentation; retain canonical history and projection records without destructive cleanup.

**Gate:** Owner signs representative issues and the staging report. Verification proves no additional gameplay outcomes, LLM calls, or independently scheduled work were introduced solely for prioritization.

### F. Repair The Existing Migration Policy Violation

**Owner:** Migration maintenance; independent small change, suitable to do first.

- Change only `2026_10_23_0042_worker_failure_metrics.py:downgrade()` from `pass` to `raise NotImplementedError(...)` as required by the repository's forward-only checker.
- Preserve its revision ID, parent, upgrade SQL, tables, and indexes. This is a rollback-policy correction, not a schema migration; do not rewrite deployed upgrade behavior or downgrade any database.
- Run `.venv/bin/python scripts/check_forward_only.py`, `.venv/bin/alembic heads`, and a fresh disposable PostgreSQL upgrade through head. Existing deployed revision stamps must remain valid.

**Gate:** The whole-chain forward-only checker passes. If repository release policy forbids even a downgrade-stub edit to an applied revision, obtain an explicit maintainer-approved checker exception; a new revision cannot repair this source-level checker failure.

### Completion Evidence

Run the existing focused backend files for selector, relationship consumer, chain engine, Story Issue API, ownership regression, projection PostgreSQL, and historical-site/expedition PostgreSQL behavior using repo `.venv`. Run frontend route/view-model tests, the Figma pilot, and 5/50/500 bounded-render checks. Do not use the volume-resetting integration gate against an existing local database.

Close these open points only when canonical closure producers are wired, every enabled site/discovery predicate has positive/near-miss/replay tests, staging performance and rollout reports are accepted, and the forward-only checker is green. Until then, label each unsupported family and external gate explicitly; passing projection unit tests is not production completion.

## 10. Closure Implementation And Validation Runbook

**2026-11-04 approvals:** Implement an internal explicit relationship-outcome command; retain the bounded daily canonical-event query for standalone Character Updates as an accepted exception; add a temporary default-off deployment switch. These approvals do not authorize automatic reconciliation from scores, generic discovery eligibility, or cloud resource provisioning.

### Implemented Boundaries

- `StoryIssueDeclaration` validates schema/policy version, source family, recorded simulation date, target thread, original episode root for closure, and optional replacement/unresolved facts. `apply_explicit_transition` requires an exact match to the declaration persisted on the source event. Missing/unknown declarations and forged arguments are rejected before writes.
- Successful expedition declarations additionally require materialized success, non-empty artifact UUIDs, and an owned persisted initiator. Pending, failed, artifact-free, malformed, and untagged sources cannot open issues. Broader question/closure predicates for generic sites and discoveries remain disabled pending domain-specific approval.
- `StoryIssueOutcomeService.record_relationship_outcome` is the approved internal canonical producer. It requires the owning player, exact episode/root, 1-32 canonical evidence IDs linked to the affected histories, timezone-aware occurrence time, an explicit resolve/absorb decision, and an idempotency key. Absorption also requires a distinct active replacement in the same sect. It atomically writes typed `story.thread.resolved` or `story.thread.superseded` world events, canonical event/participants, the existing outbox entry, and the projection transition. It does not change relationships, memories, agent goals, resources, or combat outcomes.
- The outcome command is not exposed as a player "resolve story" control and does not run automatically on score changes. Its recorded outcome is an explicit owning-domain decision, not an inference that cited events themselves prove reconciliation. Calling orchestration must preserve that distinction.
- Explicit transitions replay using their recorded declaration date; they do not move to the latest simulation date at replay time. Identical command retries return the same canonical outcome; conflicting payload/key reuse fails.
- Complete historical rebuilding of legacy relationship roots without recorded source-date declarations still requires an explicit backfill/rebuild policy; do not claim that current explicit-transition replay tests prove every legacy producer replay path.
- Standalone Character Updates intentionally retain the bounded sect/date-scoped canonical-event query. The entire endpoint must not be described as projection-only. The accepted exception must be included in rehearsal plans and latency samples.
- Read diagnostics contain policy version, candidate/tier counts, candidate-limit saturation, and read duration only. They do not contain prose, names, private site facts, source identifiers, or internal ranking values. Candidate-limit saturation is diagnostic, not proof that all eligible history was examined.
- Migration `0042` now raises `NotImplementedError` on downgrade; its revision/parent and upgrade SQL are unchanged. The whole-chain forward-only checker passes.

### Temporary Default-Off Switch

API configuration: `STORY_ISSUES_ENABLED=false` by default. Frontend build configuration: `NEXT_PUBLIC_STORY_ISSUES_ENABLED=false` by default. Enable both explicitly for a validation deployment; neither creates a separate flag platform. The API returns 404 while disabled. The frontend keeps the prior Today presentation and does not request the Story Issue projection while disabled. Founding Today remains unchanged in either mode.

`NEXT_PUBLIC_*` values are compiled into the Next.js bundle. Changing the frontend setting requires a rebuild/redeployment, not just changing the runtime container environment. To roll back presentation, redeploy the frontend built with the switch false, then disable the API setting. Retain the current event-reading code and projection tables; do not roll binaries back past support for newly recorded event kinds, downgrade the database, or delete canonical outcomes.

Keep the switches temporary. Remove them only after reviewed evidence supports improved understanding, attachment, and return motivation, with no privacy or latency regressions. Do not remove them merely because automated tests pass.

### Instrumentation And Interpretation

When Story Issues are enabled, the browser may report `viewed`, `source_opened`, `person_opened`, `comprehension_clear`, and `comprehension_unclear` through the authenticated same-origin BFF to the sect-owned interactions endpoint. The payload is restricted to snapshot ID, policy version, and an allowlisted event name; free text and private evidence are rejected. Existing `ENABLE_SERVER_TELEMETRY` controls persistence. Offline reports are not queued, and telemetry failure cannot block story reading/navigation.

The optional Clear/Unclear response is a self-report, not objectively measured comprehension. Source/person clicks are usage only. Validate actual comprehension in moderated sessions by asking who changed, what happened, and which canonical source supports the explanation. Assess attachment and motivation through participant recall and stated reasons to return; do not optimize ranking from clicks or feedback.

### Rehearsal And External Blocker

Use the existing read-only staging preflight:

```bash
AUTO_REGISTER_PROVIDERS=false bash scripts/check_staging_rehearsal_access.sh
```

The 2026-11-04 check found `wuxia-staging-rg`, but the expected `wuxia-api-staging` Container App was absent. No providers were registered, no resources were provisioned, and no deployment was performed. Staging acceptance and general rollout remain blocked until the operator supplies the correct existing app/resource identifiers or provisions the approved environment separately.

After staging is available and representative sanitized fixtures exist, set `POSTGRES_INTEGRATION_URL` directly in the terminal without putting credentials in reports, and run:

```bash
.venv/bin/python scripts/rehearse_story_issues.py --sect-id <owned-synthetic-sect-uuid> --samples 200 --concurrency 4
```

The command uses read-only transactions, fresh sessions, sanitized `EXPLAIN (ANALYZE, BUFFERS)` output, and service-read P50/P95/P99 samples. It does not seed data, reset volumes, measure authenticated HTTP latency, exercise concurrent simulation writes, or certify fixture representativeness. Its `query_budget_met` result alone is not staging acceptance. Include those missing measurements and product review in the rehearsal report before expanding beyond internal validation.
