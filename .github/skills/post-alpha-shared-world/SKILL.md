---
name: post-alpha-shared-world
description: "Use for post-alpha Wuxia product and systems design involving player-to-player sect interaction, PvP-flavored conflict, sect recognition, shared-world retention, diplomacy, espionage, prestige contests, and culture-safe presentation rules."
---

# Post-Alpha Shared World Skill

Use this skill when the task is to design, review, or sequence Wuxia's post-alpha shared-world expansion.

## When to use
- define player-to-player sect interaction
- design PvP-flavored conflict without breaking deterministic simulation
- expand diplomacy, trade, espionage, or prestige contests into player-owned counterparties
- connect sect evolution and mastery recognition to outside public pressure
- review culture-pack implications for shared-world systems

## Required behavior
1. Keep all interaction grounded in canonical events, agents, relationships, memories, goals, and chronicles.
2. Treat PvP as a sect-history generator, not a detached combat ladder.
3. Preserve the rule that culture packs and locale only affect presentation.
4. Require shared canonical cultivation-level ids across all cultures.
5. Make retention reasoning explicit: players return because they care what happened between sects, not only inside one sect.
6. Prefer expansions of existing systems over parallel multiplayer subsystems.
7. Use low-token evidence rounds: start from the world-interaction architecture doc plus one owning system file before widening.
8. Define feud outcomes deterministically through a canonical resolution model with `public_win`, `public_loss`, `truce`, and `long_feud` states, including prestige delta, public recognition delta, elder/disciple progression chance, and recruit-tier projection.
9. Keep all win-state rewards tied to mission progression and public influence, not to deleting rival sects or inventing a separate combat ladder.

## Guardrails
- No separate arcade PvP mode detached from sect simulation.
- No culture-specific mechanics or balance rules.
- No AI-generated gameplay state.
- No direct identity selection replacing emergent sect evolution.

## Validation checklist
- Does the design stay event-first and replay-safe?
- Does PvP create agent, relationship, memory, and chronicle consequences?
- Do culture packs stay presentation-only?
- Are canonical cultivation/progression ids preserved beneath localization?
- Does the design strengthen shared-world retention rather than only competitive optimization?
