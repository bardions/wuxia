# Agent Profile UX

The Agent Profile is a relationship and continuity surface, not a character statistics screen. Its emotional question is: **Who is this person becoming, and what have they lived through?**

## Implemented route

- `/agents`: live agent roster from `GET /api/agents?sect_id={id}`.
- `/agents/{agent_id}`: profile header, cultivation rank, loyalty, legacy affinity, current thread, event timeline, goals, traits, relationship history, Chronicle reference, and explicit future states for memories, skills, and active story chains.

## Canonical data boundary

Current data comes from:

- `GET /api/player`: current sect selection.
- `GET /api/agents?sect_id={id}`: name, cultivation stage, loyalty, affinity, traits, and goals.
- `GET /api/events?sect_id={id}`: events with participant references.
- `GET /api/relationships/history?sect_id={id}`: relationship transitions and story hooks.
- `GET /api/chronicle?sect_id={id}`: persisted Chronicle narrative.

The frontend does not infer skills, memories, or active Story Chains from cultivation stage, loyalty, event type, or UI interaction. Those areas remain visibly unavailable until canonical projections exist:

- `GET /api/agents/{agent_id}/memories`
- canonical agent skill/mastery read model
- `GET /api/v1/story-chains?agent_id={agent_id}&status=active`

## Emotional attachment pattern

The profile connects four layers:

```text
Current goal -> lived event -> memory -> relationship consequence
                         |
                         v
                    Chronicle reference
```

Relationship `story_hook` and Chronicle references carry more emotional weight than raw scores. Scores are shown only as supporting context, with direction and the event that changed them.

## Component owner

Profile implementation lives in `frontend/components/agents/agent-profile-screen.tsx`. The roster is `frontend/app/agents/page.tsx`; the route entry is `frontend/app/agents/[agentId]/page.tsx`.

## Design rules

- use a chronological event timeline by default
- display traits and goals as narrative commitments, not RPG build controls
- preserve links back to the Chronicle that introduced the agent
- use icons and labels with relationship color; never rely on color alone
- show empty or unavailable states honestly
- keep all claims traceable to canonical backend data