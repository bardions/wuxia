# Character Attachment Audit

**Sprint:** 3, Validate Character Attachment  
**Audit date:** 2026-10-19  
**Scope:** Founding cast, relationships, memories, mentor bonds, rivalries, and consequences. No new systems or gameplay changes.

## Method and Confidence

This is a code-traced journey audit, not a claim about five observed player characters. The founding cast is generated per sect, so names and the three selected disciple profiles vary. The five journeys below are the five persistent founding roles/slots and their current canonical data paths. Where an outcome depends on a later player action, it is described as conditional rather than presented as an event that always occurs.

## Five Journeys

| Character journey | Introduction | Relationships | Memories | Turning points | Outcomes currently visible |
| --- | --- | --- | --- | --- | --- |
| Sect Master, founding order 0 | Seeded master profile: dilemma, fear, ambition, behavior cue, relationship stake, and opening line. Arrival Letter shows the dilemma/line; dossier shows the full seeded vignette. | Present as a witness in the opening founding scene. Becomes a mentor only if a canonical relationship transition records that explicit role. | Founding response creates a memory hook for the elder and chosen target, not automatically for every founding-scene witness. Later relationship interactions can create source-event memories. | A player response to the first disciple's opening conflict includes the master/elder role only when that person is the persisted response actor or affected participant. | Dossier, participant-linked event timeline, persisted memory/source link if captured, and actual relationship history. No assumed mentorship or relationship from leadership role.
| Founding Elder, founding order 1 | One of the elder profiles (cautious mentor, exacting archivist, or warm mediator), with distinct dilemma/fear/ambition/behavior/relationship stake/opening line. | Initiator of the opening scene. Relationship with the selected disciple changes only when a later canonical interaction writes a relationship event; role alone is not a bond. | Receives a founding-response memory when the player's chosen response materializes a linked memory hook. Relationship events can add further memories. | Opening disagreement and the player's response; later reciprocal shared training, praise, alliance, conflict, or betrayal interactions. | Event thread and relationship history retain explicit event IDs and score deltas; no guaranteed bond outcome.
| First disciple, founding order 2 / selected lead | One of five authored disciple profiles (observant challenger, protective skeptic, quiet truth-teller, restless improviser, earnest rival); the selected one supplies the opening-scene conflict and the Arrival Letter's situation. | Target of the opening scene and chosen founding response. Other social changes require a persisted relationship interaction. | The selected response can create a memory tied to its canonical event. Later relationship hooks create memories when their importance floor is met. | The opening scene is the only guaranteed individual turning point in the founding flow; player response provides its causal resolution. | The chosen event/memory can be followed from the dossier; later progress appears only if a real event/relationship/memory is committed.
| Other disciple, founding order 3 / witness | Receives one of the remaining authored disciple profiles and appears as a witness in the five-person founding event. | Witness participation is not a mentor, friendship, or rival bond. Any later bond requires an explicit relationship event. | Does not receive a founding-response memory hook by default; that hook targets the selected disciple and elder. Can receive memories from later qualifying relationship events or other existing producers. | Witnesses the opening conflict, but are not guaranteed a personal choice, response, memory, or consequence from it. | Event participation is visible, but absence of a memory or relationship must remain explicit. Do not manufacture an interior reaction from the witness role.
| Other disciple, founding order 4 / witness | Receives another distinct selected disciple profile and is named as a participant in the founding scene. | As above: witness is not a bond. The former Lineage Tree visually assigned a mentor based on list order; this has been removed. | No automatic founding-response memory; later hooks require a source event and qualifying importance. | Witnesses the same opening conflict without a guaranteed individualized turning point. | Profile and event participation are visible. No explicit personal outcome is asserted without persisted evidence.

## Attachment Strengths

- The five-person cast is deterministic per sect and carries stable `role`, `founding_order`, and authored character profile fields.
- The master, elder, and disciples have different profile templates, not one shared generated biography. Three disciple templates are selected from a larger authored set.
- The founding scene persists all five participants with distinct roles, and the opening conflict names the elder, selected lead, and witness in structured narrative fields.
- The first player response is a real canonical event; its memory hooks are tied to that source event.
- Relationship history records interaction kind, two directional score changes, before/after values, and event provenance. Event-derived memories retain source IDs.
- The Cause and Effect Timeline and agent dossiers can take a player from a person to the canonical event and back to stored memories and relationship evidence.

## Attachment Risks

- **Witnesses are socially present but not remembered.** The opening scene names five participants, while founding-response memory hooks are emitted only for the chosen disciple and elder. Two witnesses can disappear from the emotional aftermath.
- **Relationship visibility is event-history based.** The current relationship card/history does not represent every unchanged bond as a current relation. Players can see “not yet in the story” even when they mean “no transition row exists.”
- **Mentor bonds are not implied by rank.** A founding elder, higher cultivation stage, or role label is not evidence of teaching. The previous Lineage Tree fabricated links from list order; it now displays only an explicit `mentor`/`disciple` relationship transition and labels unassigned disciples.
- **Rivalries need sustained, legible consequences.** Negative interactions can schedule resentment/challenge/sabotage chain steps, but only when the canonical interaction meets source predicates. The detail view must not suggest a feud from a rivalry label alone.
- **Memory visibility was narrower than its existing API.** Agent profile requested the default ten memories, displayed five, and could not reveal older/lower-ranked records beyond those ten. It now requests the supported maximum of 50; ordering remains importance-first, not a complete lifetime ledger.
- **Role could be lost through naming.** Agent dossiers derived master/elder identity from whether a generated name contained “master” or “elder.” They now read persisted role metadata.
- **Path labels were generic and inferential.** The old Lineage Tree inferred sword/scholar/etc. from names or cultivation stage and titled them “lineages.” It now shows persisted latent-affinity values only, otherwise “No path recorded.”
- **Automated visibility is not attachment evidence.** Browser tests prove that screens render recorded links; no moderated playtest has yet measured whether players care about these people.

## Top 10 Improvements

Priority is based on direct attachment impact and evidence from the current implementation. This Sprint implements the display-only fixes in items 1-4, 6-9. Items 5 and 10 remain explicitly outside the code change because they require a product decision or real participants.

1. **Never fabricate mentor bonds.** Show a mentor edge only from persisted `mentor`/`disciple` relationship history; otherwise state that no mentor is recorded. Implemented in the People/Lineage view.
2. **Use persisted role metadata everywhere.** Do not infer identity from names. Agent dossiers and the roster now use `role`; the Arrival Letter now sorts by `founding_order`. Implemented.
3. **Do not invent martial lineage from names or cultivation stage.** Display persisted latent affinity, otherwise “No path recorded.” Implemented in the cast view.
4. **Let people reach more of their existing memories.** Request the API's supported 50 rows so “Show more” is not trapped behind the default ten. Implemented; this is still a bounded read, not a full lifetime archive.
5. **Make witness aftermath discoverable without inventing a memory.** Implemented as a recorded participant-role list on the canonical event's Cause and Effect Timeline. Founding response hooks still intentionally target the elder and chosen disciple; no witness memory was added. Any expansion of memory capture requires a product/data decision.
6. **Clarify “no relationship” versus “no relationship change event.”** Implemented: the empty dossier now says no change is recorded and explicitly avoids inferring whether a bond exists.
7. **Keep turning points person-specific.** The agent dossier filters to participant events; the canonical event timeline now shows each persisted participant's role (initiator, target, witness, mentor, student, etc.) so presence is not conflated with agency.
8. **Show the source and counterpart together.** Implemented/retained: relationship rows link counterpart dossiers and the canonical event, and show the persisted hook, delta, reason, and source in the same surface.
9. **Preserve rival consequences as pending until materialized.** The timeline and Story Threads index now state that they show materialized events only; scheduled steps are not exposed and are not described as ongoing outcomes.
10. **Validate attachment with players.** Use the comprehension protocol in `consequence-visibility-audit.md`, then add an unprompted character recall question: “Which person would you check on next, and why?” Do not treat click-through or time-on-page alone as caring.

## Implementation Changes

- People/Lineage screen is now **Founding Cast & Recorded Mentor Bonds**. Cast roles come from persisted metadata; mentor/disciple edges come only from an explicit relationship history transition. Unassigned disciples are named as unassigned. No new relationship state is created.
- The same view displays only the persisted `latent_affinity`; it no longer derives a martial lineage from names or cultivation level.
- Agent dossier role label and founder styling now use `deriveAgentRole`, not generated-name substrings.
- Arrival Letter sorts the already-provisioned five by persisted `founding_order`, keeping the authored lead/witness setup aligned with the opening scene.
- Agent profile memory read asks the existing endpoint for its supported maximum (`limit=50`); no memory write or scoring behavior changed.
- Canonical event timelines show persisted participant names and roles. Empty event/relationship states no longer claim that no personal event or bond exists beyond what the respective read projection can prove.
- Story Threads no longer claim an active scheduled chain from the event list alone; future steps are described as visible only after materialization. The timeline discloses that scheduled steps are not exposed in this view.

## Verification And Remaining Proof

- Focused browser checks cover explicit mentor bonds versus role-only cast, the memory request limit, recorded participant role, and bounded relationship-history language. Final focused slice: frontend typecheck and seven Playwright tests passed.
- No gameplay, relationship, rivalry, or memory-generation rules changed.
- The five rows above are code-traced role journeys, not five captured production accounts. Run the moderated test before concluding that players care about characters.
