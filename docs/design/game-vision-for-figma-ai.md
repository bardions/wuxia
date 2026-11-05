# Game Vision for Figma AI

## The Game

*Chronicles of the Unknown* is a living sect-simulation and historical storytelling game. The player is the founder and keeper of a cultivation sect whose people, relationships, institutions, and history develop over time. The wider realm is made of other sects, alliances, rivalries, discoveries, and changing historical memory.

The player is not mainly optimizing a spreadsheet or building combat power. They are helping shape what their sect becomes, then discovering what happened to the people and institutions they care about. The sect should feel personal because its history comes from particular people, choices, setbacks, discoveries, and relationships.

## Player Fantasy

- My sect has a character and a past that I helped shape.
- The disciples and elders are people with their own motivations, memories, and relationships, not interchangeable units.
- My choices influence how the sect responds, while the simulation determines what actually happens.
- The world keeps moving while I am away, and I can return to learn what changed.
- Over time, the sect's deeds become a history that other people and sects can react to.

## The Core Loop

1. Return to learn what happened to people in the sect and, as the game expands, what changed in the wider realm.
2. Understand the people, tensions, and recorded context behind an event.
3. Choose how the sect responds when a supported decision is available.
4. See the result only after the deterministic simulation commits it.
5. Follow the event, people, relationships, and Chronicle into the sect's developing history.

Post-founding Today now has a bounded Story Issue read for explicit relationship-tension threads and successful artifact-recovery expedition outcomes. The broader design can organize supported ongoing situations into an optional lead, a few distinct stories, and brief person-linked updates. This is a read-only view over canonical Events, not a complete feed or a new simulation step. Omitted events still happened; a quiet snapshot is valid. The current source coverage is narrower than the full design, and the experience does not change founding Today or its recap. See the [Story Prioritization System](story-prioritization-system.md) for evidence, lifecycle, capacity, and source-coverage rules.

The immediate value is curiosity and understanding: "What happened today?" and "Why does it matter to someone I care about?" Numbers such as Momentum support choices; they are not the story or the primary measure of progress. Meaningful participation should not depend on waiting for a resource refill.

## What Makes the Experience Distinct

**People create attachment.** Players should care about individual disciples, elders, mentors, rivals, and allies through their recorded actions and relationships.

**History is the reward.** Progress becomes meaningful when players can recognize how choices and events changed a person, a tradition, an institution, the sect, or eventually the realm.

**Identity emerges.** Sect identity is interpreted from supported history; it is not selected through a class, foundation, or alignment picker. Evidence can be bounded, absent, or contested.

**The world has its own motion.** The player steers influence but does not directly author every agent action or control every outcome. The simulation continues beyond the player's session.

**Narrative explains truth; it does not create it.** Canonical simulation records establish events and outcomes. AI may render prose from committed facts, but cannot create events, motives, evidence, relationships, identity, or gameplay consequences.

## Tone and Product Boundaries

The experience should communicate intimate human stakes inside a broad cultivation world: ambition, loyalty, disagreement, mentorship, uncertainty, loss, discovery, and legacy. Keep attention on what happened, who it affected, and what the record supports. Avoid reducing the product to an admin console, a resource optimizer, a combat-power race, or a checklist of disconnected chores.

Culture, locale, and narrative voice may change presentation only. They do not change simulation rules or canonical facts. A rumor or interpretation must remain distinct from established event evidence. Missing or contested evidence should remain unresolved rather than being completed by an AI-generated explanation.

## Vision Versus Current Scope

This vision describes the intended experience over time, not a claim that every realm-scale system is currently playable. The current routes, working actions, server states, and unavailable concepts are defined in the [Figma AI Feature Brief](figma-ai-feature-brief.md) and [Frontend Handoff Map](frontend-handoff-map.md). Keep future-facing ideas visibly separate from supported current features; do not invent controls or outcomes to make the long-term vision appear implemented.

For the current first-session experience, the player registers, meets the founding people, responds to human situations, sees committed consequences, and follows those people and events into a Chronicle and recap. The broader ambition is that those histories eventually matter among other sects and across the living realm.

## Context Sources

- [Canonical Project Vision](../package/01_PROJECT_VISION.md)
- [Living Realm Product Brief](../package/21_LIVING_REALM_PRODUCT_BRIEF.md)
- [Functional Prototype Brief](../architecture/frontend-functional-prototype-brief.md)
- [AI Operating Contract](../ai/wuxia-ai-operating-contract.md)
- [Story Prioritization System](story-prioritization-system.md) (proposed post-founding Today experience; not current behavior)
