from __future__ import annotations

import uuid
from datetime import date, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from wuxia.application.story_issue_contract import StoryIssueDeclaration
from wuxia.application.story_issue_projection import StoryIssueProjectionService
from wuxia.domain.events.models import EventType
from wuxia.domain.story_prioritization import StoryThreadTransition


def _declaration() -> dict:
    return {
        "schema_version": 1,
        "policy_version": "story-issue-v1",
        "source_family": "relationship_resolution",
        "simulation_date": "2026-11-02",
        "thread_id": str(uuid.uuid4()),
        "transition": "resolve",
        "target_root_event_id": str(uuid.uuid4()),
    }


def test_declaration_round_trip_preserves_source_date_and_identity() -> None:
    payload = _declaration()
    parsed = StoryIssueDeclaration.model_validate(payload)
    assert parsed.model_dump(mode="json", exclude_none=True) == payload


@pytest.mark.parametrize(
    "changes",
    [
        {"schema_version": 2},
        {"schema_version": True},
        {"policy_version": "future-policy"},
        {"source_family": "generic_discovery"},
        {"transition": "advance"},
        {"simulation_date": "not-a-date"},
        {"target_root_event_id": None},
        {"unresolved_question": "invented terminal question"},
        {"unknown_field": "ignored evidence"},
        {"supersedes_thread_id": str(uuid.uuid4())},
    ],
)
def test_declaration_rejects_unknown_or_inconsistent_facts(changes: dict) -> None:
    with pytest.raises(ValidationError):
        StoryIssueDeclaration.model_validate({**_declaration(), **changes})


def test_opening_requires_explicit_unresolved_fact() -> None:
    payload = {
        **_declaration(),
        "source_family": "expedition_discovery",
        "transition": "open",
        "target_root_event_id": None,
    }
    with pytest.raises(ValidationError, match="explicit unresolved fact"):
        StoryIssueDeclaration.model_validate(payload)
    parsed = StoryIssueDeclaration.model_validate(
        {**payload, "unresolved_question": "What remains unknown about the recovered record?"}
    )
    assert parsed.transition == "open"


def test_supersession_requires_distinct_replacement() -> None:
    payload = {
        **_declaration(),
        "source_family": "relationship_supersession",
        "transition": "supersede",
    }
    with pytest.raises(ValidationError, match="replacement"):
        StoryIssueDeclaration.model_validate(payload)
    with pytest.raises(ValidationError, match="replacement"):
        StoryIssueDeclaration.model_validate(
            {**payload, "supersedes_thread_id": payload["thread_id"]}
        )
    assert (
        StoryIssueDeclaration.model_validate(
            {**payload, "supersedes_thread_id": str(uuid.uuid4())}
        ).transition
        == "supersede"
    )


@pytest.mark.asyncio
async def test_adapter_rejects_missing_declaration_before_any_projection_write() -> None:
    session = SimpleNamespace(scalar=AsyncMock(return_value=SimpleNamespace(context={})))
    service = StoryIssueProjectionService(session)
    with pytest.raises(ValidationError):
        await service.apply_explicit_transition(
            thread_id=uuid.uuid4(),
            event_id=uuid.uuid4(),
            sect_id=uuid.uuid4(),
            transition=StoryThreadTransition.RESOLVE,
        )
    assert session.scalar.await_count == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("forged_field", ["thread_id", "transition", "supersedes_thread_id"])
async def test_adapter_rejects_forged_transition_arguments(forged_field: str) -> None:
    payload = _declaration()
    arguments = {
        "thread_id": uuid.UUID(payload["thread_id"]),
        "event_id": uuid.uuid4(),
        "sect_id": uuid.uuid4(),
        "transition": StoryThreadTransition.RESOLVE,
    }
    arguments[forged_field] = (
        StoryThreadTransition.SUPERSEDE if forged_field == "transition" else uuid.uuid4()
    )
    session = SimpleNamespace(
        scalar=AsyncMock(return_value=SimpleNamespace(context={"story_issue": payload}))
    )
    with pytest.raises(ValueError, match="does not match"):
        await StoryIssueProjectionService(session).apply_explicit_transition(**arguments)
    assert session.scalar.await_count == 1


@pytest.mark.asyncio
async def test_valid_closure_uses_recorded_date_without_reading_latest_run() -> None:
    payload = _declaration()
    thread_id = uuid.UUID(payload["thread_id"])
    sect_id = uuid.uuid4()
    target = SimpleNamespace(root_event_id=uuid.UUID(payload["target_root_event_id"]))
    participants = SimpleNamespace(all=lambda: [uuid.uuid4()])
    source = SimpleNamespace(
        context={"story_issue": payload},
        occurred_at=datetime(2026, 11, 4),
        severity=0.5,
    )
    session = SimpleNamespace(
        scalar=AsyncMock(side_effect=[source, sect_id, target]),
        get=AsyncMock(return_value=None),
        scalars=AsyncMock(return_value=participants),
    )
    service = StoryIssueProjectionService(session)
    service._apply = AsyncMock()
    service._latest_simulation_date = AsyncMock(
        side_effect=AssertionError("Replay must not read current date")
    )
    await service.apply_explicit_transition(
        thread_id=thread_id,
        event_id=uuid.uuid4(),
        sect_id=sect_id,
        transition=StoryThreadTransition.RESOLVE,
    )
    assert service._apply.await_args.args[0].simulation_date == date(2026, 11, 2)
    service._latest_simulation_date.assert_not_awaited()


@pytest.mark.asyncio
async def test_relationship_threads_with_same_people_keep_distinct_roots() -> None:
    sect_id = uuid.uuid4()
    first_root_id, second_root_id = uuid.uuid4(), uuid.uuid4()
    first_person_id, second_person_id = uuid.uuid4(), uuid.uuid4()
    session = SimpleNamespace(scalar=AsyncMock(return_value=date(2026, 11, 6)))
    service = StoryIssueProjectionService(session)
    service._apply = AsyncMock()

    def step(root_id):
        return SimpleNamespace(
            root_event_id=root_id,
            initiator_agent_id=first_person_id,
            target_agent_id=second_person_id,
            payload={"delta": -10},
        )

    for root_id in (first_root_id, second_root_id):
        await service.open_relationship_tensions(
            sect_id=sect_id,
            root_event_id=root_id,
            occurred_at=datetime(2026, 11, 6),
            event_severity=0.5,
            steps=[step(root_id)],
        )

    first_event, second_event = [call.args[0] for call in service._apply.await_args_list]
    assert first_event.event_id == first_root_id
    assert second_event.event_id == second_root_id
    assert first_event.thread_id != second_event.thread_id
    assert first_event.transition == second_event.transition == StoryThreadTransition.OPEN


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "success,artifacts", [(False, [{"artifact_id": str(uuid.uuid4())}]), (True, [])]
)
async def test_expedition_declaration_does_not_override_source_predicate(
    success, artifacts
) -> None:
    payload = {
        **_declaration(),
        "target_root_event_id": None,
        "source_family": "expedition_discovery",
        "transition": "open",
        "unresolved_question": "A producer-authored question",
    }
    source = SimpleNamespace(
        event_type=EventType.EXPEDITION,
        context={
            "source": "expedition_resolution",
            "success": success,
            "artifacts_acquired": artifacts,
            "story_issue": payload,
        },
    )
    session = SimpleNamespace(scalar=AsyncMock(side_effect=[source, uuid.uuid4()]))
    service = StoryIssueProjectionService(session)
    service._apply = AsyncMock()
    with pytest.raises(ValueError, match="successful canonical artifact recovery"):
        await service.apply_explicit_transition(
            thread_id=uuid.UUID(payload["thread_id"]),
            event_id=uuid.uuid4(),
            sect_id=uuid.uuid4(),
            transition=StoryThreadTransition.OPEN,
            unresolved_question=payload["unresolved_question"],
        )
    service._apply.assert_not_awaited()


def test_rehearsal_plans_omit_private_predicates_and_outputs() -> None:
    from pathlib import Path
    from runpy import run_path

    sanitize_plan = run_path(
        str(Path(__file__).resolve().parents[3] / "scripts" / "rehearse_story_issues.py")
    )["sanitize_plan"]

    sanitized = sanitize_plan(
        {
            "Plan": {
                "Node Type": "Index Scan",
                "Index Name": "ix_story_issue_threads_select",
                "Index Cond": "sect_id = 'private-sect-id'",
                "Output": ["private question"],
                "Plans": [{"Node Type": "Sort", "Filter": "private predicate"}],
            },
            "Execution Time": 1.5,
        }
    )
    assert sanitized == {
        "Plan": {
            "Node Type": "Index Scan",
            "Index Name": "ix_story_issue_threads_select",
            "Plans": [{"Node Type": "Sort"}],
        },
        "Execution Time": 1.5,
    }


@pytest.mark.asyncio
@pytest.mark.parametrize("artifact_id", ["not-a-uuid", str(uuid.uuid4())])
async def test_expedition_issue_rejects_malformed_artifact_or_missing_initiator(
    artifact_id: str,
) -> None:
    payload = {
        **_declaration(),
        "target_root_event_id": None,
        "source_family": "expedition_discovery",
        "transition": "open",
        "unresolved_question": "A producer-authored question",
    }
    source = SimpleNamespace(
        event_type=EventType.EXPEDITION,
        context={
            "source": "expedition_resolution",
            "success": True,
            "artifacts_acquired": [{"artifact_id": artifact_id}],
            "leader_agent_id": str(uuid.uuid4()),
            "story_issue": payload,
        },
    )
    session = SimpleNamespace(scalar=AsyncMock(side_effect=[source, uuid.uuid4(), None]))
    service = StoryIssueProjectionService(session)
    service._apply = AsyncMock()
    with pytest.raises(ValueError, match="requires explicit|requires a persisted"):
        await service.apply_explicit_transition(
            thread_id=uuid.UUID(payload["thread_id"]),
            event_id=uuid.uuid4(),
            sect_id=uuid.uuid4(),
            transition=StoryThreadTransition.OPEN,
            unresolved_question=payload["unresolved_question"],
        )
    service._apply.assert_not_awaited()
