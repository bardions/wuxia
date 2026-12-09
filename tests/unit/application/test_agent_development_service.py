from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from wuxia.application.agent_development_service import record_assigned_research_wisdom
from wuxia.domain.agents.character_development import ATTRIBUTE_WISDOM, WISDOM_RULESET_VERSION
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.infrastructure.database.orm.agent_development import (
    AgentAttributeGrowthORM,
    AgentAttributeStateORM,
)
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM


class _Session:
    def __init__(
        self,
        *,
        event: object,
        actor: object | None,
        participant: object | None,
        existing_growth: object | None = None,
        state: object | None = None,
    ) -> None:
        self.event = event
        self.actor = actor
        self.participant = participant
        self.existing_growth = existing_growth
        self.state = state
        self.added: list[object] = []

    async def get(self, model: type[object], _identity: uuid.UUID) -> object | None:
        return self.event if model is EventORM else None

    async def scalar(self, statement: object) -> object | None:
        model = statement.column_descriptions[0]["entity"]  # type: ignore[attr-defined]
        if model is AgentORM:
            return self.actor
        if model is EventParticipantORM:
            return (
                self.participant
                if self.participant is not None
                and self.participant.role is EventParticipantRole.INITIATOR
                else None
            )
        if model is AgentAttributeGrowthORM:
            return self.existing_growth
        if model is AgentAttributeStateORM:
            return self.state
        raise AssertionError(f"Unexpected query for {model!r}")

    def add(self, item: object) -> None:
        self.added.append(item)

    async def flush(self) -> None:
        return None


def _qualified_action() -> tuple[
    SimpleNamespace,
    SimpleNamespace,
    SimpleNamespace,
    SimpleNamespace,
]:
    now = datetime(2026, 12, 3, 12, tzinfo=UTC)
    sect_id = uuid.uuid4()
    actor_id = uuid.uuid4()
    event_id = uuid.uuid4()
    action_id = uuid.uuid4()
    action = SimpleNamespace(
        id=action_id,
        sect_id=sect_id,
        status="resolved",
        expected_return_at=now,
        completed_at=now + timedelta(minutes=5),
        resolution_event_id=event_id,
        response_payload={
            "action": "research",
            "acting_agent_id": str(actor_id),
        },
    )
    event = SimpleNamespace(
        id=event_id,
        sect_id=sect_id,
        event_type=EventType.DISCOVERY,
        occurred_at=now.replace(tzinfo=None),
        context={
            "system": "sect_action_lifecycle",
            "action": "research",
            "resolution_mode": "scheduled",
            "evidence_types": ["knowledge"],
            "evidence_qualifier": "research",
        },
    )
    actor = SimpleNamespace(id=actor_id, sect_id=sect_id)
    participant = SimpleNamespace(
        event_id=event_id,
        agent_id=actor_id,
        role=EventParticipantRole.INITIATOR,
    )
    return action, event, actor, participant


@pytest.mark.asyncio
async def test_assigned_research_records_versioned_wisdom_with_event_provenance() -> None:
    action, event, actor, participant = _qualified_action()
    session = _Session(event=event, actor=actor, participant=participant)

    recorded = await record_assigned_research_wisdom(session, action)  # type: ignore[arg-type]

    assert recorded is True
    (state,) = [item for item in session.added if isinstance(item, AgentAttributeStateORM)]
    (growth,) = [item for item in session.added if isinstance(item, AgentAttributeGrowthORM)]
    assert state.attribute_key == ATTRIBUTE_WISDOM
    assert state.current_value == 5
    assert growth.agent_id == actor.id
    assert growth.source_action_id == action.id
    assert growth.source_event_id == event.id
    assert (growth.previous_value, growth.gained_value, growth.new_value) == (0, 5, 5)
    assert growth.ruleset_version == WISDOM_RULESET_VERSION
    assert growth.source_occurred_at == action.expected_return_at


@pytest.mark.asyncio
async def test_assigned_research_replay_does_not_duplicate_growth() -> None:
    action, event, actor, participant = _qualified_action()
    existing = SimpleNamespace(
        agent_id=actor.id,
        source_event_id=event.id,
    )
    session = _Session(
        event=event,
        actor=actor,
        participant=participant,
        existing_growth=existing,
    )

    assert not await record_assigned_research_wisdom(session, action)  # type: ignore[arg-type]
    assert session.added == []


@pytest.mark.asyncio
async def test_research_target_is_not_credited_as_initiator() -> None:
    action, event, actor, participant = _qualified_action()
    participant.role = EventParticipantRole.TARGET
    session = _Session(event=event, actor=actor, participant=participant)

    assert not await record_assigned_research_wisdom(session, action)  # type: ignore[arg-type]
    assert session.added == []


@pytest.mark.asyncio
async def test_research_without_same_sect_actor_is_not_credited() -> None:
    action, event, _actor, participant = _qualified_action()
    session = _Session(event=event, actor=None, participant=participant)

    assert not await record_assigned_research_wisdom(session, action)  # type: ignore[arg-type]
    assert session.added == []


@pytest.mark.asyncio
async def test_selected_research_focus_requires_matching_canonical_event_context() -> None:
    action, event, actor, participant = _qualified_action()
    action.response_payload["research_focus"] = "archive_records"
    event.context["research_focus"] = "natural_observation"
    session = _Session(event=event, actor=actor, participant=participant)

    with pytest.raises(ValueError, match="focus do not match"):
        await record_assigned_research_wisdom(session, action)  # type: ignore[arg-type]

    assert session.added == []
