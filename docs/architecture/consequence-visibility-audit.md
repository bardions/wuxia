# Consequence Visibility Audit

**Sprint:** 2, Validate Player Understanding  
**Audit date:** 2026-10-19  
**Scope:** Player decision through canonical event, relationship change, memory, Chronicle, and frontend surfaces. Presentation and read-only provenance only; no gameplay rules changed.

## Finding

Before this slice, causal data existed in several independent reads, but the player had to infer the links: event detail depended on the latest event list, memories could be represented by event-context prose instead of persisted rows, relationship cards named a reason without consistently linking its source, and identity discoveries exposed event IDs outside one shared causal view. Daily Chronicles were run-scoped and could not identify the canonical events they summarized. The old detail page also repeated narrative context, persisted memories, relationship history, and Chronicle text as separate panels, obscuring which statements were canonical and which were presentation.

The implementation adds an owner-scoped exact-event consequence read, a single Cause and Effect Timeline, source-event links on existing memory / relationship / identity / decision surfaces, and exact day-run Chronicle source IDs. It never treats a missing source as proof of no consequence, and does not derive causes from prose.

## Transition Audit

| Transition | Before | Evidence / gap | Current visibility |
| --- | --- | --- | --- |
| Player decision -> canonical event | Partially visible | Immediate action response returned an event ID, but delayed lifecycle state and event read were separate. | Visible when the action response has a committed event. Pending decisions explicitly say outcome pending; completed records link to their event. |
| Canonical event -> relationship change | Partially visible | Relationship history had `relationship_event_id`, reason kind, score delta, and hook; detail relied on list projections and duplicated text. | Visible in the timeline and relationship card with before/after score, interaction reason, and exact source event link. |
| Relationship change -> memory creation | Partially visible | Memory hooks/materialized rows existed, but event-context prose could be mistaken for persisted memory. | Visible from persisted memory rows only, with canonical `source_event_id`; missing source is called unavailable. |
| Memory -> Chronicle entry | Partially visible | Daily Chronicle consumes event, memory, and relationship signals, but a run Chronicle has no single event FK. | Visible as a run/day Chronicle with explicit IDs for the same-sect, same-day canonical events selected by the Chronicle pipeline. Personal accounts link their exact `linked_event_id`. |
| Canonical event -> identity/discovery | Partially visible | Evolution records carried `event_id`; profile interpretations carried supporting/contradicting event IDs, but users had to navigate separate surfaces. | Visible from evolution cards and interpretation evidence lists; the event timeline surfaces explicitly linked discoveries and marks absent origin records as unavailable. |
| Source record -> frontend detail | Invisible for older records | Detail resolution through recent event lists failed when the event aged out of pagination; onboarding could gate the destination. | Exact owner-scoped `/events/{event_id}/consequences` read works independently of list pagination and is available during founding. Foreign-owned events are not disclosed. |

## Confusing Transitions Removed

- Removed the duplicate event-context memory panel. It could imply a prose blob was a persisted memory even when no `MemoryORM` row existed.
- Removed duplicate relationship and Chronicle panels from event detail. One timeline now owns these consequence summaries.
- Relabeled scene/tension/consequence text as **Narrative context**, distinct from canonical source and consequence rows.
- Pending delayed decisions no longer promise a completed event consequence; source links appear only when an event ID is recorded.
- Identity empty states no longer fabricate a heritage label; identity/discovery claims link to their server-provided event provenance.
- Source links no longer require the source event to appear in the latest paginated event list.

## Implemented Surface

- `GET /api/v1/events/{event_id}/consequences` verifies player ownership, starts from an exact event ID, and traverses only same-sect explicit event references. It projects relationship changes, persisted memories, event Chronicles, journals, daily Chronicles and their exact day-event IDs. Bounded reads disclose truncation.
- **Cause and Effect Timeline** shows recorded cause, relationship score/type changes and reason, persisted memories, explicit identity/discovery records, Chronicle text, personal accounts, and source event links. Missing data and failed reads remain distinct.
- Agent memory, relationship, gossip, decision confirmation, sect evolution and discovery cards link to recorded source event IDs.
- Story detail is available during founding so an otherwise valid source link does not end at an onboarding gate.
- The consequence endpoint is not service-worker cached; it remains online-only and owner-scoped.

## Remaining Gaps

- The event schema does not persist a general `caused_by_event_id`/causation edge for every event family. This view traverses known explicit context keys and relationship event IDs; it does not infer a missing edge.
- A Daily Chronicle summarizes a sect-day, not one event. The API therefore lists the exact canonical event IDs selected by the existing sect/day Chronicle query; the narrative must not be interpreted as a one-to-one consequence of each listed event.
- Some legacy events have no structured action source, no relationship-change row, or malformed/absent source IDs. The UI reports those absences and does not backfill a cause from text.
- Identity summary fields without a matching canonical discovery event remain state projections, not newly attributed transitions. No UI assertion should invent a source for them.
- The UI and database contract are verified, but whether players understand the causal distinctions has not yet been established by participant research.

## Player Understanding Validation

Run a moderated five-player comprehension test after a participant sees a real completed decision and its outcomes. Do not explain the system first.

1. Ask: “What happened after your decision?”
2. Ask: “What changed between these two characters, and what caused that change?”
3. Ask: “Which memory was recorded, and which event is it tied to?”
4. Ask: “What does this Chronicle summarize? Does it prove every listed event caused every other one?”
5. Ask the participant to open one source event from the memory, relationship, and identity/discovery surfaces.

Record unprompted causal accuracy, source-link success, unsupported assumptions, and time to find the cause. Sprint 2 comprehension gate: at least 4/5 participants explain the relationship delta and identify its source event without help; at least 4/5 distinguish the sect-day Chronicle from event-specific causation; all participants can reach the displayed source record. Any failure that arises from absent canonical provenance is a data-contract issue, not a prompt or visual-copy issue.

## Verification

- API unit and PostgreSQL consequence tests cover exact older event lookup, ownership isolation, persisted memory source IDs, linked consequences, and daily Chronicle event IDs.
- Playwright covers desktop/mobile timeline rendering, source navigation, unavailable-read state, and event access during founding.
- A green automated test proves rendering and data linkage, not player comprehension; schedule the moderated test above before claiming the Sprint 2 product goal is met.
