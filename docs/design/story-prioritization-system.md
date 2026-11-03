# Story Prioritization System

**Status:** Product/system design proposal; not implemented behavior.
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

A **story issue** is the bounded set of player-facing material selected for the current Today/return visit. It is a read model over a defined time window, not a new game turn, event, or gameplay phase. The window must match the canonical data query; do not imply that every unseen event occurred during a precise period unless timestamps support that statement.

A **story candidate** is one committed event or a cluster of events joined by an explicit canonical story-thread/root-event relationship. Do not group events because their prose sounds related. Candidate summaries and links retain their source event IDs and participant IDs.

A **member update** is a short notice tied to one or more committed events involving that person. It is not a generated biography or a statement about unrecorded thoughts.

## Four Presentation Tiers

| Tier | Purpose | Selection contract | Default capacity per issue |
| --- | --- | --- | --- |
| Main Story | Give the visit one central event, tension, or developing thread. | One candidate: the strongest eligible story, or an honest quiet/pending state when none qualifies. Preserve an ongoing thread when its canonical state is still current, unless a higher-impact committed event clearly supersedes it. | Exactly 1 slot; may be empty. |
| Secondary Stories | Show a few distinct developments that add context without competing with the lead. | Select from remaining candidates; avoid duplicating the lead's source events. Prefer distinct people, event types, and threads when their canonical evidence is comparable. | 2-5; show fewer when fewer qualify. |
| Character Updates | Give brief visibility to other active members. | Select one concise, source-linked change per person; prioritize members not already represented in the first two tiers. Keep updates factual and independently understandable. | 4-6 notices; hard cap 8. |
| Background Life | Preserve the sense that the sect continues beyond the selected stories. | All other simulation remains untouched and out of the story issue. Optionally show a compact aggregate only when computed from canonical records. | No event cards or exhaustive list. |

Capacities are product defaults for design and evaluation, not gameplay constants. Empty slots are preferable to weak, repetitive, or invented material. Figma should not add placeholder stories to fill them.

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

## Reading Experience Principles

- Newspaper influence: a clear lead story, a small set of supporting developments, and compact notices.
- Social-feed influence: timely person-linked updates and direct paths to their source, without engagement ranking or infinite scroll.
- Chronicle influence: dated records, continuity, provenance, and links into longer history.
- The Today experience is an editorially bounded issue, not a dashboard. Numbers and activity aggregates support the stories and never become the primary content.
- Each card has one concise claim, the people involved, a time marker when supported, and a path to the canonical source or person record.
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
