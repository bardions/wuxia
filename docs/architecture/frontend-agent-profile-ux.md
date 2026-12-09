# Agent Profile UX

The Agent Profile is a relationship and continuity surface, not a character statistics screen. Its emotional question is: **Who is this person becoming, and what have they lived through?**

## Implemented route

- `/agents`: live agent roster from `GET /api/agents?sect_id={id}`.
- `/agents/{agent_id}`: profile header, cultivation stage and role, recorded personal stakes, the latest participant-linked event in the available recent feed, event context, memories, and relationship history.

## Canonical data boundary

Current data comes from:

- `GET /api/player`: current sect selection.
- `GET /api/agents?sect_id={id}`: name, cultivation stage, loyalty, affinity, traits, and goals.
- `GET /api/events?sect_id={id}`: events with participant references.
- `GET /api/relationships/history?sect_id={id}`: relationship transitions and story hooks.
- `GET /api/chronicle?sect_id={id}`: persisted Chronicle narrative.

The sect event endpoint returns a bounded recent feed (50 events by default). A profile sorts its participant-linked events by simulation date, stream version, and stable event ID; it does not claim that feed is the person's complete lifetime history or treat the newest event as a milestone. Participant role and source event remain explicit.

Memories are read from `GET /api/agents/{agent_id}/memories` and displayed with their source event when present. The frontend does not infer skills, active Story Chains, or personal outcomes from cultivation stage, loyalty, event type, or UI interaction. Canonical agent skill/mastery and per-agent active Story Chain projections are not currently exposed.

Loading, stale, failed, offline, empty, and missing-roster states are distinct. A failed read is never presented as proof that no history or relationship exists.

## Emotional attachment pattern

The profile connects the supported layers:

```text
Recorded personal stakes -> participant-linked event -> memory -> relationship change
                                       |
                                       v
                                source event record
```

Relationship `story_hook` and event-source links carry more emotional weight than raw scores. The current view does not declare an active thread from a recent event alone. Scores are shown only as supporting context, with direction and the event that changed them.

## Component owner

Profile implementation lives in `frontend/components/agents/agent-profile-screen.tsx`. The roster is `frontend/app/agents/page.tsx`; the route entry is `frontend/app/agents/[agentId]/page.tsx`.

## Design rules

- use a chronological event timeline by default
- call the latest returned participant event a recent recorded moment, not a milestone or current thread
- state clearly that the recent sect event feed is not a complete lifetime history
- display traits and goals as narrative commitments, not RPG build controls
- preserve links back to the Chronicle that introduced the agent
- use icons and labels with relationship color; never rely on color alone
- distinguish empty results from unavailable, stale, loading, offline, and missing-roster states
- keep all claims traceable to canonical backend data