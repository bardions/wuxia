# Story Prioritization System: Implementation Plan

**Date:** 2026-11-03
**Status:** Proposed; implementation has not started.
**Design source:** [Story Prioritization System](../design/story-prioritization-system.md)
**Scope:** Add a deterministic, read-only story issue for Today. Do not change simulation, event creation, Chronicle generation, or the founding chapter contract.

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

- `frontend/components/dashboard/today-view-model.ts:getTodayViewModel` uses `events[0]` as the current event. When its participants do not resolve, it falls back to `agents.slice(0, 3)`. This is not a valid story selection or participant-coverage policy for the new system.
- `DashboardScreen` in `frontend/components/dashboard/dashboard-screen.tsx` loads events, agents, relationships, and Chronicles separately. Today currently derives its view model from the client-held events and agents.
- `frontend/lib/api.ts:getEvents` calls `GET /api/v1/events` without window, limit, or offset parameters. The API in `src/wuxia/api/public.py` defaults to 50 events and permits up to 200; it does not return the proposed four-tier story issue.
- `src/wuxia/application/chronicle_pipeline.py` ranks and budget-fits facts for Chronicle generation. Its score and limits are generation inputs, not a player-visible tiering contract.
- The current `src/wuxia/domain`/repository structures and event query/index behavior must be confirmed before choosing a new module or migration. Do not assume the existing page of events contains every candidate needed for the story window.

These facts support a new query/read-model boundary rather than a larger client-side ranking over whatever events happen to be cached.

## 3. Proposed Architecture

```text
canonical committed events + explicit participant/relationship/memory/thread evidence
  -> bounded, owner-scoped candidate query
  -> pure deterministic story selector (policy versioned)
  -> validated StoryIssue response
  -> Next.js BFF / TanStack Query
  -> Today story issue view model and bounded UI
```

The selector returns references and typed facts, not new canonical events. Initial summaries should use structured, already-authored factual fields; AI may render prose only after selection and only from the returned fact set. A narration failure must not change story membership or hide the canonical facts.

### Response contract to finalize in Phase 0

Proposed read-only `StoryIssue` response:

- `issue_id` or equivalent stable window key and `policy_version`;
- `main_story`: one candidate or an explicit no-eligible-story state;
- `secondary_stories`: zero to five candidates;
- `character_updates`: zero to eight person-linked notices;
- optional `activity_summary`, present only when backed by the bounded canonical query;
- each candidate's source event IDs, participant IDs, supported structured facts, and occurred-at value where available.

Do not return internal scores to the UI. Do not add opaque prose as evidence. Finalize the actual route, DTO field names, issue window, and whether a rotation cursor is needed before writing the API contract.

## 4. Phased Implementation

### Phase 0: Freeze behavior and fixture set

**Work**

- Product/engineering agree on the canonical issue window and what makes a Main Story eligible.
- Confirm which structured fields represent material consequence, relationship transition, event-linked memory, and explicit story-thread continuity. If a link is absent, do not infer it from narrative text.
- Decide whether update rotation can be derived from a stable issue key or needs persisted presentation state. Prefer no migration; any persisted state requires a separate data/retention justification.
- Fix starter fixtures for 5, 50, and 500 members, including ties, missing relationships/memories, overlapping participants, multiple events in one thread, and a quiet window.
- Calibrate the proposal's ordering against hand-reviewed examples; keep thresholds/weights versioned and out of player UI.

**Exit gate**

- Signed behavior table for tier capacities, tie-breaking, quiet state, story deduplication, diversity, and no-backlog behavior.
- Every candidate claim maps to a canonical source field.
- Product accepts that Chronicle prose does not choose the stories.

### Phase 1: Pure deterministic selector

**Work**

- Add a pure selector in the owning domain/application module after repository conventions are confirmed. Keep it independent of FastAPI, SQLAlchemy sessions, LLM providers, and frontend components.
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

### Phase 2: Bounded canonical query and read contract

**Work**

- Add a query service/repository read path that retrieves only the agreed issue window and the structured evidence required by Phase 0.
- Enforce sect ownership using the existing authenticated API pattern. Use the same-origin BFF, cookies, schemas, and cache ownership conventions.
- Add indexes only if query-plan and volume tests show they are needed; migrations must be forward-only and idempotent.
- Prefer a dedicated read-only story-issue endpoint over assembling a complete story feed from multiple client requests. Do not silently reinterpret the current `GET /events` page as a complete candidate set.
- Validate the response with backend schemas and frontend Zod schemas. Return no aggregate unless its count is derived from the same supported bounded record set.
- Keep the issue read-only, private to the owning sect, and safe for replay. Do not cache additional private site/evidence data.

**Focused tests**

- API tests cover ownership denial, sect scoping, ordering, window boundaries, limits, and schema shape.
- PostgreSQL integration tests exercise the query against 5/50/500-member fixtures and a high-event-volume window; use the repository's `.venv/bin/pytest` convention.
- Query plans and returned candidate counts demonstrate bounded retrieval. If query cost grows with lifetime history, stop and revise the query before frontend integration.

**Exit gate**

- Endpoint returns a deterministic, validated, bounded `StoryIssue` for the same canonical window.
- Cross-sect data is never returned; no gameplay write or outbox event is emitted.
- Query latency/row bounds meet agreed staging targets at 500 members.

### Phase 3: Frontend integration in Today

**Work**

- Add a query key, validated API client, and TanStack Query hook for the story issue.
- Add a dedicated Story Issue view model and components for Main Story, Secondary Stories, Character Updates, and optional Background Life aggregate.
- Replace post-founding `events[0]` selection with the returned Main Story. Remove the `agents.slice(0, 3)` fallback from the new story issue path; show an honest no-participant/partial-evidence state instead.
- Keep the founding chapter path and its action submission/recap behavior unchanged. Decide explicitly whether the story issue is used only after founding or whether the existing canonical founding event is adapted into the same DTO without changing the founding contract.
- Preserve links to the source event and person pages. Keep current Chronicle prose optional and separate from candidate selection.
- Add loading, genuinely quiet, stale, failed/retry, partial-data, and offline read-only states. No story mutation or offline queue is introduced.
- Keep the Today screen editorial and bounded: do not render all event pages, all 500 members, story scores, or an infinite feed.

**Focused tests**

- View-model tests for tier counts, source links, missing people, duplicate suppression, and stable presentation.
- Playwright route tests for loading/quiet/error/stale/offline and story-to-event/person navigation.
- Visual captures at 390, 768, and 1280 widths for representative 5-, 50-, and 500-member fixtures; output card counts remain capped at every roster size.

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

## 5. Verification Matrix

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

## 6. Non-Goals

- Changing the event scoring formula used by `chronicle_pipeline.py`.
- Asking an LLM to choose, rank, cluster, or suppress stories.
- Changing simulation priorities, event severity, relationships, memories, Momentum, timing, or outcomes.
- Adding reactions, popularity ranking, social engagement metrics, or a full activity stream.
- Showing every hidden event through an expandable "all stories" list.
- Making a database migration unless Phase 0 proves persisted rotation state is necessary.

## 7. Rollback and Open Decisions

**Rollback:** Revert the Today route to its previous view-model path while leaving canonical event data untouched. The issue read is read-only, so rollback requires no compensation event or destructive data change.

**Decisions required before implementation:**

- What existing canonical window defines one issue, especially when a player misses several days?
- Which event/thread field is authoritative for continuation and resolution?
- Is a story thread considered active through a structured lifecycle/status or only by recent linked events?
- Can fair rotation derive from an existing issue key, or would it require persisted presentation state?
- What query-latency and candidate-row bounds are acceptable in staging?
- Which existing feature-toggle pattern should guard rollout, if any?
