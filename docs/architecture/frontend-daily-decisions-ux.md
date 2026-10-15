# Daily Decisions UX

## Purpose

Daily Decisions gives the player a clear answer to: **Which part of the sect receives its attention today?** It is not a menu of positive upgrades. Each action should expose its Momentum cost, supported direction, risks, and existing factions affected.

## Implemented route

- `/decisions`: seven decision cards and a responsive confirmation sheet.
- Supported execution families: `train_disciple`, `expedition`, `split_expedition`, `grouped_expedition`, and `research` through the existing `POST /api/sect-actions` contract.
- Review-only states: Promote Disciple, Assign Mentor, Conduct Diplomacy, and Investigate Conflict until candidate/counterpart selection and deterministic preview contracts exist.

## Decision rules

- Momentum is the only player-facing resource.
- Cost values for supported families follow the canonical Momentum model: train disciple 10%, expedition 15%, split expedition 18%, grouped expedition 12%, research 20% at default size and efficiency.
- The frontend does not calculate outcomes, faction changes, relationship changes, or mastery unlocks.
- Supported actions invalidate player, events, and Chronicle queries after the server response.
- Pending, insufficient Momentum, unavailable-contract, failure, and successful-commit states are distinct.
- Demo mode may show a deterministic preview result, but live execution remains server-authoritative.
- Research confirmation includes a sect-scoped `Research led by` selector populated from the agents read endpoint. `No person assigned` remains valid; a selected agent is submitted as `acting_agent_id`, and the server validates membership and persists it as the canonical initiator. The selected person is preserved on retry through the same idempotent decision flow. Never infer an actor from an action target.

## Meaningful choice model

The player should choose between competing attention directions, not between fake good and bad options. A meaningful card answers:

```text
What does this support?
What receives less relative attention?
Who is affected?
What history could this reinforce?
```

## Future preview contract

Add a deterministic server preview before enabling the remaining interactions:

```text
POST /api/v1/sects/{sect_id}/actions/preview
```

The response should include cost, expected canonical effects, risks, impacted factions, affected agents, source event types, `can_execute`, and a blocking reason. Preview and execution must share the same server-side rules.

## Product opinion

The strongest player interaction is attention allocation with social consequence: Fund Sword Hall versus Support Research versus Fund Beast Pavilion. It naturally feeds Momentum, sect evolution, agent goals, relationships, memories, and Chronicles. Promote Disciple and Assign Mentor are more emotionally powerful than generic upgrades, but they need explicit agent selection and relationship previews before they should be executable. Diplomacy and conflict investigation should be event-first interactions that change relationships and story pressure, not isolated minigames.

Avoid daily chores, streak pressure, arbitrary randomized rewards, and client-side outcome previews. The retention hook is discovering what the chosen attention caused in the next Chronicle.