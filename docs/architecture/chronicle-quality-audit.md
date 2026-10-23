# Chronicle Quality Audit

**Sprint:** 4, Chronicle Quality  
**Audit date:** 2026-10-20  
**Scope:** Event selection, relationship coverage, memory coverage, cast coverage, and consequence visibility. All selection is deterministic. Narrative providers remain presentation-only.

## Quality Issues Found

1. **Selection was salience-heavy and coverage-light.** Severity and event-type weights could fill the cap with similar event types or the same cast. Participant count rewarded group events but did not reward previously unseen participants.
2. **Memory bonus depended on caller order.** `_memory_bonus` used the first four linked signals; the worker memory query had no ordering, was unbounded, and could supply a large unrelated backlog.
3. **Personal journals could surface unrelated old state.** Candidate agents included any character with any stored memory, and journals could quote a current relationship projection whose `last_event_id` was not among today's selected events.
4. **Budget fitting stopped too early.** One fact line that exceeded remaining character budget stopped selection, even if later compact facts would fit.
5. **Sparse-day prose filled gaps with unsupported anticipation.** Default hooks predicted tomorrow's sparring, trials, rumors, and lineage/social effects without a canonical scheduled event.
6. **Repeated prose could survive grounding.** Grounding checks factual support, not exact repeated paragraphs.
7. **Memory coverage is intentionally bounded and subjective.** Selected canonical memory signals influence event ranking and journals; a source-linked shortlist may also enter the LLM prompt only as an explicitly attributed recollection, enforced by the memory-aware grounding contract below. It is not objective proof of the remembered event.

## Implemented Deterministic Ranking

Every event gets a base score with an auditable scoring trace:

- `severity * 100`
- event-type weight
- memory bonus from up to four deterministically ordered memories linked to that event, capped at 20
- relationship bonus from relationship state whose `last_event_id` is that event, capped at 18; explicit relationship-type transitions receive an additional bonus
- canonical sect-evolution discovery and feud-resolution bonuses
- specialization/type bonus
- up to five recorded participants at 1.5 points each
- the existing +25 authored Chapter 1 opening/response bonus

After base ranking, budget fitting deterministically adds up to +3 for an event type not yet represented and +2 for each of up to three previously unseen participants. Ties resolve by base score descending, event time ascending, then event UUID. The selector skips facts that do not fit remaining character budget instead of abandoning all later candidates. If a custom budget cannot fit any fact, it preserves the smallest single canonical event and records that exception in its reasons.

## Memory Selection

The worker now reads at most 500 pre-day, same-sect memory rows and joins the source-preferred ID (`source_event_id`, falling back to legacy `event_id`) to a real same-sect event before day end. Source-less, malformed, cross-sect, and future-source rows cannot become Chronicle recollections. The query prioritizes rows whose source/event ID matches that day's canonical event set, then importance, absolute emotional weight, timestamp, and UUID. The application shortlist:

1. includes only source-linked memories for agents participating in candidate events;
2. prioritizes memories attached to candidate events and their severity;
3. orders by bounded importance, emotional weight, recency, agent/event/memory IDs, and summary;
4. selects at most three memories per agent and 30 total for the first ranking pass;
5. repeats selection against the final selected events and cast for journal/hook coverage; every selected memory must source one of those selected events.

The pipeline result exposes selected memory IDs for audit. The worker joins `coalesce(source_event_id, event_id)` to a real event in the same sect before day end, so malformed and cross-sect source IDs are excluded. Journals only use relationship rows whose `last_event_id` is among selected events. Journal candidates come from the selected cast and their selected memories, not an unrelated archive backlog.

## Coverage And Visibility

- **Event selection:** type and participant diversity are considered after the strongest base-ranked event, preserving high-salience evidence while making room for a different event class or character.
- **Relationships:** only a bond whose last source event is selected can appear in a character journal as a current event consequence. The Chronicle's structured hooks continue to use relationship data, but do not invent a cause from an unrelated bond.
- **Memories:** stable selection drives event ranking and per-agent journals. The final recollection set is source-linked only to selected events and is sent separately to the storyteller as subjective memories with memory/source-event IDs. Grounding accepts a sentence only in the exact form `Owner remembers: selected summary`; paraphrased, unattributed, source-less, cross-sect, future-source, or unselected memory claims fail closed. This prevents a remembered account from being presented as independently verified or attributed to today's unrelated event.
- **Cast:** journals remain limited by `max_journal_entries`, but stable severity/memory/relationship scoring and UUID tie-breaking select from the selected event cast. Each selected event remains participant-backed.
- **Consequences:** recorded `future_hook`, `social_pressure`, `what_happens_next`, and `next_question` remain eligible. No default tomorrow pressure or generic outcome is manufactured when those fields are absent. Sparse records say the explanation/next step is not recorded.
- **Repetition:** exact duplicate paragraphs are removed after grounding, preserving the first occurrence. This does not claim semantic paraphrase detection.

### Ranking Formula And Tie-Breaks

Base event score:

```text
severity * 100
+ event-type weight
+ event-linked memory bonus (0..20)
+ event-linked relationship bonus (0..18)
+ canonical discovery / feud resolution bonus
+ sect-specialization event bonus
+ min(participant_count, 5) * 1.5
+ authored Chapter 1 bonus (25)
```

Greedy selection bonus after the first event: `+3` for an event type not yet selected and `+2` per newly covered participant up to three. Candidates must fit the remaining fact-character budget. The next event is selected by adjusted score descending, base score descending, `occurred_at` ascending, then UUID ascending. If a custom budget cannot fit any first event, the shortest fact is preserved as a single-event overflow.

Memory ordering is event-linked first, linked-event severity descending, importance descending, absolute emotional weight descending, timestamp descending (UTC-normalized), then agent/event/memory UUID and summary. The initial list is capped at 30 memories and three per agent; the final selected-event shortlist repeats the same cap for the selected cast. This preserves memory coverage without allowing arbitrary database row order to change results.

## Remaining Risks And Deferred Fixes

1. Memory summaries are capped to a short excerpt for prompt cost. The agent-memory endpoint supports stable `limit`/`offset` pages (up to 50 each), and the profile can page through older saved rows. This provides access to all saved rows through the endpoint, not proof every subjective recollection was materialized.
2. Exact paragraph de-duplication does not catch paraphrase or template repetition. Measure repeated event/phrase frequency in generated chronicles before adding semantic deduplication.
3. High-severity event scores can still dominate variety bonuses by design. Revisit weights only against captured chronicle quality data, never by weakening factual priority blindly.
4. Automated tests establish stable selection and provenance, not whether chronicles sustain player return. Validate with a moderated diary/return study and retention cohorts.

## Regression Coverage

- `tests/unit/application/test_chronicle_pipeline.py`: deterministic type/cast diversity, event-linked memory/relationship bonuses, input-order independence, memory quotas, source-less memory exclusion, exact duplicate paragraph removal, and sparse-day non-inference.
- `tests/unit/application/test_chronicle_grounding_pipeline.py`: accepted attributed recollections and rejected paraphrased/unattributed claims, alongside event grounding, locale failures, and deterministic fallback.
- `tests/unit/domain/test_chronicle_grounding.py` and `tests/unit/infrastructure/test_storyteller.py`: exact attributed recollections and safe prompt serialization.
- `tests/unit/api/test_chronicle_and_memory_read_api.py` and `frontend/tests/e2e/annals-and-memories.spec.ts`: stable owner-scoped offset pagination, validation, and browser access beyond the first memory page.
- `tests/integration/test_daily_world_postgres.py`: real worker/Chronicle flow across three days, replay, determinism, transaction rollback, and fresh-session narration recovery. This also exercises the bounded SQL memory read.
- Final bounded validation on 2026-10-20: 159 Chronicle/API/memory-focused unit tests, 9 PostgreSQL daily-world integration tests, and 2 memory-pagination browser tests passed; frontend typecheck passed and editor diagnostics found no errors in touched files.
- Chronicle generation remains one call per sect-day at most; there are no new gameplay writes, schema changes, or AI decision paths. These automated checks do not prove improved retention; evaluate with real player cohorts.
