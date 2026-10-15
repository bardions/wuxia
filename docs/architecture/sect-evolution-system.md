# Sect Evolution System

## Purpose

Sect evolution is a long-term identity system that lets a sect become known for what the player repeatedly prioritizes. It does not ask the player to choose a mastery manually. Instead, repeated decisions build hidden affinities that eventually surface as emergent masteries.

This system works alongside sect specialization, Momentum, relationships, memories, story chains, and chronicles. Specialization describes the sect’s narrative identity. Evolution describes the sect’s accumulated behavioral pattern.

Current implementation boundary:

- sect evolution, sect specialization, and agent skill progression remain adjacent systems for now
- they can share evidence and influence one another indirectly, but the sect evolution scorer does not directly rewrite specialization state or grant agent skills
- canonical sect evolution events now feed player-facing notifications, chronicle reveal text, and read-model summaries
- player-facing notifications now keep per-player read state through acknowledgement and dismissal, while the underlying sect evolution events remain canonical and immutable
- a bounded Memory interpretation prototype derives replay-stable evidence from canonical event provenance and source-linked memory hooks in `src/wuxia/domain/sect/evidence.py`; it is a JSON projection, not a new progression or gameplay loop
- independently supported `living_legacy` and `open_knowledge` readings remain contested; the owner-scoped evolution API exposes bounded provenance and the Sect Evolution UI renders it without choosing a winner
- scheduled research can emit structured knowledge evidence only when the request assigns a sect-owned acting agent, which is persisted as the event initiator and immediately projected by the action-lifecycle worker; generic discovery and unassigned legacy research remain untagged

## Core principles

- masteries emerge from repeated decisions, not explicit class selection
- the system stays deterministic and auditable
- no choice is irreversible
- evolution biases existing systems instead of creating a new economy or combat layer
- discovery should feel earned, contextual, and readable in chronicles

## Evolution framework

Long-term sect identity is not chosen. It emerges through a propagation ladder:

- Individual
- Insight
- Mastery
- Lineage
- School
- Tradition
- Sect Identity

Masteries begin with people. The player then decides, indirectly and often imperfectly, whether those achievements become a lineage, a school, a tradition, or a lasting sect identity.

The sect repeatedly expresses preferences through ordinary play. The system watches those preferences across existing domains:

- training focus
- research focus
- expedition focus
- social focus
- elemental focus

Each focus contributes to one or more hidden affinity tracks. When a track crosses a threshold and remains supported by recent history, the sect unlocks a visible mastery.

Example mapping:

- training focus -> Sword Mastery
- research focus -> Scholar or doctrine-oriented mastery
- expedition focus -> Beast Mastery
- elemental research -> Fire Mastery
- covert conflict pressure -> Shadow Mastery

The mapping should be extensible, but the default rule is always the same: repeated behavior creates identity, not selection menus.

## Tracking model

Track sect behavior using existing event and state data rather than a separate manual toggle.

Suggested tracked signals:

- event categories and their frequency over a rolling window
- relationship patterns that support the focus, such as mentorship, challenge, or expedition trust
- memory importance tied to the repeated theme
- story-chain cadence that reinforces the same tendency
- building and policy choices that support the focus

Each track should include:

- affinity value
- recent reinforcement contribution
- decay pressure when the behavior stops
- confidence score for visible mastery unlock
- last reinforced timestamp

Current implementation note:

- the application layer now derives hidden affinity from relationship opportunity memory hooks, scheduled story-chain steps, and active agent goals through the sect evolution scoring service
- unreinforced masteries now decay deterministically during scoring, and opposed mastery families apply mild counter-pressure during later reinforcement passes

## Hidden affinity system

Hidden affinities are soft weights that accumulate from repeated actions.

Rules:

- affinities are not shown directly to players early on
- affinities increase through repeated, supported behavior
- affinities decay slowly when the behavior disappears
- multiple affinities can coexist
- the system should never hard-lock the sect into one mastery path

Suggested categories:

- martial affinities: sword, spear, body, duel
- scholarly affinities: rune, alchemy, archive, doctrine
- expedition affinities: beast, tracking, survival, terrain
- elemental affinities: fire, frost, storm, poison
- social affinities: prestige, diplomacy, command, influence

## Mastery combination system

Base masteries can combine when long-term behavior reinforces multiple compatible traditions.

Combination rules:

- combinations emerge from repeated behavior, not manual selection
- a combo requires two or more base masteries to remain above their meaningful thresholds
- the strongest combo should reflect recent dominance plus historical reinforcement
- combo identities should be weighted blends, not hard class locks
- a sect can have one dominant combo and several weaker supporting affinities

Examples:

- Sword + Fire -> Blazing Blade Sect
- Sword + Beast -> Beast Riders
- Fire + Alchemy -> Flame Forgers
- Scholar + Diplomacy -> Imperial Advisors
- Shadow + Beast -> Night Hunt Masters

Progression system:

- base mastery scores rise first
- paired scores are evaluated for synergy and stability
- combo affinity grows when both sources are repeatedly reinforced together
- combo identity becomes visible only after repeated confirmation, not a single spike
- combo strength can decay if one source stops being reinforced
- later behavior can pull a sect away from a prior composite identity, and that drift is recorded through canonical events rather than hidden only in summary state

Unlock conditions:

- each source mastery is at least strongly inclined
- the combination has been reinforced by events, memories, and story outcomes
- supporting lineages or schools exist, or the sect has enough repeated evidence to justify the blend
- the combo must not conflict with a newer, stronger identity pattern

Chronicle examples:

- "The sect’s blade drills now carry the heat of a forge, and outsiders have begun calling them a Blazing Blade sect."
- "Repeated expedition work has changed the way disciples move through the wild; the sect is increasingly known as Beast Riders."
- "Archive rituals and public negotiations now appear inseparable, and the court begins to speak of Imperial Advisors."

Sect identity evolution:

- early: two base masteries appear separately
- middle: chronicles note that the two patterns reinforce one another
- late: a composite identity name becomes established in public perception
- after late stage: the sect can still drift into a different composite if play changes

UI reveals:

- show both source masteries first
- show a "composite identity emerging" state before naming the combo
- present a short reason trail such as repeated training, research, or expedition patterns
- never present combo identities as manual class choices

Alpha implementation version:

- track two-mastery pairs only at first
- support a small curated list of combo identities
- use deterministic thresholds and decay
- reveal the combo only in chronicles and sect summary UI

Long-term expansion strategy:

- allow three-part blends only if the project later needs them
- add rival-sect recognition of composite identities
- let schools and lineages specialize into combo identities over time
- expose combo drift as a visible historical trend rather than a build tree

## Threshold system

Thresholds should create visible discovery without forcing permanence.

Recommended stages:

1. latent affinity
2. rising pattern
3. strong inclination
4. discovery moment
5. established mastery

At each stage, the system should check:

- recent frequency of supporting decisions
- whether the pattern is diverse enough to be believable
- whether the mastery has been reinforced by memories or chronicles
- whether opposing behaviors have reduced confidence

The unlock should be deterministic from the same inputs, even if the UI presents the reveal as a discovery moment.

## Discovery moment examples

- After a month of repeated sword-focused training, a disciple’s technique report reveals that the sect’s drills have quietly become blade-centric, and Sword Mastery is named in the chronicle.
- After sustained archive work, repeated doctrine study, and research-led decisions, a chronicle notes that the sect's scholars now preserve a recognizable doctrinal school.
- After a sequence of expeditions, tracking wins, and beast-related memory hooks, a report frames the sect as unusually adept at reading wild terrain, unlocking Beast Mastery.
- After repeated elemental experiments and fire-linked event outcomes, a chronicle describes the sect’s halls as heat-hardened and bright with ignition motifs, revealing Fire Mastery.

## Chronicle integration

Chronicles should not announce a mastery too early. They should gradually frame the pattern before naming it.

Recommended chronicle layers:

- early: repeated imagery and subtle wording shifts
- middle: recurring descriptors that hint at an emerging pattern
- discovery: a clear sentence that names the mastery
- after discovery: chronicles treat the mastery as an established sect trait

Current implementation note:

- the chronicle pipeline now consumes the persisted sect identity summary and appends deterministic reveal text based on the current stage
- strong composite identities are described as forming before they are publicly named
- discovered and established composite identities are named directly in chronicle and journal output
- when a canonical sect evolution `discovery` event exists in the selected event stream, the chronicle now uses that event as the primary reveal anchor
- canonical mastery-path events such as school or tradition deepening should remain visible in narrative output rather than collapsing into generic mastery language

Chronicles must remain fact-grounded. They may explain the pattern, but they must not invent hidden causes or imply the mastery was chosen manually.

## History interpretation boundary

The first interpretation concept is `memory`, evaluated from a bounded evidence ledger persisted in the existing `evolution_identity_summary` JSON. Evidence may come only from canonical event IDs/types, allowlisted structured event tags, participant IDs/roles, and memory hooks tied to the same source event. Chronicle prose, free-form context text, and model output are never evidence.

The projection retains support and contradiction event IDs. When multiple interpretations have independent support, the result is `contested` and has no selected winner. It does not create schisms, alter gameplay, or replace canonical event history. Existing rows without ledger fields remain valid; no migration is required for this projection.

The full discovery catalog, historical backfill, lost-discovery/rediscovery rules, UI evidence trail, and deterministic PvE/PvP consequences are future work. Extend the interpretation model only after counterfactual histories with equalized final capability totals and replay/serialization behavior are covered by tests.

## UI presentation

The UI should present sect evolution as a discovery path, not a build planner.

Recommended presentation rules:

- show broad identity categories before naming exact mastery
- use "emerging" and "established" states instead of class selection
- surface a short reason trail such as repeated training, research, or expeditions
- allow the player to see how recent behavior is shaping the sect
- never present the system as an irreversible class lock
- prefer recent canonical discovery events as the UI reason trail when one exists
- expose prior stage and drift markers in identity-event history so the UI can distinguish discovery, consolidation, and regression
- project a short player-facing identity trend summary so clients can render "emerging", "revealed", or "drifting" without replaying the event history themselves
- project a player-facing notification or inbox surface from canonical identity events so major sect changes are visible even outside the detailed history views

Suggested UI copy:

- "Your sect has developed a strong martial pattern."
- "Repeated research has begun to reveal a rune-oriented identity."
- "The sect’s expeditions now consistently favor beast-country methods."
- "Fire-aligned practices have become part of the sect’s recurring style."

## Daily Decision Pressure

Every meaningful daily decision should influence future sect evolution.

Examples:

- fund Sword Hall
- fund Beast Pavilion
- support research
- assign mentor
- promote disciple
- promote elder
- investigate conflict
- mediate rivalry
- share knowledge
- restrict knowledge

These decisions matter because the player cannot fully satisfy every faction. Tension between traditions should be a story generator, not a balance accident.

## Progression examples

### Sword Mastery

Repeated training halls, sparring, and duel outcomes steadily push the sect toward precise blade work. Over time, chronicles start using sword imagery by default, and combat-focused events gain sharper framing.

### Rune Mastery

Research-led decisions, archive events, and formation studies create a sect known for structured knowledge. Chronicle language shifts toward seals, diagrams, and inscriptions.

### Beast Mastery

Expeditions, survival events, and field tracking create a sect that reads wild environments well. The mastery appears as a natural consequence of repeated exploration, not a separate wilderness class.

### Fire Mastery

Repeated elemental research and fire-linked outcomes create a sect identity associated with heat, ignition, and decisive escalation.

## Balancing recommendations

- keep thresholds high enough that discovery feels earned
- allow decay so players can pivot without punishment
- make mixed paths viable so sects are not trapped
- keep the visible reward mostly narrative and tactical, not a new resource loop
- ensure no mastery completely invalidates another playstyle
- favor soft advantages over hard exclusivity
- use historical evidence rather than one-off spikes for unlocks

## Expansion roadmap

Potential future layers:

- more mastery families tied to specialized event clusters
- sect lineage effects that preserve a history of prior masteries
- mastery-aware rituals, chronicles, and ceremonial titles
- UI previews that show likely emerging identities
- compatibility with future player-to-player sect identity pressure

Implementation rollout:

- [Sect Evolution Rollout Plan](sect-evolution-rollout-plan.md)
- [Sect Evolution Implementation Tickets](sect-evolution-implementation-tickets.md)

## Success criteria

The system is successful when:

- players can feel a mastery emerge before it is named
- the same playstyle repeatedly leaves a visible sect identity trace
- masteries can be changed through new behavior over time
- the system remains deterministic, reversible in practice, and non-selectable at the start
- chronicles and UI make the identity readable without becoming a class picker

## Summary

Sect evolution is a long-term behavior-memory system that converts repeated priorities into emergent masteries. It complements sect specialization by explaining what the sect repeatedly does, while specialization explains what the sect fundamentally feels like.