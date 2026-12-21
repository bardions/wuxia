# Relationships and Gossip UX

## Scope

The social surfaces increase daily curiosity by making canonical human change easy to follow:

- `/relationships` answers who is becoming important to whom.
- `/gossip` answers what changed quietly inside the sect.

Both pages consume persisted relationship history, events, agents, and Chronicle references. They do not create social state in the browser.

## Implemented behavior

Relationships supports filters for all, changing, Friend, Rival, Mentor, Disciple, Ally, and Enemy. Cards show both agents, relationship type, direction, score delta, story hook, date, and a source-event link.

The social-record view groups entries only by their source: recorded relationship changes or recorded event context. Relationship headlines may state the recorded direction and whether the score change was positive, negative, or unchanged. Do not infer Admiration, Tension, Suspicion, Rumors, or Faction conflicts from relationship type, score delta, event type, severity, or free-form context. Those interpretations remain unavailable unless canonical source projections exist.

## Prioritization

The frontend preserves backend ordering and filters canonical records only. Future server projections may rank items by relationship delta, relationship-type transition, source event severity, unresolved status, participant count, and recency. The frontend must not decide whether a tension, suspicion, rumor, admiration, or faction conflict exists.

## Mobile behavior

- horizontal filter chips below the page header
- one-column relationship and gossip cards
- story hook visible without opening a detail view
- source Chronicle/event link on every card
- empty filtered state explains how to broaden the view

## Future API projection

```text
GET /api/v1/gossip?sect_id={id}&category=tension&status=developing
```

The future response should include category, status, evidence level, participant IDs, source event IDs, source Chronicle ID, occurred-at timestamp, and deterministic priority. AI may render prose from those facts but may not decide gameplay or social truth.