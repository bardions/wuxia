from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from wuxia.application.agent_development_service import (
    record_assigned_research_wisdom,
    record_expedition_discovery_growth,
)
from wuxia.domain.agents.character_development import (
    ATTRIBUTE_DISCOVERY,
    ATTRIBUTE_WISDOM,
    DISCOVERY_EXPEDITION_RULESET_VERSION,
    DISCOVERY_RULESET_VERSION,
    WISDOM_RULESET_VERSION,
)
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


class _DiscoverySession:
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


def _qualified_discovery_event() -> tuple[SimpleNamespace, SimpleNamespace, SimpleNamespace]:
    sect_id, agent_id, event_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    artifact_id = uuid.uuid4()
    event = SimpleNamespace(
        id=event_id,
        sect_id=sect_id,
        event_type=EventType.DISCOVERY,
        occurred_at=datetime(2026, 12, 21, 12, tzinfo=UTC),
        context={
            "source": "expedition_artifact_recovery",
            "outcome": "successful_artifact_recovery",
            "artifact_ids": [str(artifact_id)],
            "recovery_contributor_agent_ids": [str(agent_id)],
            "recovery_agent_id": str(agent_id),
            "recovery_investigation": {
                "agent_id": str(agent_id),
                "status": "completed",
                "evidence_artifact_ids": [str(artifact_id)],
            },
            "discovery_input_value": 0,
            "discovery_ruleset_version": DISCOVERY_EXPEDITION_RULESET_VERSION,
        },
    )
    actor = SimpleNamespace(id=agent_id, sect_id=sect_id)
    participant = SimpleNamespace(
        event_id=event_id,
        agent_id=agent_id,
        role=EventParticipantRole.INITIATOR,
    )
    return event, actor, participant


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


@pytest.mark.asyncio
async def test_artifact_recovery_records_discovery_for_designated_investigator() -> None:
    event, actor, participant = _qualified_discovery_event()
    session = _DiscoverySession(event=event, actor=actor, participant=participant)

    recorded = await record_expedition_discovery_growth(  # type: ignore[arg-type]
        session, event.id
    )

    assert recorded == 1
    (state,) = [item for item in session.added if isinstance(item, AgentAttributeStateORM)]
    (growth,) = [item for item in session.added if isinstance(item, AgentAttributeGrowthORM)]
    assert state.attribute_key == ATTRIBUTE_DISCOVERY
    assert state.current_value == 1
    assert growth.source_action_id is None
    assert growth.source_event_id == event.id
    assert (growth.previous_value, growth.gained_value, growth.new_value) == (0, 1, 1)
    assert growth.ruleset_version == DISCOVERY_RULESET_VERSION


@pytest.mark.asyncio
async def test_artifact_recovery_replay_does_not_duplicate_discovery_growth() -> None:
    event, actor, participant = _qualified_discovery_event()
    existing = SimpleNamespace(source_action_id=None)
    session = _DiscoverySession(
        event=event,
        actor=actor,
        participant=participant,
        existing_growth=existing,
    )

    assert await record_expedition_discovery_growth(session, event.id) == 0  # type: ignore[arg-type]
    assert session.added == []


@pytest.mark.asyncio
async def test_artifact_recovery_does_not_grow_without_a_canonical_participant() -> None:
    event, actor, _participant = _qualified_discovery_event()
    session = _DiscoverySession(event=event, actor=actor, participant=None)

    with pytest.raises(ValueError, match="absent from the source event"):
        await record_expedition_discovery_growth(session, event.id)  # type: ignore[arg-type]
    assert session.added == []


@pytest.mark.asyncio
async def test_discovery_rejects_recovery_without_artifact_identity() -> None:
    event, actor, participant = _qualified_discovery_event()
    event.context["artifact_ids"] = []
    session = _DiscoverySession(event=event, actor=actor, participant=participant)

    with pytest.raises(ValueError, match="lacks qualifying Discovery evidence"):
        await record_expedition_discovery_growth(session, event.id)  # type: ignore[arg-type]
    assert session.added == []


@pytest.mark.asyncio
async def test_discovery_rejects_unresolved_investigation_assignment() -> None:
    event, actor, participant = _qualified_discovery_event()
    event.context["recovery_investigation"]["status"] = "assigned"
    session = _DiscoverySession(event=event, actor=actor, participant=participant)

    with pytest.raises(ValueError, match="lacks qualifying Discovery evidence"):
        await record_expedition_discovery_growth(session, event.id)  # type: ignore[arg-type]
    assert session.added == []


@pytest.mark.asyncio
async def test_discovery_does_not_depend_on_combat_power_attribution() -> None:
    event, actor, participant = _qualified_discovery_event()
    session = _DiscoverySession(event=event, actor=actor, participant=participant)

    assert await record_expedition_discovery_growth(session, event.id) == 1  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_discovery_rejects_changed_pre_award_input() -> None:
    event, actor, participant = _qualified_discovery_event()
    event.context["discovery_input_value"] = 1
    session = _DiscoverySession(event=event, actor=actor, participant=participant)

    with pytest.raises(ValueError, match="input changed"):
        await record_expedition_discovery_growth(session, event.id)  # type: ignore[arg-type]
    assert session.added == []


@pytest.mark.asyncio
async def test_discovery_rejects_non_initiator_investigator() -> None:
    event, actor, participant = _qualified_discovery_event()
    participant.role = EventParticipantRole.WITNESS
    session = _DiscoverySession(event=event, actor=actor, participant=participant)

    with pytest.raises(ValueError, match="absent from the source event"):
        await record_expedition_discovery_growth(session, event.id)  # type: ignore[arg-type]
    assert session.added == []


@pytest.mark.asyncio
async def test_discovery_at_cap_does_not_create_zero_gain_records() -> None:
    event, actor, participant = _qualified_discovery_event()
    session = _DiscoverySession(
        event=event,
        actor=actor,
        participant=participant,
        state=SimpleNamespace(current_value=100),
    )

    assert await record_expedition_discovery_growth(session, event.id) == 0  # type: ignore[arg-type]
    assert session.added == []
