# Dashboard and Chronicle UX

## Product jobs

- Dashboard: understand the current state of the sect in under 10 seconds.
- Chronicle: read today's story and understand which people, events, discoveries, and traditions now matter.

## Implemented routes

- `/`: dashboard with sect name, Momentum, Reputation availability state, active Story Chain availability state, daily chronicle preview, recent events, tradition snapshot, notifications, and people present.
- `/chronicles`: long-form reading view with daily chronicle, character highlights, source event context, major discovery context, tradition growth, and Weekly Chronicle availability state.

The dashboard is not a generic analytics page. The chronicle preview is the largest content surface and the primary action is `Read chronicle`.

## Mobile order

1. Sect name and current state.
2. Reputation and Momentum.
3. Chronicle preview.
4. Recent events.
5. Tradition snapshot.
6. Notifications and people.

The Chronicle uses a single reading column with a 680px maximum, readable serif copy, generous line height, and no competing dashboard widgets.

## Desktop composition

The dashboard uses a sidebar, chronicle-led center column, and compact context rail. The Chronicle uses a wider reading column and a narrow context rail for character highlights, discoveries, tradition growth, and future weekly synthesis.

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