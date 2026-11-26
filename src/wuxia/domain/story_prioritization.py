from __future__ import annotations

import hashlib
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from enum import StrEnum

POLICY_VERSION = "story-issue-v1"
MAX_CANDIDATES = 500
MAX_SECONDARY_STORIES = 5
MAX_CHARACTER_UPDATES = 8
MAIN_STORY_STATUSES = frozenset(
    {"open", "active", "escalating"}
)


class StoryThreadStatus(StrEnum):
    OPEN = "open"
    ACTIVE = "active"
    ESCALATING = "escalating"
    DORMANT = "dormant"
    RESOLVED = "resolved"
    SUPERSEDED = "superseded"


class StoryThreadTransition(StrEnum):
    OPEN = "open"
    ADVANCE = "advance"
    ESCALATE = "escalate"
    RESOLVE = "resolve"
    SUPERSEDE = "supersede"


@dataclass(frozen=True)
class CanonicalThreadEvent:
    event_id: uuid.UUID
    sect_id: uuid.UUID
    thread_id: uuid.UUID
    simulation_date: date
    transition: StoryThreadTransition
    participant_ids: tuple[uuid.UUID, ...] = ()
    unresolved_question: str | None = None
    unresolved_consequence_event_id: uuid.UUID | None = None
    supersedes_thread_id: uuid.UUID | None = None
    committed: bool = True


@dataclass(frozen=True)
class StoryThread:
    thread_id: uuid.UUID
    sect_id: uuid.UUID
    status: StoryThreadStatus
    root_event_id: uuid.UUID
    source_event_ids: tuple[uuid.UUID, ...]
    participant_ids: tuple[uuid.UUID, ...]
    unresolved_question: str | None
    unresolved_consequence_event_id: uuid.UUID | None
    opened_simulation_date: date
    last_advanced_simulation_date: date
    superseded_by_thread_id: uuid.UUID | None = None


@dataclass(frozen=True)
class StoryIssueCandidate:
    thread: StoryThread
    human_stakes: int
    consequence_visibility: int
    relationship_impact: int
    continuity: int
    novelty: int
    latest_event_id: uuid.UUID
    latest_event_at: datetime


@dataclass(frozen=True)
class StoryCharacterUpdate:
    agent_id: uuid.UUID
    source_event_id: uuid.UUID
    occurred_at: datetime
    priority: int = 0
    committed: bool = True


@dataclass(frozen=True)
class StoryIssueSelection:
    snapshot_id: uuid.UUID
    as_of_simulation_date: date | None
    policy_version: str
    main_story: StoryIssueCandidate | None
    secondary_stories: tuple[StoryIssueCandidate, ...]
    character_updates: tuple[StoryCharacterUpdate, ...]


def apply_thread_event(
    thread: StoryThread | None,
    event: CanonicalThreadEvent,
) -> StoryThread:
    if not event.committed:
        raise ValueError("Story threads can only advance from committed canonical events.")
    if event.transition == StoryThreadTransition.OPEN:
        if thread is not None:
            if thread.thread_id == event.thread_id and event.event_id in thread.source_event_ids:
                return thread
            raise ValueError("An opening event cannot replace an existing Story Thread.")
        if not event.participant_ids:
            raise ValueError("An opening Story Thread requires an affected participant.")
        if not event.unresolved_question and event.unresolved_consequence_event_id is None:
            raise ValueError(
                "An opening Story Thread requires an unresolved question or consequence."
            )
        if (
            event.unresolved_consequence_event_id is not None
            and event.unresolved_consequence_event_id != event.event_id
        ):
            raise ValueError("An opening consequence must reference its canonical source event.")
        return StoryThread(
            thread_id=event.thread_id,
            sect_id=event.sect_id,
            status=StoryThreadStatus.OPEN,
            root_event_id=event.event_id,
            source_event_ids=(event.event_id,),
            participant_ids=tuple(sorted(set(event.participant_ids), key=str)),
            unresolved_question=event.unresolved_question,
            unresolved_consequence_event_id=event.unresolved_consequence_event_id,
            opened_simulation_date=event.simulation_date,
            last_advanced_simulation_date=event.simulation_date,
        )

    if thread is None:
        raise ValueError("A Story Thread transition requires an existing thread.")
    if thread.thread_id != event.thread_id or thread.sect_id != event.sect_id:
        raise ValueError("A Story Thread transition must match its sect and thread IDs.")
    if event.event_id in thread.source_event_ids:
        return thread
    if event.simulation_date < thread.last_advanced_simulation_date:
        raise ValueError("A Story Thread cannot advance to an earlier simulation date.")
    if thread.status in {StoryThreadStatus.RESOLVED, StoryThreadStatus.SUPERSEDED}:
        raise ValueError("Resolved or superseded Story Threads cannot be advanced.")

    if event.transition == StoryThreadTransition.ADVANCE:
        status = StoryThreadStatus.ACTIVE
    elif event.transition == StoryThreadTransition.ESCALATE:
        status = StoryThreadStatus.ESCALATING
    elif event.transition == StoryThreadTransition.RESOLVE:
        status = StoryThreadStatus.RESOLVED
    elif event.transition == StoryThreadTransition.SUPERSEDE:
        if event.supersedes_thread_id is None or event.supersedes_thread_id == event.thread_id:
            raise ValueError(
                "Superseding a Story Thread requires a different replacement thread ID."
            )
        status = StoryThreadStatus.SUPERSEDED
    else:
        raise ValueError("Unsupported Story Thread transition.")

    return StoryThread(
        thread_id=thread.thread_id,
        sect_id=thread.sect_id,
        status=status,
        root_event_id=thread.root_event_id,
        source_event_ids=(*thread.source_event_ids, event.event_id),
        participant_ids=tuple(sorted(set(thread.participant_ids + event.participant_ids), key=str)),
        unresolved_question=(event.unresolved_question or thread.unresolved_question),
        unresolved_consequence_event_id=(
            event.unresolved_consequence_event_id or thread.unresolved_consequence_event_id
        ),
        opened_simulation_date=thread.opened_simulation_date,
        last_advanced_simulation_date=event.simulation_date,
        superseded_by_thread_id=(
            event.supersedes_thread_id
            if status == StoryThreadStatus.SUPERSEDED
            else thread.superseded_by_thread_id
        ),
    )


def mark_dormant(
    thread: StoryThread,
    *,
    completed_simulation_dates_since: int,
    dormant_after_simulation_days: int = 3,
) -> StoryThread:
    if dormant_after_simulation_days < 1:
        raise ValueError("Dormancy must use at least one completed simulation date.")
    if completed_simulation_dates_since < 0:
        raise ValueError("Completed simulation date count cannot be negative.")
    if thread.status not in {
        StoryThreadStatus.OPEN,
        StoryThreadStatus.ACTIVE,
        StoryThreadStatus.ESCALATING,
    }:
        return thread
    if completed_simulation_dates_since < dormant_after_simulation_days:
        return thread
    return StoryThread(
        thread_id=thread.thread_id,
        sect_id=thread.sect_id,
        status=StoryThreadStatus.DORMANT,
        root_event_id=thread.root_event_id,
        source_event_ids=thread.source_event_ids,
        participant_ids=thread.participant_ids,
        unresolved_question=thread.unresolved_question,
        unresolved_consequence_event_id=thread.unresolved_consequence_event_id,
        opened_simulation_date=thread.opened_simulation_date,
        last_advanced_simulation_date=thread.last_advanced_simulation_date,
        superseded_by_thread_id=thread.superseded_by_thread_id,
    )


def select_story_issue(
    *,
    sect_id: uuid.UUID,
    as_of_simulation_date: date | None,
    candidates: Sequence[StoryIssueCandidate],
    character_updates: Sequence[StoryCharacterUpdate] = (),
    policy_version: str = POLICY_VERSION,
) -> StoryIssueSelection:
    if len(candidates) > MAX_CANDIDATES or len(character_updates) > MAX_CANDIDATES:
        raise ValueError(f"Story prioritization is bounded to {MAX_CANDIDATES} candidates.")

    eligible = [
        candidate
        for candidate in candidates
        if _is_eligible(candidate, sect_id=sect_id)
    ]
    eligible.sort(key=_candidate_order)
    eligible = _deduplicate_threads_and_events(eligible)

    main_story = eligible[0] if eligible else None
    selected_stories: list[StoryIssueCandidate] = []
    used_event_ids = set(main_story.thread.source_event_ids) if main_story else set()
    represented_agents = set(main_story.thread.participant_ids) if main_story else set()

    remaining = [candidate for candidate in eligible[1:] if main_story is not None]
    for prefer_new_people in (True, False):
        for candidate in remaining:
            if len(selected_stories) >= MAX_SECONDARY_STORIES:
                break
            source_ids = set(candidate.thread.source_event_ids)
            if source_ids & used_event_ids:
                continue
            has_new_people = bool(set(candidate.thread.participant_ids) - represented_agents)
            if prefer_new_people and not has_new_people:
                continue
            if not prefer_new_people and has_new_people:
                continue
            selected_stories.append(candidate)
            used_event_ids.update(source_ids)
            represented_agents.update(candidate.thread.participant_ids)

    eligible_updates = [
        update
        for update in character_updates
        if update.committed
        and update.agent_id not in represented_agents
        and update.source_event_id not in used_event_ids
    ]
    eligible_updates.sort(
        key=lambda update: (
            -update.priority,
            _rotation_key(as_of_simulation_date, update.agent_id),
            update.source_event_id.hex,
        )
    )
    updates_by_agent: dict[uuid.UUID, StoryCharacterUpdate] = {}
    for update in eligible_updates:
        updates_by_agent.setdefault(update.agent_id, update)
    selected_updates = tuple(list(updates_by_agent.values())[:MAX_CHARACTER_UPDATES])

    snapshot_date_key = (
        as_of_simulation_date.isoformat() if as_of_simulation_date is not None else "unanchored"
    )
    snapshot_id = uuid.uuid5(
        uuid.NAMESPACE_URL,
        f"wuxia-story-issue:{sect_id}:{snapshot_date_key}:{policy_version}",
    )
    return StoryIssueSelection(
        snapshot_id=snapshot_id,
        as_of_simulation_date=as_of_simulation_date,
        policy_version=policy_version,
        main_story=main_story,
        secondary_stories=tuple(selected_stories),
        character_updates=selected_updates,
    )


def relationship_tension_thread_id(
    *,
    sect_id: uuid.UUID,
    participant_ids: Sequence[uuid.UUID],
    opening_event_id: uuid.UUID,
) -> uuid.UUID:
    pair = sorted(set(participant_ids), key=str)
    if len(pair) != 2:
        raise ValueError("Relationship tension threads require exactly two distinct people.")
    return uuid.uuid5(
        uuid.NAMESPACE_URL,
        f"wuxia-relationship-tension-v1:{sect_id}:{pair[0]}:{pair[1]}:{opening_event_id}",
    )


def canonical_source_thread_id(
    *,
    sect_id: uuid.UUID,
    opening_event_id: uuid.UUID,
    source_family: str,
) -> uuid.UUID:
    normalized_family = source_family.strip().lower()
    if not normalized_family:
        raise ValueError("Story Thread source family must be explicit.")
    return uuid.uuid5(
        uuid.NAMESPACE_URL,
        f"wuxia-story-thread-v1:{normalized_family}:{sect_id}:{opening_event_id}",
    )


def _is_eligible(candidate: StoryIssueCandidate, *, sect_id: uuid.UUID) -> bool:
    thread = candidate.thread
    return (
        thread.sect_id == sect_id
        and thread.status.value in MAIN_STORY_STATUSES
        and bool(thread.source_event_ids)
        and bool(thread.participant_ids)
        and bool(thread.unresolved_question or thread.unresolved_consequence_event_id)
        and candidate.latest_event_id in thread.source_event_ids
    )


def _candidate_order(candidate: StoryIssueCandidate) -> tuple[object, ...]:
    thread = candidate.thread
    timestamp = candidate.latest_event_at
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=UTC)
    else:
        timestamp = timestamp.astimezone(UTC)
    return (
        -candidate.human_stakes,
        -candidate.consequence_visibility,
        -candidate.relationship_impact,
        -candidate.continuity,
        -candidate.novelty,
        -timestamp.timestamp(),
        thread.root_event_id.hex,
    )


def _deduplicate_threads_and_events(
    candidates: Sequence[StoryIssueCandidate],
) -> list[StoryIssueCandidate]:
    selected: list[StoryIssueCandidate] = []
    seen_threads: set[uuid.UUID] = set()
    seen_events: set[uuid.UUID] = set()
    for candidate in candidates:
        source_ids = set(candidate.thread.source_event_ids)
        if candidate.thread.thread_id in seen_threads or source_ids & seen_events:
            continue
        selected.append(candidate)
        seen_threads.add(candidate.thread.thread_id)
        seen_events.update(source_ids)
    return selected


def _rotation_key(simulation_date: date | None, agent_id: uuid.UUID) -> str:
    date_key = simulation_date.isoformat() if simulation_date is not None else "unanchored"
    value = f"{date_key}:{agent_id}"
    return hashlib.sha256(value.encode("ascii")).hexdigest()