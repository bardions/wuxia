# Story Prioritization System

**Status:** Product/system design contract; initial relationship-tension implementation in progress.
**Purpose:** Make a large sect feel active by presenting a small, meaningful story issue instead of a complete event feed. This system selects what to surface; it never changes what the simulation does.

## Product Promise

The player should understand the most important thing happening, see a few developments around it, notice that other people are living their lives, and leave with more history available to discover later. The interface should feel like a concise chronicle with the immediacy of a social feed, not a database or management dashboard.

The player should be able to answer:

- What is the central situation?
- What else changed that may matter?
- Which people had a notable update?
- Is the rest of the sect still active?

## Non-Negotiable Boundaries

- Simulation continues to create canonical state independently of what the player sees.
- Prioritization is a deterministic, read-only presentation decision. It does not create, delay, suppress, resolve, or reorder simulation events.
- Only committed canonical events and structured participant, memory, relationship, and story-thread links may support a story claim.
- AI may render prose from selected committed facts. It must not choose stories, invent causes, infer hidden activity, or decide which conflict matters.
- Omitted stories remain simulated. They are not deleted, marked as unimportant by the game, or turned into a hidden queue that later forces them onto the player.
- A quiet period is valid. Do not manufacture a main story to fill a slot.
- No popularity, engagement, click-through, or social reaction score affects story selection.

## Story Issue Model

A **Story Thread** is a persistent, unresolved human situation grounded in canonical events and explicit person/relationship links. It can span simulation dates and advance multiple times in one session. It is not a quest, ticket, task, or new gameplay phase.

A **Story Issue snapshot** is the bounded Today presentation selected from current eligible Story Threads and person-linked updates. Its `as_of_simulation_date` is the latest canonically committed simulation date, but the date is a snapshot/aging anchor, not a filter that delays event-driven changes or resets persistent threads. One thread keeps its stable identity as its events and state evolve.

A **story candidate** is one committed event or a cluster of events joined by an explicit canonical story-thread/root-event relationship. Do not group events because their prose sounds related. Candidate summaries and links retain their source event IDs and participant IDs.

A **member update** is a short notice tied to one or more committed events involving that person. It is not a generated biography or a statement about unrecorded thoughts.

## Recommended Issue Lifecycle

Use the latest canonically committed `DailySimulationRun.simulation_date` as the snapshot and dormancy clock. A run counts as canonically committed when its deterministic state has committed (`committed_at` is set), even if Chronicle prose is still pending. Story selection must not wait for the narrator. The snapshot also refreshes after each linked canonical event, so several choices and consequences can advance a thread on the same simulation date.

Do not use a UTC calendar day: it divides one simulated history according to timezone rather than world state. Do not use a rolling 24-hour window: it moves while the player is away, can make continuity appear and disappear, and suggests a real-world wait. A simulation-date anchor is replayable and asynchronous, while the independent thread lifecycle preserves ongoing situations across dates.

### Thread Record

The read model should contain, at minimum:

- Stable `thread_id` and owning `sect_id`.
- Lifecycle status and policy/schema version.
- Root/opening event ID, linked canonical event IDs with their transition roles, and the latest advancing event ID.
- Involved participant IDs, derived only from source event participants.
- An optional unresolved question or consequence reference, copied only from an explicit canonical structured field.
- Opened, last-advanced, and last-evaluated simulation dates.
- Optional resolved event ID or superseding thread ID, each backed by a canonical event link.

These are projection facts, not a new gameplay resource or event. A producer may declare an issue transition in structured event context, for example `story_issue: {thread_id, transition, question, supersedes_thread_id}`. Validate the declaration and link it to the same-sect committed source event. Do not derive a thread identity, transition, cause, or question from narrative prose, event severity alone, participant proximity, or scheduled story-chain rows. Missing declarations mean no issue transition.

### Lifecycle

| State | Meaning and transition |
| --- | --- |
| `OPEN` | A committed source event explicitly opens an eligible human situation with at least one affected person and an unresolved consequence or question. |
| `ACTIVE` | A later committed event explicitly references the same thread and materially advances it. |
| `ESCALATING` | A linked canonical event explicitly declares escalation; do not infer escalation from prose or a high severity number alone. |
| `DORMANT` | Still unresolved, but no meaningful linked event has advanced it for the configured number of completed simulation dates. Recommend a default of 3 simulation dates, configurable without real-world timers. A later linked event reactivates it. |
| `RESOLVED` | Only a committed canonical resolution event explicitly linked to this thread can resolve it. |
| `SUPERSEDED` | Only a committed canonical event that explicitly links the replacement thread can supersede it. Ranking a different story higher is not sufficient. |

Main Story selection considers only `OPEN`, `ACTIVE`, and `ESCALATING` threads. Dormant, resolved, and superseded threads remain in history, not in an accumulating Today backlog. A new linked event can reactivate a dormant thread; a new unresolved situation receives a new stable ID.

### Eligibility And Ranking

A Main Story candidate requires a committed canonical source event, at least one identifiable participant, and an explicitly supported unresolved consequence or question. It is not eligible just because it is recent, severe, or narratively dramatic. Rank eligible threads lexicographically by:

1. Human stakes.
2. Consequence visibility.
3. Relationship impact.
4. Continuity with explicitly linked existing threads.
5. Novelty.
6. Recency.
7. Canonical event ID as a deterministic tie-breaker.

Use explicit typed source facts for these comparisons, with a versioned policy. Keep internal values out of the player UI. If no candidate meets eligibility, Main Story is honestly absent; do not manufacture one.

## Ongoing-Situation Presentation

The Today snapshot may present one eligible Main Story, up to five distinct supporting stories, and up to eight person-linked updates. Preserve source event IDs, participant IDs, supported questions/consequences, and returned person/event destinations. A thread is shown as a situation and its latest evidenced change, not as a sequence of required steps. The visual arrangement and styling belong to Figma; this contract defines only content and trust behavior.

Do not use quest-log language, checkboxes, completion percentages, due dates, or player-assigned tasks. Do not accumulate missed issues. Quiet means no eligible thread was returned, not that no one in the sect did anything. Keep resolved and superseded threads accessible through their canonical history rather than resurfacing them as unfinished work.

### Examples

**Mei, Li Shen, and Ren:** A committed event explicitly opens a thread, identifies the affected participants, and carries a supported unresolved question or consequence. A later event can advance or escalate that same `thread_id`, including several times during one session. The issue stays continuous across simulation dates. Do not invent private motives or assert that a disagreement is resolved until a linked canonical resolution event says so.

**Historical site, expedition, and discovery:** Selecting a site or submitting an expedition does not create an issue or imply a result. A thread may open only from a successfully materialized canonical expedition outcome with its persisted initiator/participants and linked discovery facts, when those facts explicitly establish an unresolved question affecting a person. Pending submissions, site profiles, artifacts not returned by the outcome, and Chronicle prose are not evidence. Expeditions consume existing sites; they do not create them.

This model creates retention through continuity: the player returns to a person and an evolving situation they remember, not to a refreshed daily task list. Same-session canonical events advance the projection immediately; no real-world day boundary or scheduled story-chain beat is required. Story-chain rows may offer later events, but pending rows never establish issue state or outcome.

## Four Presentation Tiers

| Tier | Purpose | Selection contract | Default capacity per issue |
| --- | --- | --- | --- |
| Main Story | Give the visit one central event, tension, or developing thread. | One candidate: the strongest eligible story, or an honest quiet/pending state when none qualifies. Preserve an ongoing thread when its canonical state is still current, unless a higher-impact committed event clearly supersedes it. | Exactly 1 slot; may be empty. |
| Secondary Stories | Show a few distinct developments that add context without competing with the lead. | Select from remaining candidates; avoid duplicating the lead's source events. Prefer distinct people, event types, and threads when their canonical evidence is comparable. | 2-5; show fewer when fewer qualify. |
| Character Updates | Give brief visibility to other active members. | Select one concise, source-linked change per person; prioritize members not already represented in the first two tiers. Keep updates factual and independently understandable. | 4-6 notices; hard cap 8. |
| Background Life | Preserve the sense that the sect continues beyond the selected stories. | All other simulation remains untouched and out of the story issue. Optionally show a compact aggregate only when computed from canonical records. | No event cards or exhaustive list. |

Capacities are product defaults for design and evaluation, not gameplay constants. The actual contract is zero to five secondary stories and zero to eight character updates; the usual design target is 2-5 secondary stories and 4-6 updates when enough candidates qualify. Empty slots are preferable to weak, repetitive, or invented material. Figma should not add placeholder stories to fill them.

## Figma Design Context

This system defines the post-founding Today experience in the existing `/` route; it does not replace Arrival, founding responses, or the six-response recap. The initial implementation supports relationship-tension threads from the existing story-chain producer. Keep unsupported source families visibly distinct from implemented behavior in Figma frames.

The content hierarchy is an optional lead, a short supporting set, and brief person-linked notices. This document sets content, evidence, and scale constraints only; Figma AI chooses the layout and visual treatment. Do not infer styling from the terms "story issue," "lead," or "chronicle," and do not turn the experience into an exhaustive roster or event listing.

Each displayed story or update should make its supported claim understandable, identify the involved person or people when returned, show an occurred-at marker only when available, and provide a direct route to the returned source event or person record. Agents are people, not interchangeable cast slots. Relationships and Memories can support a claim only through explicit canonical links; they must not be inferred from names, proximity, roster order, Chronicle prose, or one another. Events remain canonical even when omitted from this issue.

Label the snapshot with the latest committed simulation date when returned. Do not present it as a UTC day, rolling 24-hour feed, "since your last visit," or backlog. Event-linked thread changes may occur multiple times within one session and must not wait for a new simulation date. Do not show ranking scores, hidden candidate counts, simulated activity totals, or placeholder cards. Background Life remains unlisted; an aggregate is absent unless its canonical bounded source is established.

Prototype these distinct content states using sanitized synthetic records, clearly labeled as prototype-only:

- Populated: optional Main Story, up to five non-duplicating Secondary Stories, and up to eight one-per-person Character Updates.
- Quiet: successful query with no eligible stories; show a calm truthful state, not an empty slot presented as a story.
- Partial: show only claims whose source facts are present; missing evidence does not become explanatory copy.
- Unavailable or stale: distinguish a failed read from a successful quiet issue and provide retry where supported.
- Sparse and large rosters: keep the same bounded structure for 5, 50, and 500 members; show fewer items rather than stretching the page or rendering the roster.

Do not prototype selection, dismiss, reaction, or gameplay actions for stories. Event/person navigation is read-only. Story membership and ordering are deterministic presentation policy; AI prose, when separately available, may render selected facts but cannot select, group, suppress, or explain them.

## Deterministic Selection Policy

### Candidate preparation

1. Read only committed events and structured evidence within the issue's supported data window.
2. Join events only through explicit root-event, story-thread, or other canonical linkage.
3. Deduplicate by canonical event ID and by story cluster. One event cannot appear as the main story, a secondary story, and a member notice in the same issue.
4. Build candidate facts from event type, severity, occurred-at time, participants, supported relationship transitions, linked memories, and explicit thread continuity. Missing fields remain missing.

### Ranking signals

Use a versioned, deterministic presentation policy with these signals, in order of product importance:

1. **Consequence:** canonical severity and material state change.
2. **Human stakes:** recorded relationship transition or event-linked memory importance/emotional weight.
3. **Continuity:** explicit connection to an unresolved or recently active canonical story thread.
4. **Novelty:** a new supported development, rather than a duplicate retelling of a surfaced event.
5. **Recency:** occurred-at time, used only to break ties or distinguish otherwise comparable candidates.

Use stable final tie-breakers such as occurred-at time and canonical event ID. Participant count may help represent scope but must have diminishing influence; a large cast must not automatically outrank a consequential one-person event.

The existing Chronicle pipeline score ranks facts for a bounded prose-generation call. It is not automatically the UI's story score or a story visibility contract. Reuse its structured inputs where appropriate, but define and test presentation ranking independently. Never show internal scores to players.

### Tier assignment and diversity

1. Rank eligible story candidates once, then choose the Main Story only if it meets the configured evidence/importance rule. Otherwise show a factual quiet or unavailable state.
2. Select up to five Secondary Stories from candidates not already represented by the main story. Prefer breadth across people and threads without displacing a clearly higher-consequence event merely to satisfy diversity.
3. Select up to six Character Updates from remaining person-linked events, at most one update per person. Do not repeat people already prominent in the story tiers unless a separate, materially new event justifies it.
4. If there are more eligible members than update slots, use a deterministic rotation based on last-surfaced issue and stable person ID. High-severity events may override rotation. A person should not disappear indefinitely solely because they are less central to the sect's recent high-impact events.
5. Do not accumulate missed stories as a backlog. Older events may appear through their canonical Archive, Chronicle, or person-history surfaces, but do not keep promoting stale events as new.

The exact weights, evidence thresholds, time window, cooldown, and rotation state require calibration against real event samples before implementation. Keep them versioned and presentation-only.

## Making the Sect Feel Alive

The issue shows a representative set of meaningful stories, not a census of every action. Character Updates introduce a few people outside the main cast. Background Life may add one unobtrusive aggregate such as "N other members had recorded activity" only when that count is returned or deterministically computed from in-scope canonical records.

Do not infer that a member was active from their existence, offline duration, resource values, or generated prose. Do not claim that unseen members had a quiet day if the relevant simulation data was not queried. When no trustworthy aggregate exists, omit it; the bounded stories and stable cast continuity should carry the sense of a larger living sect.

## Scale: Five to Five Hundred Members

The displayed structure and hard caps do not grow with roster size. Candidate retrieval and ranking operate over the bounded issue window and canonical links; implementation should avoid loading or rendering every lifetime event or every member story on Today. A larger roster adds eligible candidates, not more panels, columns, charts, or mandatory scrolling.

| Roster size | Expected behavior |
| --- | --- |
| 5 members | Surface the strongest stories; fewer distinct updates are normal. Never pad the issue with repeated events. |
| 50 members | Keep the same tier limits; use person/thread diversity to avoid repeatedly featuring the same small cast when evidence is comparable. |
| 500 members | Keep the same tier limits; use indexed/bounded candidate reads and deterministic update rotation. Do not render a 500-member roster or 500-story feed on Today. |

## Content Principles

- The optional Main Story, supporting developments, and person-linked updates should be distinguishable by their content role; Figma AI determines how to express that distinction visually.
- Person-linked updates should provide a direct path to their source, without engagement ranking or an exhaustive feed.
- Preserve dates, continuity, provenance, and links into longer history when those facts are returned.
- Keep the issue bounded; numbers and activity aggregates support the stories and never become the primary content.
- Each surfaced claim identifies involved people, a time marker when supported, and a path to the canonical source or person record.
- Do not use suspense copy to imply an unrecorded future outcome. Unresolved means unresolved.

## Empty, Failure, and Trust States

- No eligible event: show a calm, factual quiet state; do not invent a conflict or imply simulation failure.
- Main story available, secondary stories absent: show the lead without empty section placeholders.
- Sparse member activity: show only eligible notices; do not repeat people to fill the cap.
- Read failure: distinguish unavailable/stale data from a successful quiet issue.
- Partial data: show only claims whose source facts loaded; label missing supporting data rather than completing it.
- Prototype-only state: annotate simulated transitions; never display them as persisted history.

## Measurement and Calibration

Evaluate the presentation layer without changing simulation outcomes. Use sanitized replay fixtures and inspect:

- story/participant duplication across tiers;
- share of issues with a supported Main Story versus honest quiet state;
- repeated exposure of the same people and threads across consecutive issues;
- representation of distinct active members as roster size grows;
- source-link completeness and factual claim traceability;
- output count and time to render for 5, 50, and 500-member fixtures.

Do not optimize for clicks or reading time at the cost of factual importance or participant fairness. Any ranking change must be deterministic and replay-stable for the same canonical inputs and policy version.

## Acceptance Criteria

- One Main Story slot, at most five Secondary Stories, and at most eight Character Updates; no filler content.
- All surfaced claims trace to committed event/state IDs and links.
- No candidate is duplicated across tiers unless the UI clearly presents one source with separate, non-duplicated context.
- Identical records and policy version produce identical tier membership and ordering.
- Same-time ties resolve deterministically.
- Simulated background life remains unchanged when an event is not surfaced.
- Five-, fifty-, and five-hundred-member fixtures preserve the same bounded presentation shape.
- No visible scores, resource leaderboard, infinite story feed, or all-members dashboard is introduced.

## Existing System Boundary

The current [`chronicle-generation-pipeline.md`](../architecture/chronicle-generation-pipeline.md) ranks and budget-fits event facts for daily Chronicle prose, then selects a bounded set of agent journal entries. Those caps serve generation cost and prose context; they do not implement this four-tier player-facing story issue. Any production implementation needs a separate, read-only presentation contract and focused replay/fairness tests. The [AI Operating Contract](../ai/wuxia-ai-operating-contract.md) remains authoritative: simulation creates truth; AI creates meaning.

## Implementation Plan

The staged code plan is in the [Story Prioritization Implementation Plan](../architecture/story-prioritization-implementation-plan.md). It starts with contract/fixture agreement, then a pure deterministic selector, a bounded owner-scoped read, Today integration, and staged calibration. It preserves the founding flow and the existing Chronicle generation pipeline.

The proposed [Living Chronicle Next Evolution Plan](../architecture/living-chronicle-next-evolution-implementation-plan.md) places this work within an attachment-first roadmap for human consequences, historical sites, expeditions, interpretation, loss, and legacy. Its later phases are gated proposals, not evidence that additional producers or player flows are implemented; it does not silently replace this document's runtime contract.

## Implementation Status

The relationship source is a committed event that produces an existing deterministic story chain from a negative relationship opportunity. Its episode `thread_id` is deterministically derived from the owning sect, explicit participant pair, and opening event ID. Later committed relationship events for that pair advance or reactivate its active/dormant episode; after explicit resolution or supersession, a later root event opens a new episode. Root and materialized chain events remain source-linked; pending scheduled rows do not alter thread state.

A second source opens a discovery issue only from a successfully materialized expedition resolution with non-empty acquired artifacts, persisted initiator/participant roles, and the producer's structured unresolved question. Pending submissions, failed outcomes, artifact-free outcomes, generic discoveries, site origin events, and Chronicle prose do not open discovery issues. The API reads the indexed projection and does not reconstruct threads from lifetime event history.

Other source families, including historical-site origins and generic discovery events, are not wired to Story Threads. The internal owner-validated `StoryIssueOutcomeService` now records explicit relationship resolution/absorption outcomes, canonical citations, and projection transitions atomically; it does not infer reconciliation from scores or expose a player "resolve story" control. Transitions must match versioned source-event declarations. Both API access and the Today presentation default off until explicitly enabled for validation; see implementation-plan Section 10 for rollout and rollback. Staging acceptance and broader discovery question/closure predicates remain unverified.
