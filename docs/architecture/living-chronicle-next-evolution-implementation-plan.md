# Living Chronicle: Next Evolution Implementation Plan

**Date:** 2026-11-04
**Status:** Proposed product and implementation contract; no new gameplay implementation is authorized by this document alone.
**Decision:** Prove that players remember people and understand their influence before expanding historical machinery.
**Audience:** Product, game direction, simulation, narrative systems, backend, UX research, Figma AI, and contributors.

This document defines behavioral goals, ownership boundaries, dependencies, and acceptance gates. It does not prescribe visual styling. Figma owns visual direction; no new navigation, screen, subsystem, or player action should be inferred solely from the presence of a heading here.

## A. Executive Vision

**People create history. History creates discoveries. Discoveries create traditions. Traditions create identity. Never reverse that order.**

The player begins by caring about a few people, not selecting a philosophy for an institution. A later archive, disagreement, or lost tradition matters because the player recognizes whose actions it preserves or calls into question. A cultivation world supplies scale and possibility; individual lives supply meaning.

The primary loop is: notice a person's situation -> take a position -> witness a committed consequence -> recognize a change in a relationship or intention -> carry a specific question forward. History extends that loop; it must not replace it with administration.

**Risk order:** player attachment first; meaningful daily simulation second; retention third. More content does not solve any of these automatically. A stable pipeline proves that events can occur, not that those events are worth caring about.

### Value Filter Before Implementation

Classify the proposed increment, not the prestige of its subsystem. These are product hypotheses, not measured outcomes:

- **A: Immediate player-visible value.** A player can name the person, choice, consequence, or understanding improved during the next session.
- **B: Indirect player value.** It preserves continuity, truth, safety, or a later payoff for an already valuable encounter. It must name that encounter and beneficiary.
- **C: Architectural value only.** No present player experience changes. Defer unless a measured reliability or scaling problem blocks an A slice.
- **D: No measurable value today.** No credible connection to attachment, meaningful simulation, or return motivation. Reject the increment.

| Proposed increment | Class | Player reason to care and visibility | Memorable connection and return hypothesis | Decision |
| --- | --- | --- | --- | --- |
| One readable continuing human situation with a supported response | A | A known person needs a response; Today identifies who changed and why | The player recalls their choice and wonders how that person responds | First priority |
| One deterministic daily continuation affected by a prior choice or recorded memory | A | A later scene differs because an earlier event happened | Recognition makes yesterday consequential rather than reset | First priority |
| Better visibility of an existing relationship/memory consequence | A | The player sees what changed between named people | A particular exchange becomes recallable and worth following | First priority |
| Episode provenance, idempotency, privacy, and honest unavailable states | B | The same event stays true across retries and returns | Trust prevents attachment being undermined by contradictions | Required support for A |
| One historically caused site tied to an already known person | A, conditional | Its dossier connects a real loss or discovery to a remembered life | The player returns for that person's unfinished question, not another map marker | Phase 2 only after Phase 1 |
| One roster-selected expedition with a visible relational consequence | A, conditional | Choosing who goes expresses trust and changes a recorded relationship or account | The returning people, not a reward roll, are the payoff | Phase 2 |
| A single evidence-backed interpretation with a consequential human disagreement | A, conditional | People disagree about what a recovered record supports | The player remembers who read it differently and wants to learn more | Phase 3 |
| Fragments and rediscovery of something the player previously understood | A, conditional | A known record becomes inaccessible and can be partially recovered | Rediscovery reconnects a remembered person, not a collectible set | Phase 3; delay if no prior attachment |
| Historical scar linking an existing loss to later interpretation | B | A later event cites why this loss still matters | Continuity deepens a specific history | Minimal source-linked form only |
| Tradition/legacy recognition after repeated evidenced practice | B | Familiar people pass on or contest what they learned | The player recognizes an inheritance rather than earns a label | Reuse existing evolution; reveal late |
| Culture presentation of the same committed encounter | B | Familiar forms of address, memory wording, and voice improve comprehension | Consistent presentation supports recognition without changing outcomes | Maintain; delay new pack breadth |
| Hidden DNA read from capabilities plus cited social history | B for an explanation; C for a replacement scoring engine | A late interpretation explains a history the player already knows | Recognition can reinforce attachment; a hidden total cannot | Reuse and bound; no new engine |
| World-history lineage reduction for a demonstrated generational payoff | B, conditional; C before that payoff exists | A successor encounters an explicitly inherited record | Return depends on caring about the predecessor first | Reuse existing reducer only when needed |
| Legendary interpretation attached to a genuinely remembered long history | B, conditional | The player recognizes an exceptional account and its limitations | Existing memories gain significance; the label is not a daily hook | Last, gated evaluation only |
| More legendary concepts, affinity combinations, or hidden unlock thresholds now | D | No present human situation improves | Encourages chasing a recipe instead of remembering lives | Reject |
| New general workflow engine, graph store, scheduler, or event bus | C | No additional player-visible meaning | None until an A slice hits a measured constraint | Defer |

### Existing Baseline Versus Proven Experience

The repository already contains deterministic daily production, relationships, memories, Chronicle grounding, story-chain scheduling, sect evolution, culture packs, diplomacy/archive surfaces, historical-site persistence/resolution, discovery lifecycle, contests, legendary evaluation, and world-history domain work. Do not rebuild these under new names.

The current daily producer explicitly supports meditation, rest, and forge-alliance actions. Its documentation does not establish a broad autonomous social world, completed goal advancement, or long-term variety. Story Issues have bounded read/projection code and an explicit internal relationship-outcome producer, but API/UI rollout defaults off. Internal commands and passing integration tests are not proof that a player can encounter the full loop in ordinary play.

Some historical-site source families have typed writers without a normal gameplay caller. Discovery, fragment, contest, and legendary domain persistence does not establish owner-facing end-to-end availability. Treat each proposed slice as needing proof of **producer -> committed fact -> authorized read -> visible consequence -> player comprehension**.

## B. Story Issue System

### Unit Of Meaning

A Story Thread is an unresolved human situation. A Story Issue snapshot is the bounded Today selection of those threads and person-linked updates. Neither is a quest, task, ticket, mandatory objective, or simulation turn.

An opening requires a committed event, identifiable affected people, an explicit unresolved condition, and a defined family-specific closure predicate. A generic question such as "what does this mean?" is not sufficient evidence that a tension exists. A situation may be worth recording without qualifying for an ongoing issue.

| Candidate family | Minimum facts for opening | Advances when | Closes when; do not infer |
| --- | --- | --- | --- |
| Mei and Ren disagree | Same-sect participants, declared object of disagreement, source/root, and an unresolved response or decision | A linked canonical exchange materially changes that disagreement | An explicit outcome addresses the same object; increased friendship alone does not close it |
| Li Shen disappears | A producer records an actual unresolved absence and affected counterpart; an unqueried or missing roster row is insufficient | A verified sighting, message, or return event explicitly cites the absence | A canonical outcome accounts for the absence; lack of new events is not resolution. Defer until such a producer exists |
| A visitor arrives | Persisted arrival plus a named host and a declared unresolved request/consequence | Canonical host/visitor actions address that request | Request accepted, refused, withdrawn, or otherwise answered through the owning outcome contract; arrival alone is not tension |
| A treaty fails | Explicit canonical breach/failure outcome, counterparties, affected named representative, and unresolved response | A supported diplomatic response changes that pressure | An explicit response outcome addresses it. Clean treaty expiry/fulfillment is not failure |
| A recovered archive is disputed | Recovered artifact/source IDs, named investigators, supported competing readings or a specific unanswered condition | New cited evidence or canonical person-to-person response | An evidence-valid interpretation outcome or explicit accepted continuing dispute, not the expedition merely returning |

Enable only one or two source families initially. The table is a producer specification, not a claim that absence, visitor requests, or treaty breaches are currently wired.

### Lifecycle

| State | Entry authority | Presentation consequence |
| --- | --- | --- |
| `OPEN` | Validated canonical opening declaration | Eligible for selection; no claim that the player must fix it |
| `ACTIVE` | A later meaningful linked event | Show the changed situation, not the entire event history |
| `ESCALATING` | Explicit canonical escalation in the same episode | Explain the new human consequence; severity or dramatic prose alone is insufficient |
| `DORMANT` | Configured number of committed simulation dates without a meaningful advance; initial default three | Omit from the lead pool; preserve unresolved history, not a backlog |
| `RESOLVED` | Explicit source-cited outcome satisfying the family's closure predicate | Preserve a readable outcome in person/history views; do not auto-reopen on delayed scheduled beats |
| `SUPERSEDED` | Explicit absorption/replacement outcome linking another valid same-sect episode | Retain both histories and the absorbing source; ranking a different lead never changes lifecycle state |

A new linked development can reactivate dormancy. A genuinely new tension after closure creates a distinct episode. Reusing the same participant pair is not enough to merge different disagreements: require a situation key/object and root link. Audit the current pair-based continuation before adding source breadth so unrelated tensions do not become false clusters.

Creation, advancement, and closure declarations carry schema/policy version, source family, thread/root identity, recorded simulation-date association, participants/roles, unresolved condition references, and any replacement links. Validate exact matches against canonical facts. Preserve replay identity and conflicting-key rejection. Extend the existing outcome service; do not create a parallel quest manager.

### Selection Policy

Eligibility precedes ranking. Select only `OPEN`, `ACTIVE`, and `ESCALATING` threads whose facts and visibility checks pass. No eligible lead is a valid result.

Use one lexicographic policy, in this order:

1. **Human stakes:** a structured risk, need, commitment, or responsibility concerning identifiable people. Role, roster size, impressive language, and popularity do not establish stakes.
2. **Consequence visibility:** a committed change with a direct route to its evidence and affected person. Do not reward simply having longer prose.
3. **Relationship impact:** canonical transition kind and significance tied to the event; distinguish a changed relationship from another copy of a reciprocal change row.
4. **Continuity:** an explicit new development in a previously established episode. Preserve the lead across comparable developments, not against clearly greater human stakes.
5. **Novelty:** a materially new canonical development, not new wording for an old event. Without surfaced-history data, do not claim perfect knowledge of what the player has read.
6. **Recency:** latest material event time, followed by stable canonical event ID and thread ID for complete tie-breaking.

Version and hand-calibrate mappings using sanitized examples. Do not build an opaque weighted engagement score. Reconcile the existing design document's older consequence-first list before changing runtime policy; no two competing rank orders may claim authority.

Main Story: zero or one. Supporting Stories: zero to five distinct episodes, with person/source diversity only among comparable stakes. Character Updates: zero to eight, at most one per person, avoiding represented sources and cast. No filler, visible scores, or background activity aggregate without a trustworthy bounded count.

Preserve event deduplication through intermediate provenance, not only root/latest IDs. Bounded query truncation must never silently discard the top eligible story or become a false quiet result. A hash rotation is stable but does not guarantee eventual coverage; verify coverage over repeated eligible fixtures and revise only with demonstrated starvation.

### Time And Interaction

The latest committed simulation date anchors snapshot/dormancy, not a real-world 24-hour wait. An immediate response can commit a scene transition and advance the same thread several times in one session. Replay uses recorded date associations rather than today's run date. Missed visits create no debt to clear. The asynchronous daily worker continues independent activity; it is not the only permitted owner of a supported immediate consequence.

## C. Historical Site System

### MVP: One Archive With A Human Past

**Value class: A only after the player knows a person and record associated with it; otherwise B and deferred.** The player cares because a place holds part of somebody's history. A site with no known human consequence is a location record, not an attachment feature.

Choose one archive-loss/recovery scenario, one site, and two familiar people. Before a loss, let an actual canonical encounter establish who used the archive and what record mattered. Do not backfill a touching memory when the archive burns. For testing, use a clearly labeled deterministic scenario, never invented player history.

1. An owning world-history command records a qualifying archive-fire/disaster outcome with source IDs, actual committed losses, location, ownership, and surviving/recovered records when present. The existing command is explicit; no automatic fire caller should be claimed or added merely for content cadence.
2. The existing source predicate projects the site idempotently. The site stores its historical cause, region, visibility, lifecycle/version, and append-only evolution provenance.
3. An authorized read reveals the owner's site or explicitly public existence. Private fragments, people, and evidence stay owner-scoped even when the location is public.
4. The player can inspect why the site exists, who is affected, what is actually known, and whether a validated expedition is possible. Missing profile facts block expedition readiness honestly.
5. An expedition can visit or recover an existing site. It cannot create a ruin, fabricate its source history, or assume missing danger, location, or artifacts.
6. Canonical outcomes feed person memories/relationships, a specifically eligible issue, and optional Chronicle narration. The source record remains readable if prose fails.

Use the existing five site states: `active`, `declining`, `ruined`, `lost`, `recovered`. A lost discovery is not automatically a physically lost site; a recovered site does not mean all knowledge is restored. Discovery of a location is distinct from its historical creation.

Approved implemented origin categories remain committed disaster impact, verified discovery, terminal collapse, resolved war with site impact, and established migration. A war, collapse, migration, or discovery label alone is insufficient. Enable additional producer families only when their qualifying owner workflows exist and pass positive/near-miss/replay tests.

**Visible payoff:** the player recognizes the affected person, sees the actual lost/recovered record, and follows a supported question. **Memorable moment:** a familiar person responds to that record differently than their companion. **Return hypothesis:** a specifically named unresolved interpretation or relationship, not another ruin waiting to be harvested.

## D. Expedition System

**Value class: A when roster choice changes a legible human consequence; D if the only payoff is an item rarity roll.** Reuse the production resolver rather than add another expedition engine.

The player-facing chain is:

`Player -> existing Historical Site -> selected Expedition -> committed Event -> source-linked Memory -> evidenced Relationship change -> eligible Story Issue -> optional Chronicle`

The actual writes form one causal fact bundle; memory-before-relationship in this reading sequence does not authorize either projection to invent or retroactively cause the other.

### Complete Flow

1. Inspect the historical cause and available facts for a visible existing site.
2. Select an owned leader, duplicate-free eligible roster including that leader, and a supported strategy. The server validates ownership, access, source profile, and inputs. A preview is not a result.
3. Submit through the existing same-origin BFF, CSRF, and idempotent command boundary. Pending, blocked, failed, and resolved remain distinct. Offline writes are disabled and never queued.
4. The existing worker claims the submission, rechecks mutable site/profile/roster facts, and resolves deterministically from canonical inputs and a versioned policy. Unknown inputs produce blockers, not guessed capability or success.
5. Atomically persist the outcome, participants, source site/profile versions, returned artifact IDs, supported site transition, relationship changes, memory hooks, and outbox work. Outcome retry emits no duplicate event, memory, or bond change.
6. Present the returning people and one concrete change first. Allow the player to inspect the outcome and source; do not require reading long Chronicle prose to discover whether anything happened.
7. Open/advance an issue only if a named human condition remains unresolved. Success or acquired artifacts alone must not manufacture a lifelong question. A complete encounter can simply end.
8. A supported immediate response to the returned people may continue within that session. Expedition duration follows the existing action contract; no mandatory next-dawn wait is added to the conversation afterward.

### Consequences And Counterplay

- Compare the existing split/grouped and mentorship inputs through understandable tradeoffs, not a hidden optimal composition. Keep exact internal scores out of primary narration, but disclose the facts required for informed choice.
- Reuse recorded trust/cohesion outcomes and source-linked recollections. A positive numerical delta is not automatically affection or reconciliation.
- Failure may leave access unresolved and produce only those retreat, bond, or recollection facts the resolver actually supports. Do not introduce permanent injury, death, artifact inventory, prestige balances, or affinity rewards merely because evaluation payloads mention values; those need owning models and approval.
- Stop repeated resolved attempts from duplicating the same recovery evidence. A new interpretation must require new independent facts, not another run of the same reward loop.

**Memorable payoff:** "I sent Mei with Ren; the recovered account changed what passed between them." That sentence may be shown only when its constituent events are actually recorded. If players instead recall only success percentage or rewards, revise the consequence presentation before adding more sites.

## E. Discovery System

**Value class: A for a bounded question people disagree about; B for provenance; C for a generic knowledge platform.** Build one interpretation end to end using existing lifecycle/evidence services.

`Evidence -> Hypothesis -> Discovery -> Tradition -> Legacy -> Lost -> Rediscovered`

This is a conceptual historical arc, not a mandatory unlock ladder. The implemented lifecycle also has `unknown` and `fragmented`; losses can occur after discovery, tradition, or legacy. A discovery need not become a tradition, and a tradition need not become legendary.

### Implementation Contract

- Evidence identifies canonical source event/entity, owner visibility, subject, participant role where required, supported kind/qualifier, time/generation where explicitly known, and any verification or contradiction link.
- The source owner emits a structured declaration. A summary, artifact lore paragraph, Chronicle, or AI interpretation is never evidence. Reuse existing allowlisted evidence contracts; add a kind only with its producer and near-miss tests.
- Hypothesis formation uses authored deterministic predicates over available evidence. In the first slice, author two bounded candidate readings; do not ask an LLM to generate executable hypotheses.
- Discovery records a supported interpretation and citations under its policy version. When several readings qualify, preserve uncertainty rather than choose truth from the largest score.
- Tradition requires repeated, witnessed transmission through people plus an existing supported evolution transition. A single recovered manuscript does not prove people adopted it.
- Legacy requires explicit continuity or succession provenance, not elapsed calendar time or renamed generations.
- Loss changes access/transmission state while retaining original discovery and evidence history. Rediscovery adds separately verified new evidence without overwriting the old reading.

Players choose supported human actions such as examining an existing record with an eligible person or hearing a witness where those commands exist. They do not select "Research Shadow," "Research Time," or a desired output concept. The UI offers no affinity shopping list.

**Why it becomes memorable:** a record revises the player's understanding of a person they already met. **Why it creates attachment:** people can disagree intelligently without either becoming a villain. **Why return:** the next supported evidence or response may change that understanding; the game does not promise a predetermined revelation tomorrow.

## F. Contested Discovery System

**Value class: A when a known relationship carries the disagreement; B for the existing evidence engine.** Delay a general debate interface until one disputed account works.

### Founder Example: Preservation Or Deception

A canonical act may establish that a founder restricted records. It does not establish a hidden motive. A preservation reading requires independent evidence of a documented threat and an actual protective consequence. A deception reading requires independent evidence of material concealment or a misleading account. If only restriction is recorded, neither motive may be asserted as fact.

Use the existing versioned contest rules rather than invent a second score: primary record weight 3, verified fragment 2, independent record 2, witness testimony 1; deduplicate each source/polarity, and require the current independent-support predicate. These weights describe evidential support, not psychological certainty or morality. Sanitize and hand-review calibration before widening producers.

### Contests And Outcomes

1. Validate same-sect, authorized, exact structured candidate/evidence declarations.
2. Keep support and contradiction separate; duplicate testimony copied into multiple records is not independent evidence. Do not multiply reciprocal or derived copies.
3. Show what each interpretation explains and what it cannot explain, citing returned sources. People may hold different readings without one being declared objectively correct.
4. A source-cited canonical outcome directive can record consensus, permanent dispute, schism interpretation, or synthesis. Scores alone produce none of these outcomes.
5. Synthesis needs a separately supported new reading that cites both components. It is not "average the scores" or "both sides win."
6. Social reconciliation and historical consensus are different. Two people can restore cooperation while disagreeing; an interpretation outcome must not fabricate a healed relationship.

The current schism outcome is an interpretive record, not authority to split rosters, transfer ownership, destroy a sect, or trigger PvP. Defer a gameplay schism until a separate deterministic social-separation contract defines affected people, consent/agency, assets, counterplay, and replay behavior. No new schism economy in this roadmap.

**Return hook:** "Will Mei and Ren find a way to work together while disagreeing about the founder?" Enable that hook only after an actual canonical disagreement and unresolved cooperation condition exist.

## G. Lost Discovery System

**Value class: A only when the player knew what was lost; B for preserving a cited scar.** Unknown knowledge disappearing is bookkeeping, not loss the player can feel.

### Loss, Fragments, And Recovery

- Archive loss requires a committed destruction outcome identifying actual affected records/discoveries and explicit surviving fragments. A fire label alone is not proof of knowledge loss.
- A founder's death does not erase every discovery they knew. It can affect transmission only when a canonical death producer exists and the record explicitly identifies a dependent practice or unsupported succession. Do not assume a death producer is live.
- Fragments are existing partial records with source, owner/access, content digest, and verification state. They are not percentages of a collectible completion bar. A rumor is attributed testimony, not a verified fact merely because it was saved.
- Use `LostDiscoveryService` and the existing lifecycle. Recovery evidence cites an actual fragment plus a verified fragment, independent record, or supported witness testimony under the owning rules. Missing evidence remains missing.
- Rediscovery produces a new cited transition. Original discovery, loss, fragment, contradictory evidence, and later reinterpretation remain separately inspectable.
- A scar is a source-linked durable consequence of a real loss, with known scope and end/recovery conditions where supported. Add only the minimal read projection needed for this slice, not a universal trauma score or permanent modifier stack.
- Legacy survives as recorded history even when current access is lost. A recovered account need not restore the former practice, resolve its controversy, or recover every record.

No loss is punishment for missing a login, and no calendar decay should silently erase beloved history. Avoid manufacturing disasters to keep a recovery treadmill populated. Provide an honest partial/irrecoverable result when the source facts support one, with no promise that enough retries produce a perfect ending.

**Visible and memorable:** the player recognizes a previously witnessed record and the person who now carries part of it. **Attachment:** recovering it can continue a relationship or transmission, not simply reverse an inventory deletion. **Return:** a specific surviving lead gives reason to resume without a deadline or guilt.

## H. Legendary Discovery System

**Value class: B after a remembered multi-generation history exists; D as new concept breadth today. Delay expansion.** Existing evaluation code is enough to test whether rare history is recognizable before adding any more concepts.

The following are thematic examples, not equations, unlock recipes, code predicates, or required affinity totals:

| Thematic association | Possible historical reading, never a promised result |
| --- | --- |
| Time and Space; Creation | People reconstruct something believed lost from independent histories, with unresolved source conflicts retained |
| Life, Death, and Time; Rebirth | A supported tradition is transmitted again after a real rupture; neither resurrection nor a combat effect is implied |
| Shadow, Memory, and Dream; Forgotten Paths | A proposed presentation theme for restricted and recovered records, not an implemented legendary concept or new discovery enum |
| Order, Chaos, and Harmony; Paradox | Multiple well-supported readings remain productive without a fabricated single truth |
| Void, Entropy, and Death; Oblivion | A documented history of restricted or lost knowledge with genuine recovery/verification limitations; never a reward for grief farming |

The existing canonical concept set is Creation, Paradox, Fate, Infinity, Origin, Oblivion, and Rebirth. Do not add Forgotten Paths to runtime because this document uses it as an example.

### Eligibility, Weakness, And Counterplay

- Retain the current evaluator's minimum explicit three generations, traditions in at least two generations, discoveries in at least two generations, validated historical scar, independent counter-evidence, and bounded support requirements. These are current code facts, not proposed player-facing goals or proof of balanced rarity.
- Generation IDs require real, recorded cohort/lineage boundaries. Never manufacture generations from dates, extra accounts, renames, repeated commands, or a playtime threshold.
- Require independently sourced social transmission or relationship provenance if the design claims relationships shaped a legendary history. That is a proposed extension requiring source predicates; do not pretend existing concept weights already prove it.
- A qualifying record retains the people, contradictory sources, and unresolved limitations that made it exceptional. Multiple qualifying concepts remain contested; no score selects the true cosmology.
- Pair every benefit with a vulnerability. Rebirth may contextualize reconstruction but remains open to new counter-evidence; Origin depends on verifiable lineage; Fate's past pattern can fail under novel evidence; Oblivion's restricted records are harder to verify and recover.
- Counterplay uses established ways to preserve, inspect, independently corroborate, contest, or withhold one's own evidence under access rules. Do not add source destruction or private-evidence theft as a shortcut.
- PvE impact initially means source-cited context and authorized options at existing sites, not passive stats or immunity. PvP impact initially means a public, contestable historical claim or treaty context only where public facts permit it. No combat multiplier, exclusive win condition, or second competitive ladder.

**Why care/return:** the player recognizes the lives behind an unusual interpretation and wants to see how successors understand it. If the memorable part is only "I unlocked Creation," do not ship the label. Rarity cannot substitute for attachment, and thresholds alone do not prove rarity; measure qualifying histories in sanitized replays before player exposure.

## I. Sect DNA System

**Value class: B for a source-cited explanation of an existing history; C for a new omnibus numerical engine.** Hidden numbers still invite a tech tree if players must secretly optimize them.

Keep the existing 21-dimension capability vector and legacy compatibility behavior. Do not expand it into parallel score axes for every abstract value, scar, or relationship. Instead maintain a bounded interpretation view over distinct existing sources:

| Dimension of understanding | Source authority | Player expression |
| --- | --- | --- |
| Capabilities | Existing canonical practice/mastery evidence | What particular people have demonstrated |
| Values | Repeated explicitly tagged choices and consequences, with counter-evidence | A supported interpretation of what the community repeatedly protected or disputed, not an inferred moral alignment |
| Patterns | Recurring distinct event histories | A source-cited tendency, not a promise of future behavior |
| Relationships | Persisted bonds and change provenance | Who taught, depended on, or disagreed with whom |
| History | Canonical events and explicit generation lineage | Particular turning points, not a lifetime event count |
| Traditions | Supported repeated transmission and existing evolution transitions | A practice people recognize, inherit, alter, or contest |
| Discoveries | Validated interpretation records and citations | What people came to believe and why it remains uncertain |
| Scars | Explicit losses/consequences and source-linked persistence | A documented influence on later history, never an assumed emotional diagnosis |

Equal capability totals with different histories should support different readings. A contradictory history may support several contested readings. Culture labels, UI behavior, reading time, generated prose, and player self-report feedback contribute no DNA evidence.

Delay identity presentation until the player has witnessed enough relevant people and repeated history to recognize its explanation. Do not change simulation scoring solely to hide an early reveal: separate evidence eligibility, interpretation, and presentation policy. No founding class, alignment, philosophy, or tradition picker. Later behavior can complicate or displace an identity without rewriting earlier facts.

**Why care:** "I recognize why others describe us this way." **Visible:** a late interpretation with named contributors and sources. **Memorable:** the player can recount a moment behind the label. **Return:** later actions can test that reading. If only the hidden vector changes, defer the work.

## J. Attachment And Retention Design

### Make Choice Consequences Felt

Every slice must specify its **Agent, Relationship, Memory, and Event** impact separately. A feature that cannot identify at least one affected person and a legible consequence does not enter the funded roadmap. Not every event needs to change all four; a rest action must not acquire a fabricated social consequence to fill a checklist.

For each offered choice, record the understood stakes, the legitimate response alternatives, the deterministic outcome branches, and what later scene differs. Differences may be refusal, changed access, cooperation, or a persistent disagreement; they need not all be resource gains. If only reward copy differs, the choice is not ready.

Use one canonical event to carry situation -> chosen response -> immediate change -> supported remaining question. Put essential facts in a concise reading path; keep detailed evidence and long Chronicle prose optional. Observation must replace repeated explanation, not hide necessary stakes. An AI outage must not conceal the consequence.

### First Encounters And Returns

- First five minutes: remember one person, one specific situation, and the player's response. Meet people before the sect's interpretive identity.
- First thirty minutes: witness a later response that depends on an earlier choice; see a supported relationship/memory change rather than complete a tour of systems.
- D1: return to a named person and an actual changed condition, not a refreshed content quota.
- D3/D7: recognize continuity, changed cooperation, or a shared history. Quiet periods are legitimate; repeated identical introductions are not.
- D30: remember a relationship/history arc and, only if supported, how a later person or tradition inherited it. Do not require multi-generation content just to manufacture a D30 hook.

No streak loss, login guilt, artificial urgency, random catastrophe cadence, or mandatory 24-hour delay. Free response opportunities must not depend on activity ingestion or waiting for Momentum refill unless a specific existing cost truly applies; do not add a resource gate to understanding people.

### Research Gates, Not Assurances

Proposed acceptance thresholds below must be agreed before recruitment; they are not current measurements. Use 5-10 moderated participants for usability discovery, not statistical proof of retention. For Phase 1, aim for at least 80% to identify the affected person and supported change within 60 seconds without prompting, and at least 70% to recall one person plus a specific encounter at a next-day follow-up. At least 80% should distinguish their committed choice from an unchosen alternative and name the observed consequence.

Record qualitative failures and confidence, especially weak-name recall, invented motives, and "nothing I did mattered." Compare with the prior experience using equivalent scenarios. Later retention testing needs separately sized cohorts, consistent D1/D7/D30 definitions, assignment/opt-in policy, and a predeclared minimum practical improvement based on the observed baseline. Do not invent baseline percentages or infer causality from a tiny cohort.

Optional clarity self-reports, views, and source/person opens are diagnostic signals, not measured attachment or comprehension. Collect only bounded allowlisted telemetry, respect offline read-only behavior, and never feed engagement signals into canonical story ranking.

## K. Anti-Meta Design

Do not prevent optimization by making rules arbitrary or unknowable. Preserve informed choice and auditable deterministic predicates; prevent dominant recipes through provenance, tradeoffs, and independent history.

| Risk | Measure | Failure condition to test |
| --- | --- | --- |
| Rush Creation/Fate/Oblivion/Shadow | No concept-targeted commands, affinity shopping, guaranteed recipes, or exclusive power advantage | Repeating one action deterministically guarantees the same legendary output across unrelated histories |
| Farming loss or betrayal for rarity | Deduplicate/cap sources; never make intentional cruelty a required shortcut or increase hidden rarity from harm alone | Destroying more records reliably dominates preservation in every path |
| Evidence laundering | Validate exact source declarations, independent origins, polarity, generation, and same-scope access | Duplicate copies or repeated projections count as independent witnesses |
| Famous cast crowds out everyone | Keep story caps, comparable-stakes diversity, and measured eligible-person coverage | Less frequent members never appear despite relevant canonical activity |
| Hidden DNA becomes a class recipe | Interpret capabilities together with supported social history and contradictions | Equal totals always erase different histories into one identity |
| Repetitive simulation becomes a content treadmill | Add one supported relational consequence branch before more event families; vary actual causal histories, not just prose | Different player choices and recalled memories never alter later canonical facts |
| Replay means random endings | Same inputs/seed/version reproduce facts; different supported choices, roster, or evidence can change outcomes | Reloads change canonical results or AI phrasing determines history |
| PvP discovery becomes permanent dominance | Keep interpretations context-only; require separately approved domain actions for consequences | A legendary label bypasses existing diplomacy/combat/ownership rules |

Replayability comes from different human histories under understandable rules, including legitimate quiet, refusal, blocked access, disputed readings, partial recovery, and irrecoverable records. Never advertise every failure as a hidden reward path. If there is no informed counterplay to a proposed consequence, delay it.

Culture changes expression only. Historical contact or migration can matter when a canonical event records it, under the same rules for all cultures. A culture pack must not increase evidence weight, success chance, legendary eligibility, or a hidden identity score.

## L. Technical Architecture

### Reuse And Ownership

| Boundary | Existing owner to extend | Next bounded change |
| --- | --- | --- |
| Autonomous daily facts | `DailySimulationProducer`, pure agent decision rules, `DailySimulationWorker` | One supported memory/relationship-conditioned continuation and a real goal transition where needed; no wholesale orchestrator rewrite |
| Relationship state and provenance | `RelationshipService`, change ledger | Add only approved interactions/outcome predicates needed for the human scenario |
| Memories | Memory hooks and `MemoryMaterializationService` | Preserve source, owner, attribution, and bounded recall; do not infer witness memories |
| Story Issues | Existing declaration, projection, selector, outcome service | Situation-specific links, semantic closure, complete deduplication, and honest bounded-read status |
| History-created sites | World-history/source-origin services and `HistoricalSiteService` | Wire one approved archive-origin workflow to a reachable authorized operation |
| Expedition facts | Existing submission repository and `ExpeditionResolutionService` | Close the actor/outcome-to-evidence-to-human-question loop; no new resolver |
| Interpretations/loss/contests | Existing discovery services and pure lifecycle/contest rules | One authorized player-visible interpretation/recovery path using current persistence |
| Identity/legendary/legacy | Existing evolution, legendary evaluator, world-history reducer | Reuse cited partial views only after earlier player-value gates |
| Narration | Existing Chronicle pipeline, grounding, storyteller adapter | Render selected committed facts and attributed memories within current budgets |

Logical flow:

`owning deterministic command -> canonical event + fact projections + source provenance + existing outbox -> bounded owner read -> person/situation/consequence -> optional grounded prose`

Player reading order is not transaction order. Source-owned writes are atomic where supported; downstream publication uses the existing retryable outbox. Projections may interpret facts but never become evidence of facts the source does not contain.

### Required Contracts

- Keep FastAPI, async SQLAlchemy, PostgreSQL, the existing worker plane, and outbox. No new message broker, graph database, RAG stack, generic narrative workflow engine, or parallel scheduler.
- Declare exact source families and policy versions. Validate original episode root, explicit situation/object links, same-sect references, source-event roles, independent evidence, and outcome-specific declarations before projection writes.
- Persist deterministic event IDs and payload hashes. Identical replay returns original results; conflicting same-key content fails. Lock owning aggregates and test concurrent requests, partial failure, and stale profiles. No side-effecting GETs beyond explicitly accepted telemetry behavior.
- Keep Story Issue candidate evaluation at the current 500-row contract and output at 1/5/8; do not silently infer complete history from a page. Report truncation/partial scope rather than falsely presenting quiet. The bounded daily raw-event read for standalone updates is an explicitly accepted exception, not a fully materialized pipeline.
- Separate occurrence time, committed simulation-date association, and human generations. Rebuild historical projections from recorded associations and versioned facts. Do not relabel old events with the newest run date; legacy sources without enough facts require a documented backfill policy or an unavailable state.
- Reuse current routes and same-origin BFF, validated schemas, centralized query keys, and mutation invalidation. Do not invent a separate permanent navigation area for each conceptual subsystem.
- Owner-private evidence is not service-worker cached. Public site summaries do not expose private participants, contested records, or artifact contents. Resolve current shared-cache account isolation before expanding offline scope.
- Keep culture and AI outputs out of eligibility, scoring, ownership, economy, combat, and timing. Provider input is selected deterministically after commit; retain the existing one-call-per-sect-day ceiling and low-value fallback. No per-event calls or AI-generated canonical questions/outcomes.
- Retain temporary default-off API and frontend build switches. A frontend switch needs a rebuild. Rollback restores prior Today presentation while retaining forward-compatible event readers and canonical data; never downgrade or erase history to hide a feature.

### Verification And Release Evidence

Test each slice at its owning domain/service before API/UX expansion. Required cases include deterministic branches, missing facts, near-miss source families, authorization, duplicate delivery, conflicting payloads, transaction rollback, provider failure after gameplay commit, contradictory evidence, quiet versus unavailable, and source navigation across Today/person/Chronicle/history.

Use real PostgreSQL and sanitized 5/50/500-member histories for query plans, concurrent reads/writes, projection completeness, and replay. Existing query targets are P50 <= 100 ms, P95 <= 250 ms, P99 <= 500 ms for the defined workload; authenticated HTTP latency is a separate measurement. A 20-read local fixture is not staging acceptance. Run migrations on a disposable database without resetting existing local volumes.

Staging preflight currently reports the expected `wuxia-api-staging` app absent. Verify identifiers/access and provision only through approved operations work. Until then, no rollout, retention improvement, production freshness, or staging performance claim is valid. Moderated research and invited-cohort acceptance remain external gates even when all tests pass.

## M. Implementation Roadmap

The [Living Chronicle Sprint Plan](living-chronicle-next-evolution-sprint-plan.md) converts these phases into ten dependency-gated sprints with task IDs, demos, exclusions, and separate engineering, player-validation, and operational acceptance. Start with Sprint 0 and the Phase 1 tranche; later sprints remain conditional backlog.

Each phase is an independently stoppable vertical slice. Later phases are conditional investments, not commitments or unlock stages. Complexity is relative engineering risk, not a calendar estimate; estimate delivery only after the first fixture and current producer audit.

### Phase 1: Make One Person And One Choice Matter

**Player value/class:** A. Meet people first; a later scene visibly depends on the player's earlier response and a recorded relationship/memory.

**Work:** Choose one familiar pair and one concrete disagreement. Define two legitimate response branches and their supported outcomes, including refusal or continuing disagreement. Extend the existing daily decision/goal path only enough to produce one meaningful later continuation. Wire the approved family-specific Story Issue opening/advancement/closure to a reachable command rather than relying on internal test invocation. Keep immediate supported consequences playable in the same session. Preserve founding responses and defer identity interpretation. Remove repeated explanatory text from this path without hiding essential facts.

**Agent / Relationship / Memory / Event:** Preserve the person's own recorded goal; apply only the approved interaction; save an attributable recollection only when warranted; commit distinct, replay-stable choice and continuation events.

**Risk reduction:** Directly tests attachment and agency, and distinguishes meaningful simulation from more narration. Also exposes whether the current pair-based issue continuation creates false clusters.

**Complexity:** Medium. Existing surfaces and persistence reduce build work; semantic outcome design and causal comprehension are the hard parts.

**Dependencies:** Baseline playtest capture; agreed branch/outcome table; source declaration and situation key; owner/actor validation; explicit date association; configurable validation deployment and available staging.

**Acceptance:** Two supported choices lead to distinguishable canonical continuations from an otherwise identical fixture. Replay/AI failure preserve the consequence. Main selection and closure cite their exact sources. Existing founding regressions pass. Moderated person/change/agency recognition reaches the proposed Section J thresholds or the team revises this slice before expanding. D1 motivation is recorded in participants' words, not inferred from clicks.

**Stop rule:** If players still describe "I watched things happen" or cannot name a person, do not fund sites or legendary breadth. Rework this encounter.

### Phase 2: Give A Shared History A Place

**Player value/class:** A, conditional on Phase 1. A known record and person give one archive site a reason to exist; roster choice produces a memorable return.

**Work:** Implement the one-archive vertical slice in C/D using existing source predicates and resolver. Make a valid profile reachable through its authorized source owner. Connect the canonical cause, selected roster, materialized outcome, supported memories/bonds, specific unresolved human condition, and Chronicle sources. Define a real closure predicate for the discovery question; do not ship a generic rhetorical hook as an unresolved state.

**Agent / Relationship / Memory / Event:** Player selects actual eligible people; resolver uses supported mentor/bond inputs; recollections retain exact source ownership; artifact/site changes and outcomes are distinct canonical events.

**Risk reduction:** Tests whether exploration deepens attachment or merely creates loot demand. Proves site origin/expedition separation, privacy, and the end-to-end consequence bundle before multiplying site families.

**Complexity:** Medium-high integration risk; no new site engine or inventory platform.

**Dependencies:** Phase 1 passes; canonical archive/source facts and authoring policy; one valid profile; idempotent roster submission; site/evidence ownership; closure-condition producer; measured query freshness.

**Acceptance:** One qualifying historical event creates exactly one existing site; a near miss creates none. Expedition never creates a site. Pending/blocked/failure/artifact-free/success have distinct truthful outputs. Replay emits one outcome bundle. Participants can name who returned, why the place mattered, and what changed between people; a successful numerical result alone does not pass. Same-session response is possible when a supported immediate action exists; no invented 24-hour delay. No private evidence enters offline cache.

**Stop rule:** If players care only about loot or cannot explain why the site matters to anyone, revise the site/roster consequence or defer exploration breadth.

### Phase 3: Let People Disagree About What They Remember

**Player value/class:** A for one contested account and a later partial recovery; B for its provenance. This is not a general knowledge-management release.

**Work:** Add authorized reads/actions for one two-reading dispute using the existing contest engine. Record support and contradiction, allow an explicitly grounded outcome or continuing dispute, and distinguish social reconciliation from evidence consensus. Extend that same known record through one qualified loss, surviving fragment, verified recovery, and rediscovery using existing lifecycle services. Use a minimal scar projection only if it explains a later human consequence. Reuse existing tradition transmission where actually evidenced.

**Agent / Relationship / Memory / Event:** The same small cast remains present; disagreement/reconciliation changes only through explicit interactions; memories recall witnessed facts, not hidden motives; every interpretation/loss/recovery cites separate canonical causes.

**Risk reduction:** Tests whether epistemic uncertainty is engaging or confusing, whether loss has emotional value, and whether repeated evidence reads increase overload. Avoids overbuilding contested/legendary taxonomies before a comprehensible example.

**Complexity:** High semantic integration risk, bounded by one account and existing storage/rules.

**Dependencies:** Phase 2 passes; explicit interpretation/resolution declarations; authorized fragment/recovery contracts; source independence rules; named loss and recovery producers; disclosure/research consent where needed.

**Acceptance:** Two supported readings remain contested without a numeric winner. Unsupported motives remain unasserted. A loss does not erase its original discovery. Rediscovery requires independent valid evidence and cannot be farmed by replay. A relationship may improve while historical disagreement remains. Participants distinguish fact, interpretation, and missing evidence, and remember at least one person behind the dispute. If they cannot, reduce the explanation/branching before release.

**Stop rule:** No physical schism, evidence market, public discovery war, or added cosmology until this bounded dispute/recovery is intelligible and valued.

### Phase 4: Recognize A History Worth Inheriting

**Player value/class:** B with an A-facing payoff only if players already recognize the relevant people/history. Additional abstract infrastructure remains C; new concept breadth remains D.

**Work:** Surface a late bounded identity/legacy reading from existing evolution/world-history projections with named contributors and explicit generation lineage. Evaluate existing legendary concepts against sanitized counterfactual histories offline first. Expose a legendary interpretation only if the player-facing history is independently meaningful and its paired vulnerability is understandable. Add a small public historical claim/contestation only if existing diplomacy visibility and counterplay are sufficient. Otherwise stop at private history.

**Agent / Relationship / Memory / Event:** Successors receive cited inheritance rather than copied personalities; recorded mentorship/transmission matters; known memories remain attributed; generation and interpretation events cannot mint gameplay power or ownership changes.

**Risk reduction:** Tests whether identity feels earned and legendary labels describe history rather than generate a rush meta. Protects against sunk-cost expansion of systems that already have code but no visible value.

**Complexity:** Medium for a bounded existing read; high for new generations, source predicates, or public contestability. Fund the former first; split/defer the latter if owners or counterplay are missing.

**Dependencies:** Phases 1-3 pass and retention evidence justifies investment; genuine lineage records; existing evolution proof; independent counter-evidence; validated scar facts; staged privacy/performance review; no unresolved dominant strategy.

**Acceptance:** Different supported histories with equal capability totals can yield different or contested readings. Repeating one action does not guarantee a legendary result. Every eligible concept has citations and a weakness; multiple eligible concepts remain contested. Players can name contributing people/events before naming the identity. No culture-specific mechanics, direct legendary power modifiers, or public exposure of private sources. D7/D30 conclusions require the agreed cohort evidence, not release notes.

**Stop rule:** If removing the legendary name leaves the encounter just as valuable, keep the historical encounter and defer the label. Do not expand the concept set to justify the phase.

## N. Priorities

1. **Build next:** one person-linked choice whose later canonical continuation differs, with a specific unresolved condition and a genuine closure predicate. This is higher value than another discovery subsystem.
2. Fix consequence visibility, text overload, and early identity framing in that same path. Do not start a whole-app redesign.
3. Prove ordinary daily simulation can revisit that relationship or memory meaningfully, not just generate unrelated routine events. Expand one causal branch at a time.
4. Close source ownership, semantic thread identity, replay/date provenance, query completeness, and default-off validation gates where they block that experience.
5. Ship one remembered site/expedition only after players care about its people.
6. Extend one existing interpretation into contested history and recovery only after the place/people matter.
7. Reuse identity, legacy, and legendary evaluation last, if their named player value survives review.

The product lead owns player-value evidence; simulation owns outcomes; source-domain services own facts; narrative owns clarity and grounding; backend owns persistence/authorization/replay; operations owns environment proof. No one can sign another owner's missing evidence into existence.

## O. Things To Delay Or Cut

**Delay:** new legendary concepts, a general world-history dashboard, multi-generational breadth without real lineage, physical schism, new PvP discovery mechanics, fragment trading, normalized loot inventory, health/death mechanics invented for expeditions, additional culture packs, broad site-origin families, and a replacement DNA/evidence platform. Reconsider each only with an A/B use case and its producer/privacy/counterplay contract.

**Overengineered for the next milestone:** generalized hypothesis generation, a universal story orchestration language, an ontology for every possible scar/value, a second scheduler, rebuilding working domain engines, and a page for every projection table. Keep existing code if safe; do not add more infrastructure because it makes the architecture diagram complete.

**Cut from this roadmap:** affinity recipe commands, legendary unlock meters, forced daily issue resets, infinite feeds, mandatory content quotas, manufactured disaster cycles, popularity-based story ranking, identity selection at founding, AI-authored canonical motives, and any mechanism that treats a player's absence as neglect. These conflict with the product promise rather than merely needing later polish.

## P. Brutally Honest Conclusion

1. **What should be implemented first?** One small, understandable choice-and-continuation loop with a named person, a recorded relationship, and a consequence the player can explain. The current daily producer's narrow action vocabulary makes causal depth a higher priority than new historical breadth.
2. **What should be delayed?** Anything requiring the player to care about generations, institutions, or cosmology before they can remember an individual. Legendary and realm-wide expansion are conditional, not launch obligations.
3. **What is overengineered?** Interpretation, legendary, and world-history machinery is ahead of demonstrated attachment. Some of it already exists; the correct response is to use less of it in one strong experience, not build a replacement.
4. **What can be cut?** Tech-tree-like labels, abstract progress panels, collectible evidence grinds, repeated explanatory prose, unsupported gameplay schisms, and new infrastructure with no player-visible payoff.
5. **What creates the most attachment?** Recognition: a person behaves in a way that recalls a witnessed moment, while retaining agency beyond the player's wishes. More adjectives, stats, or sad backstory do not create that automatically.
6. **What creates the most retention?** A specific remembered person in a changed, unresolved situation, followed by a truthful return that honors the player's prior attention. Retention improvement remains a hypothesis until measured; no narrative system guarantees it.
7. **What is most likely to fail?** Building a rich historical backend over repetitive daily events, then asking long prose to make it emotional. A generic unresolved question, hidden DNA, or rare concept label will not rescue a consequence players cannot feel.
8. **What would an experienced game director build next?** A short playable rehearsal with two or three known people, two legitimate choices, visibly different continuations, one later recollection, and an honest end or ongoing tension. Watch players try it. If they remember the people and want to return, give that history one place to recover. If they do not, change the encounter before expanding the world.

**Funding recommendation:** authorize Phase 1 discovery/implementation and its validation only. Keep Phases 2-4 as gated options. A smaller game whose people matter is closer to a Living Chronicle than a complete historical platform that nobody remembers.

### Source And Ownership References

- [Player Psychology](../design/PLAYER_PSYCHOLOGY.md): attachment, agency, memory, ethical retention, and experience goals.
- [Story Prioritization System](../design/story-prioritization-system.md) and [implementation/closure plan](story-prioritization-implementation-plan.md): current thread model, source authority, default-off rollout, and remaining gaps. This proposal does not silently replace their runtime policy.
- [Daily Simulation Pipeline](daily-simulation-pipeline.md) and [current daily producer](../../src/wuxia/application/daily_simulation_producer.py): verified supported action path and its limits.
- [Historical Sites, Discoveries, and Expeditions](historical-sites-discoveries-and-expeditions.md): per-family predicates, production resolution, interpretation/loss/legendary/world-history boundaries. Later implemented-flow sections take precedence over older prototype-status passages for readiness; verify against owning code before enabling a family.
- [Discovery lifecycle](../../src/wuxia/domain/discoveries/lifecycle.py) and [legendary evaluator](../../src/wuxia/domain/discoveries/legendary.py): existing states, concepts, evidence limits, and non-recipe constraints.
- [AI Operating Contract](../ai/wuxia-ai-operating-contract.md): canonical authority and narration boundaries.
- [Living Chronicle Frontend Contract](frontend-living-chronicle-implementation-plan.md): founding/recap preservation, people-first progression, and existing comprehension expectations.