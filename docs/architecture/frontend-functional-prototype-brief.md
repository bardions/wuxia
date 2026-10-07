# Chronicles of the Unknown: Functional UI Prototype Brief

**Audience:** Product/UI designer  
**Purpose:** Define what the prototype must let a player see and do. This brief specifies functionality, information, navigation, and states. It does not prescribe colors, typography, illustration style, animation language, or asset selection; use the assets and visual direction supplied separately.

## Product Summary

*Chronicles of the Unknown* is a living-chronicle and relationship-driven cultivation sect simulator. The player is the founder and keeper of a small sect. They witness events, decide how to respond to people, and discover how repeated behavior shapes relationships, traditions, and the sect's history.

The product promise is:

> What happened to someone I care about? What changed? What can I do? What might happen next?

The product is not primarily a resource optimizer or management dashboard. Simulation is deterministic and server-authoritative. AI may render prose from committed facts; it must never create gameplay facts or decide outcomes.

## Core Interaction Loop

1. Open Today and see a person-specific event, or an honest pending/quiet state.
2. Understand who is involved and what is in tension.
3. Choose how to respond to the situation.
4. See the committed consequence and any relationship transition supported by the canonical record.
5. Follow the people or source event if desired.
6. Leave with one unresolved question or useful next step.

A returning player should get meaningful value from a check-in in under 60 seconds. This is a time-to-value goal, not a limit on session length. Deeper reading is optional.

## First Visit and Founding Chapters

### Registration and Arrival

- Provide sign-in and registration.
- Let the player name their sect during registration.
- After registration, show an Arrival Letter that introduces the young sect and its founding people.
- Require server-confirmed completion of the Arrival Letter before opening Today’s founding response.
- Preserve Arrival completion across sessions. A failed completion request leaves the letter open and retryable.
- Offer a short orientation guide that can be dismissed and restored from Settings.

### Today: Founding Chapters 1–6

Today is the primary product surface. It should make the current human situation, people, response, and consequence easy to scan.

Before a response, show:

- A canonical scene with two or three involved characters.
- Each person’s relevant want or concern as supported by authored profile/event data.
- One compact status, such as `Response needed`.
- One unresolved question.
- People linked to their dossiers.
- Two or three server-authored response options, each describing a distinct social response.
- One primary submit action.

For the current founding opening, the scene centers on a disagreement between the elder and a disciple, with another disciple witnessing it. Responses include standing beside the disciple, hearing the elder’s concern, or inviting the disciple to answer publicly. The cast and authored details vary deterministically by sect; retries and reloads must not reroll it.

After submission, show:

- The canonical consequence of the selected response.
- The affected people.
- A relationship before/after state only if the persisted relationship history contains it.
- A source-event/story-thread link.
- A supported next question or future pressure.
- Honest pending, error, and retry states when a projection has not loaded or could not be refreshed.

Founding consists of six meaningful responses, not six repeated training chores. Chapter 5 is a people/relationship situation about who should speak for the circle as it prepares to open its gate; it is not a Sword/Scholar/Alchemy or other sect-foundation picker. No chapter in the founding arc asks the player to select a foundation, sect trait, philosophy, alignment, or tradition. At completion, show a concise evidence-backed recap: recorded responses, participating people, relationship changes, and the final recorded question. Then let the player continue into the wider realm.

### Inline Chronicle

- If a persisted daily Chronicle exists, make it available inline on Today as optional reading.
- Keep the disclosure collapsed by default; do not put it before the immediate human situation or required response.
- Label provenance only from persisted fields:
  - `Storyteller-rendered` only when `generation_mode` is `llm` and `used_fallback` is `false`.
  - `Deterministic account` when fallback was used or generation mode is deterministic.
  - `Recorded account` when an older record has no provenance fields.
- If no Chronicle exists, do not fabricate prose or show an empty decorative Chronicle panel.
- The immediate scene and consequence must work without AI availability or latency.

## People and Dossiers

The People destination is the character roster. It should quickly answer:

- Who is this person?
- What do they want or fear?
- What has happened to them?
- Who are they connected to?
- What could happen next?

A person entry may show name, recorded role, current canonical deed, a relevant relationship status, a concise authored character detail, and links to the dossier or source thread. A dossier may include:

- Authored character details such as desire, fear, habit, ambition, and contradiction.
- Canonical event timeline.
- Memories and personal history when available.
- Current thread or unresolved question.
- Relationship history, counterpart links, and source events.

Be explicit when information has not entered the record. Do not infer biography or role from a name. New casts use deterministic, persisted variants; a given sect’s cast must not reroll on refresh or retry.

## Relationships

Relationships are between characters in the sect. Show:

- The two people involved.
- The recorded relationship type before and after a transition, when one occurred.
- A short canonical explanation/story hook.
- The source event and a path to inspect it.

Do not make numeric scores the primary experience. Do not imply a direct relationship between player and character unless the game model actually records one. The Relationships surface can filter all bonds, changing bonds, friends, rivals, mentors, disciples, allies, and enemies.

## Chronicles and Story Threads

### Chronicle Reader

- Browse persisted daily chronicle records.
- Preserve links between prose, canonical events, and named participants.
- Distinguish loading, failed, empty, and available states.
- Identify generation provenance only when the stored provenance fields support the label.

### Story Threads

- List canonical events and show date, people, relationship activity, and whether Chronicle prose is attached.
- Open a thread to inspect its source event, participants, relationship changes, memories, and Chronicle material.
- Provide retry and honest missing-data states.
- Never invent a cause, motive, outcome, or future event that is not in canonical data.

## Gossip and Whispers

Gossip presents interpretations of recorded relationship changes and events with canonical tension or questions.

- Filter tension, admiration, suspicion, overheard/rumor, and faction-conflict records.
- Name involved people and link to their dossiers.
- Link each item to its source event/thread or Chronicle.
- `Act on Whisper` navigates to available Decisions; it does not imply the whisper itself committed a game action.
- Do not let AI create rumor facts.

## Decisions

Daily Decisions is a secondary surface for choosing where the sect directs attention. It must not dominate a new player’s first session.

Supported actions include training, expedition, split expedition, grouped expedition, and research. For supported actions, show the purpose, Momentum cost, affected people or factions, risks/tradeoffs, confirmation, pending state, and server-confirmed result. The client must not calculate outcomes.

Promotion, mentorship, diplomacy actions, and conflict investigations are not executable until deterministic server preview/execution contracts exist. If included in the prototype, mark them clearly as unavailable/review-only rather than presenting fake controls.

## Sect and Emergent Identity

Sect is a historical interpretation, not a class/build editor. It may show the sect name, people and deeds behind its history, recorded milestones, and identity/tradition only when canonical evidence exists.

- If no supported identity exists, say `No tradition has formed yet` or equivalent.
- Identity is derived from sustained behavior and server-declared discoveries.
- Do not show hidden affinity vectors as primary player-facing scores.
- Do not provide a founding identity picker or a client-only establish/decline choice.

Sect Evolution is read-only evidence/history: show an emerging pattern only when the server provides the relevant progression state and canonical discovery evidence, and link to its source.

## Annals and Archive

Annals is the longer-term history surface. When data exists, it can show:

- A chronological timeline of canonical turning points.
- People involved, linked to their dossiers.
- Seasonal and epoch records.
- Public sect history, legacy, and memorial/ancestor material where supported.

Put the latest turning point within easy reach. When no canonical history exists, state that plainly rather than showing fabricated content or raw empty metrics.

## Diplomacy and Wider Realm

The wider realm is revealed after the founding sequence. The Diplomacy area can present server-backed rival sects, external pressure, regional landmarks/influence, world feed, treaties, and supported treaty proposals.

Treaty proposals are real mutations: show pending, success, failure, and retry states. Do not present unsupported diplomacy actions as if they work, and do not expose the full realm system to a new player as an unearned setup burden.

## Notices

Notices are the return surface for meaningful changes that occurred while the player was away.

- Show unread count and a paginated inbox.
- Each notice has a headline, summary, date, type, and source link when available.
- Support acknowledge, dismiss, and page-level batch actions.
- Distinguish loading, failed, successfully empty, and retry states.
- A notice must refer to an actual recorded event, not an unmaterialized projection.

## Settings and Account

Settings currently supports:

- Restoring the new-player orientation guide.
- Sign out.
- Basic reading/mobile guidance; appearance switching lives in the shared shell.

Password recovery is a future-contract preview only; do not present it as a completed working flow.

## Navigation and Availability

Navigation should adapt to player progress:

- During the early founding, Today and People are the primary destinations.
- Relationship depth appears as relationship history becomes available.
- Decisions, Sect, Annals, and wider-realm areas appear according to current milestone rules.
- Never send a player to a dead-end locked screen. If unavailable, state the required milestone and provide a direct path back to Today.
- On mobile, prioritize the current story and People. Keep important status/action understandable without relying on color alone.

## Shared Data and State Rules

All gameplay truth is deterministic and server-authoritative. AI only renders narrative from committed facts and never decides relationships, outcomes, progression, identity, timing, or events.

Every data-backed surface needs distinct states:

- Loading.
- Available records.
- Successfully empty.
- Failed read with retry.
- Mutation pending.
- Mutation failed and retryable.
- Mutation succeeded with server-confirmed result.

Do not confuse a failed read with an empty record. Do not show a guessed relationship, identity, biography, or status while canonical data is unavailable.

## Prototype Deliverables

Produce a clickable, mobile-first functional prototype covering:

1. Registration/sign-in and Arrival.
2. Today’s founding conflict, response selection, consequence, and relationship status.
3. People roster and at least one person dossier.
4. Inline Chronicle disclosure and full Chronicle reader.
5. A Notices return path from a recorded change.
6. Story Thread source/event trail.
7. Chapter 6 founding recap.
8. Decisions and post-founding Sect, Annals, and Diplomacy destinations, with supported and unavailable actions distinguished.
9. Loading, empty, error, retry, pending, and success states.

Optimize for the one-minute check-in: a player should be able to answer **“What happened to Mei?”**, see its status/source, and choose a next step within 60 seconds. Deeper reading remains available but optional.

Do not add gameplay, fake thoughts/emotions, new currencies, an identity picker, unimplemented actions, or client-side simulation.
