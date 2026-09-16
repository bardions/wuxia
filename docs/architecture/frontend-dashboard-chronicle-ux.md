# Dashboard and Chronicle UX

## Product jobs

- Dashboard: understand the current state of the sect in under 10 seconds.
- Chronicle: read today's story and understand which people, events, discoveries, and traditions now matter.

The complete relationship-first redesign is specified in
`docs/architecture/frontend-living-chronicle-implementation-plan.md`. That plan supersedes older
dashboard-first ordering when the two conflict.

## Implemented routes

- `/`: dashboard with sect name, Momentum, Reputation availability state, active Story Chain availability state, daily chronicle preview, recent events, tradition snapshot, notifications, and people present.
- `/chronicles`: long-form reading view with daily chronicle, character highlights, source event context, major discovery context, tradition growth, and Weekly Chronicle availability state.

The dashboard is not a generic analytics page. The chronicle preview is the largest content surface and the primary action is `Read chronicle`.

## Mobile order

### Day 1-2

1. Arrival or current story.
2. Chronicle of the Day.
3. People involved.
4. One human response.
5. Immediate consequence and next question.

### Later eras

People, Annals, Sect history, discoveries, and relationships are revealed by server-authoritative
era gates. Reputation, Momentum, and other resource signals remain secondary context.

The Chronicle uses a single reading column with a 680px maximum, readable serif copy, generous line height, and no competing dashboard widgets.

## Desktop composition

The dashboard uses an open chronicle-led column with a compact people/context rail. The Chronicle
uses a wider reading column and a narrow context rail for character highlights, discoveries,
relationship context, and historical continuity. Resource status must not be the strongest
persistent visual signal.

## API mapping

Existing canonical surfaces:

- `GET /api/player`: sect name, Momentum, identity summary, identity trend.
- `GET /api/chronicle?sect_id={id}`: daily chronicle and source event summary.
- `GET /api/events?sect_id={id}`: recent event timeline and discovery context.
- `GET /api/agents?sect_id={id}`: character highlight candidates.
- `GET /api/notifications`: notification headline and summary with `page` and `page_size` defaults.
- `GET /api/notifications/summary`: unread notification count for dashboard and shell surfaces.
- `POST /api/notifications/acknowledge/batch`: paged inbox acknowledgement flow.
- `POST /api/notifications/dismiss/batch`: paged inbox dismiss/archive flow.

Required future projections:

- Reputation fields on `SectSummary` or a dedicated sect summary endpoint.
- `GET /api/v1/story-chains?sect_id={id}&status=active`.
- `GET /api/v1/chronicles/weekly?sect_id={id}`.
- Server-ranked chronicle character highlights, if salience cannot be derived from existing canonical reads.

The frontend displays an explicit `Not surfaced` state for unavailable projections. It does not calculate Reputation, Story Chain state, weekly prose, or retention rewards locally.

Implemented notification UX rule:

- the dashboard notification CTA must route into `/notifications`, where the canonical paged inbox can reconcile unread count, item summaries, and batch actions against server state

## Engagement guardrails

- Use notifications to point toward a canonical change, not to create arbitrary urgency.
- Make the daily chronicle the reason to return.
- Surface unresolved relationships, discoveries, and identity drift as readable context.
- Avoid login streaks, fake progress, speculative rewards, and noisy push loops.
- Let the player understand why a story matters before asking them to act.
- Keep all narrative claims traceable to persisted events, memories, relationships, and sect evolution state.

Do not label roster fallbacks as people mentioned in the Chronicle. If no canonical participants
exist, label the section `Founding Circle`. The first decision must respond to the current event;
a person selection without a distinct desire, tension, or consequence is not a meaningful narrative
decision.

Founding Era responses are server-validated and deterministic. The current response vocabulary is
`stay_with_them`, `ask_what_they_saw`, and `invite_them_to_speak`; each produces a distinct
canonical consequence and next question. The UI presents these responses in human language but
never calculates their consequences locally.

The action lifecycle projection is authoritative for return expectations. It returns `status`,
`timing_era`, `submitted_at`, `expected_return_at`, and `completed_at` from FastAPI. After a
person-targeted action, the frontend refetches events and chronicles using the existing centralized
query keys. The immediate canonical consequence can appear before the full storyteller narrative;
the UI keeps those two states visibly distinct.

For longer actions, the lifecycle response also exposes the stable future event identity. The
worker creates that canonical event at the expected return boundary before changing the lifecycle
to `resolved`. Chronicles therefore follow the event stream rather than treating elapsed time as
the outcome.

## Founding Era loop

The first session is a living arrival, not a management tutorial:

```text
Arrival Letter -> meet five founding people -> choose one person -> immediate event -> follow their story
```

The Arrival Letter is persisted through the player onboarding endpoint. The first action carries a
target agent ID, creates a canonical training event with that agent as participant, and returns a
server-authored consequence. Today renders that consequence immediately and links to the person
profile with `Follow <name>'s progress`.

Founding Era actions use immediate or very short return windows. The player should never be asked
to wait until the next dawn for the first consequence. Longer timing belongs to later eras and is
presented as an in-world expectation such as “the expedition returns in an hour,” never as a
simulation or queue label.