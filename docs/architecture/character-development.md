# Character Development Pilot

Sprint 16 introduces one tracked attribute: **Wisdom**, sourced only from completed,
explicitly assigned research. This is a bounded vertical slice, not a seven-stat
framework. No other character attributes are inferred or zero-filled.

## Evidence contract

A growth award requires all of the following canonical facts:

- The scheduled action row is resolved and represents `research`.
- The row has an explicit `acting_agent_id` and a resolution event.
- The resolution event is a `DISCOVERY` in the same sect, occurs at the scheduled
  completion time, and carries the lifecycle's structured research evidence tags.
- The actor is still an agent in that sect and is an `INITIATOR` participant in
  the resolution event.

An unassigned action, event target, unrelated discovery, free-form event context,
memory, chronicle, or AI output cannot award Wisdom. Research subject and difficulty
are not currently persisted, so this pilot treats completed assigned research as
one task class and does not claim novelty or difficulty-based learning.

## Deterministic rule

Wisdom is an integer from 0 to 100. For current value `v < 100`, the award is
`ceil((100 - v) / 20)`, which yields 5 points at 0–19, 4 at 20–39, 3 at 40–59,
2 at 60–79, and 1 at 80–99. At 100, the award is 0. The ruleset version is
persisted with every growth record; changing the curve requires a new version.

The first recorded award creates a value from the formula, rather than asserting
that a character had a tracked value before the pilot began. Growth is descriptive
only and does not alter action outcomes, skill XP, cultivation, Momentum, or other
simulation state.

## Persistence, replay, and reads

`agent_attribute_growth_records` is the provenance ledger. A source action can
award Wisdom only once; each record references both its scheduled action and
canonical event. The current value in `agent_attribute_states` is updated in the
same action-lifecycle transaction as event completion. A failed transaction
therefore rolls back both the event and growth. The uniqueness constraint and
existing lifecycle idempotency make replay safe.

`GET /api/v1/agents/{agent_id}/development` is owner-scoped. Before the first
qualifying award, it returns `status=not_started` and `value=null`, not zero.
Otherwise it returns the current value and up to 10 latest changes with source
event IDs and event times. The dossier labels older history when the list is
truncated. The UI shows only Wisdom and explains the pilot's scope.

Future attributes or other growth sources require their own persisted actor,
task/outcome, and repeat-growth contracts before they are exposed or awarded.

## Sprint 17: Declared Research Focus

The optional research-focus field records a player-declared topic on the
scheduled action and its canonical resolution event. Candidate labels are
`archive_records`, `natural_observation`, and `methods_and_practice`; they are
draft vocabulary only until Product/Narrative approves their meaning.

`RESEARCH_FOCUS_ENABLED` and the matching frontend build flag
`NEXT_PUBLIC_RESEARCH_FOCUS_ENABLED` default off. Do not enable either in a
deployed candidate without Product approval and compatible API and worker
revisions. The focus is presentation-only: it does not affect cost, duration,
outcomes, sect evidence scoring, Wisdom eligibility or amount, relationships,
memories, chronicle event selection, or narration. It remains source metadata,
but its context key is excluded from chronicle fact-budget sizing so selecting
a focus cannot evict other canonical events from the narration input.

When enabled, an explicitly selected focus is stored in the existing
idempotency response payload and copied to the scheduled resolution event in
the action-lifecycle transaction. The development read compares action and
event provenance in one database statement before returning focus beside a
positive Wisdom growth record. Unselected and legacy records remain unknown;
there is no research-history backfill or new database column. Unassigned
research can record a focus but does not award Wisdom; research at the cap can
record an event focus without a growth row.

No-focus request hashes retain the pre-Sprint-17 canonical payload so retries
of existing actions still replay. Exact focused retries are allowed even while
new focus submissions are disabled; a changed payload conflicts. Before any
future rollout, deploy compatible workers before enabling the frontend and API
flags. To roll back, disable new submissions first and keep compatible workers
until all committed focused actions resolve.
