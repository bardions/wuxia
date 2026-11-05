from __future__ import annotations

import uuid
from datetime import UTC, date, datetime, timedelta

import pytest

from wuxia.domain.story_prioritization import (
    CanonicalThreadEvent,
    StoryCharacterUpdate,
    StoryIssueCandidate,
    StoryThread,
    StoryThreadStatus,
    StoryThreadTransition,
    apply_thread_event,
    mark_dormant,
    relationship_tension_thread_id,
    select_story_issue,
)


def _open_thread(
    *,
    sect_id: uuid.UUID,
    thread_id: uuid.UUID | None = None,
    event_id: uuid.UUID | None = None,
    agent_ids: tuple[uuid.UUID, ...] | None = None,
    simulation_date: date = date(2026, 11, 1),
) -> StoryThread:
    source_id = event_id or uuid.uuid4()
    return apply_thread_event(
        None,
        CanonicalThreadEvent(
            event_id=source_id,
            sect_id=sect_id,
            thread_id=thread_id or uuid.uuid4(),
            simulation_date=simulation_date,
            transition=StoryThreadTransition.OPEN,
            participant_ids=agent_ids or (uuid.uuid4(),),
            unresolved_question="What changes after this event?",
        ),
    )


def _candidate(
    sect_id: uuid.UUID,
    *,
    human_stakes: int,
    event_ids: tuple[uuid.UUID, ...] | None = None,
    agent_ids: tuple[uuid.UUID, ...] | None = None,
    status: StoryThreadStatus = StoryThreadStatus.ACTIVE,
) -> StoryIssueCandidate:
    thread = _open_thread(
        sect_id=sect_id,
        event_id=(event_ids or (None,))[0],
        agent_ids=agent_ids,
    )
    thread = StoryThread(
        **{
            **thread.__dict__,
            "status": status,
            "source_event_ids": event_ids or thread.source_event_ids,
            "participant_ids": agent_ids or thread.participant_ids,
        }
    )
    return StoryIssueCandidate(
        thread=thread,
        human_stakes=human_stakes,
        consequence_visibility=1,
        relationship_impact=1,
        continuity=1,
        novelty=1,
        latest_event_id=thread.source_event_ids[-1],
        latest_event_at=datetime(2026, 11, 1, tzinfo=UTC),
    )


def test_thread_lifecycle_requires_committed_and_explicit_events() -> None:
    sect_id = uuid.uuid4()
    with pytest.raises(ValueError, match="committed"):
        apply_thread_event(
            None,
            CanonicalThreadEvent(
                event_id=uuid.uuid4(),
                sect_id=sect_id,
                thread_id=uuid.uuid4(),
                simulation_date=date(2026, 11, 1),
                transition=StoryThreadTransition.OPEN,
                participant_ids=(uuid.uuid4(),),
                unresolved_question="An explicit question",
                committed=False,
            ),
        )

    with pytest.raises(ValueError, match="unresolved question or consequence"):
        apply_thread_event(
            None,
            CanonicalThreadEvent(
                event_id=uuid.uuid4(),
                sect_id=sect_id,
                thread_id=uuid.uuid4(),
                simulation_date=date(2026, 11, 1),
                transition=StoryThreadTransition.OPEN,
                participant_ids=(uuid.uuid4(),),
            ),
        )


def test_thread_transitions_are_idempotent_and_event_driven() -> None:
    sect_id = uuid.uuid4()
    thread = _open_thread(sect_id=sect_id)
    advance = CanonicalThreadEvent(
        event_id=uuid.uuid4(),
        sect_id=sect_id,
        thread_id=thread.thread_id,
        simulation_date=thread.opened_simulation_date,
        transition=StoryThreadTransition.ADVANCE,
        participant_ids=(uuid.uuid4(),),
    )

    active = apply_thread_event(thread, advance)
    assert active.status == StoryThreadStatus.ACTIVE
    assert len(active.source_event_ids) == 2
    assert active.participant_ids == tuple(sorted(active.participant_ids, key=str))
    assert apply_thread_event(active, advance) == active

    escalation = CanonicalThreadEvent(
        event_id=uuid.uuid4(),
        sect_id=sect_id,
        thread_id=thread.thread_id,
        simulation_date=thread.opened_simulation_date,
        transition=StoryThreadTransition.ESCALATE,
    )
    assert apply_thread_event(active, escalation).status == StoryThreadStatus.ESCALATING


def test_dormancy_uses_simulation_dates_and_linked_events_reactivate() -> None:
    sect_id = uuid.uuid4()
    opened = _open_thread(sect_id=sect_id)
    dormant = mark_dormant(
        opened,
        completed_simulation_dates_since=3,
        dormant_after_simulation_days=3,
    )
    assert dormant.status == StoryThreadStatus.DORMANT

    active = apply_thread_event(
        dormant,
        CanonicalThreadEvent(
            event_id=uuid.uuid4(),
            sect_id=sect_id,
            thread_id=opened.thread_id,
            simulation_date=date(2026, 11, 4),
            transition=StoryThreadTransition.ADVANCE,
        ),
    )
    assert active.status == StoryThreadStatus.ACTIVE

    still_open = mark_dormant(
        opened,
        completed_simulation_dates_since=2,
        dormant_after_simulation_days=3,
    )
    assert still_open.status == StoryThreadStatus.OPEN


def test_resolve_and_supersede_require_explicit_canonical_transitions() -> None:
    sect_id = uuid.uuid4()
    opened = _open_thread(sect_id=sect_id)
    resolved = apply_thread_event(
        opened,
        CanonicalThreadEvent(
            event_id=uuid.uuid4(),
            sect_id=sect_id,
            thread_id=opened.thread_id,
            simulation_date=date(2026, 11, 2),
            transition=StoryThreadTransition.RESOLVE,
        ),
    )
    assert resolved.status == StoryThreadStatus.RESOLVED
    with pytest.raises(ValueError, match="cannot be advanced"):
        apply_thread_event(
            resolved,
            CanonicalThreadEvent(
                event_id=uuid.uuid4(),
                sect_id=sect_id,
                thread_id=opened.thread_id,
                simulation_date=date(2026, 11, 3),
                transition=StoryThreadTransition.ADVANCE,
            ),
        )

    replacement_id = uuid.uuid4()
    superseded = apply_thread_event(
        opened,
        CanonicalThreadEvent(
            event_id=uuid.uuid4(),
            sect_id=sect_id,
            thread_id=opened.thread_id,
            simulation_date=date(2026, 11, 2),
            transition=StoryThreadTransition.SUPERSEDE,
            supersedes_thread_id=replacement_id,
        ),
    )
    assert superseded.status == StoryThreadStatus.SUPERSEDED
    assert superseded.superseded_by_thread_id == replacement_id


def test_selector_is_deterministic_bounded_and_prefers_human_stakes() -> None:
    sect_id = uuid.uuid4()
    candidates = [
        _candidate(sect_id, human_stakes=4),
        _candidate(sect_id, human_stakes=9),
        _candidate(sect_id, human_stakes=6),
    ]
    as_of = date(2026, 11, 1)
    first = select_story_issue(
        sect_id=sect_id,
        as_of_simulation_date=as_of,
        candidates=candidates,
    )
    second = select_story_issue(
        sect_id=sect_id,
        as_of_simulation_date=as_of,
        candidates=candidates,
    )

    assert first == second
    assert first.main_story == candidates[1]
    assert len(first.secondary_stories) == 2
    assert first.policy_version


def test_selector_excludes_ineligible_threads_and_deduplicates_source_events() -> None:
    sect_id = uuid.uuid4()
    shared_event = uuid.uuid4()
    eligible = _candidate(sect_id, human_stakes=10, event_ids=(shared_event,))
    duplicate = _candidate(sect_id, human_stakes=9, event_ids=(shared_event, uuid.uuid4()))
    dormant = _candidate(sect_id, human_stakes=20, status=StoryThreadStatus.DORMANT)
    selection = select_story_issue(
        sect_id=sect_id,
        as_of_simulation_date=date(2026, 11, 1),
        candidates=(eligible, duplicate, dormant),
    )

    assert selection.main_story == eligible
    assert selection.secondary_stories == ()


def test_selector_caps_updates_and_uses_one_update_per_unrepresented_person() -> None:
    sect_id = uuid.uuid4()
    represented_id = uuid.uuid4()
    candidates = [_candidate(sect_id, human_stakes=1, agent_ids=(represented_id,))]
    updates = [
        StoryCharacterUpdate(
            agent_id=represented_id,
            source_event_id=uuid.uuid4(),
            occurred_at=datetime(2026, 11, 1, tzinfo=UTC),
        ),
        *(
            StoryCharacterUpdate(
                agent_id=uuid.uuid4(),
                source_event_id=uuid.uuid4(),
                occurred_at=datetime(2026, 11, 1, tzinfo=UTC) + timedelta(seconds=index),
                priority=index,
            )
            for index in range(12)
        ),
    ]
    selection = select_story_issue(
        sect_id=sect_id,
        as_of_simulation_date=date(2026, 11, 1),
        candidates=candidates,
        character_updates=updates,
    )

    assert len(selection.character_updates) == 8
    assert len({update.agent_id for update in selection.character_updates}) == 8
    assert represented_id not in {update.agent_id for update in selection.character_updates}


def test_selector_rejects_candidate_volume_above_read_contract() -> None:
    sect_id = uuid.uuid4()
    candidates = [_candidate(sect_id, human_stakes=index) for index in range(501)]
    with pytest.raises(ValueError, match="bounded to 500"):
        select_story_issue(
            sect_id=sect_id,
            as_of_simulation_date=date(2026, 11, 1),
            candidates=candidates,
        )


def test_selector_supports_unanchored_empty_snapshot_without_fabricating_a_date() -> None:
    selection = select_story_issue(
        sect_id=uuid.uuid4(),
        as_of_simulation_date=None,
        candidates=(),
    )

    assert selection.as_of_simulation_date is None
    assert selection.main_story is None


def test_relationship_tension_thread_id_is_stable_for_same_pair_and_sect() -> None:
    sect_id = uuid.uuid4()
    first_person, second_person = uuid.uuid4(), uuid.uuid4()
    opening_event_id = uuid.uuid4()

    forward = relationship_tension_thread_id(
        sect_id=sect_id,
        participant_ids=(first_person, second_person),
        opening_event_id=opening_event_id,
    )
    reverse = relationship_tension_thread_id(
        sect_id=sect_id,
        participant_ids=(second_person, first_person),
        opening_event_id=opening_event_id,
    )

    assert forward == reverse
    assert forward != relationship_tension_thread_id(
        sect_id=sect_id,
        participant_ids=(first_person, second_person),
        opening_event_id=uuid.uuid4(),
    )
    assert forward != relationship_tension_thread_id(
        sect_id=uuid.uuid4(),
        participant_ids=(first_person, second_person),
        opening_event_id=opening_event_id,
    )