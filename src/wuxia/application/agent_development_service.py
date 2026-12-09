"""Materialize deterministic, event-attributed character growth."""

import logging
import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.domain.agents.character_development import (
    ATTRIBUTE_WISDOM,
    WISDOM_RULESET_VERSION,
    wisdom_gain_for,
)
from wuxia.domain.agents.research_focus import parse_research_focus
from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.infrastructure.database.orm.agent_development import (
    AgentAttributeGrowthORM,
    AgentAttributeStateORM,
)
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.sect_action_idempotency import SectActionIdempotencyORM

logger = logging.getLogger(__name__)


def _as_utc_instant(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


async def record_assigned_research_wisdom(
    session: AsyncSession,
    action: SectActionIdempotencyORM,
) -> bool:
    payload = action.response_payload if isinstance(action.response_payload, dict) else {}
    if payload.get("action") != "research" or not payload.get("acting_agent_id"):
        return False
    if action.status != "resolved" or action.completed_at is None:
        return False

    actor_id = uuid.UUID(str(payload["acting_agent_id"]))
    event_id = action.resolution_event_id
    if event_id is None:
        logger.warning(
            "Wisdom growth skipped: completed assigned research has no resolution event",
            extra={"action_id": str(action.id)},
        )
        return False

    event = await session.get(EventORM, event_id)
    if event is None:
        logger.warning(
            "Wisdom growth skipped: scheduled research event is missing",
            extra={"action_id": str(action.id), "event_id": str(event_id)},
        )
        return False
    context = event.context if isinstance(event.context, dict) else {}
    action_focus = parse_research_focus(payload.get("research_focus"))
    event_focus = parse_research_focus(context.get("research_focus"))
    if action_focus is not None and payload.get("action") != "research":
        raise ValueError("Research focus is persisted on a non-research action.")
    if action_focus != event_focus:
        raise ValueError("Scheduled research action and resolution event focus do not match.")
    if (
        event.sect_id != action.sect_id
        or event.event_type is not EventType.DISCOVERY
        or _as_utc_instant(event.occurred_at)
        != _as_utc_instant(action.expected_return_at)
        or context.get("system") != "sect_action_lifecycle"
        or context.get("action") != "research"
        or context.get("resolution_mode") != "scheduled"
        or context.get("evidence_types") != ["knowledge"]
        or context.get("evidence_qualifier") != "research"
    ):
        logger.warning(
            "Wisdom growth skipped: scheduled research event lacks canonical provenance",
            extra={"action_id": str(action.id), "event_id": str(event_id)},
        )
        return False

    actor = await session.scalar(
        select(AgentORM)
        .where(AgentORM.id == actor_id, AgentORM.sect_id == action.sect_id)
        .with_for_update()
    )
    if actor is None:
        logger.warning(
            "Wisdom growth skipped: assigned research actor is not in the action's sect",
            extra={"action_id": str(action.id), "agent_id": str(actor_id)},
        )
        return False

    participant = await session.scalar(
        select(EventParticipantORM).where(
            EventParticipantORM.event_id == event_id,
            EventParticipantORM.agent_id == actor_id,
            EventParticipantORM.role == EventParticipantRole.INITIATOR,
        )
    )
    if participant is None:
        logger.warning(
            "Wisdom growth skipped: assigned actor is not the event initiator",
            extra={"action_id": str(action.id), "event_id": str(event_id)},
        )
        return False

    existing = await session.scalar(
        select(AgentAttributeGrowthORM).where(
            AgentAttributeGrowthORM.source_action_id == action.id,
            AgentAttributeGrowthORM.attribute_key == ATTRIBUTE_WISDOM,
        )
    )
    if existing is not None:
        if existing.agent_id != actor_id or existing.source_event_id != event_id:
            raise ValueError("Research action already has conflicting Wisdom provenance.")
        return False

    state = await session.scalar(
        select(AgentAttributeStateORM)
        .where(
            AgentAttributeStateORM.agent_id == actor_id,
            AgentAttributeStateORM.attribute_key == ATTRIBUTE_WISDOM,
        )
        .with_for_update()
    )
    previous_value = state.current_value if state is not None else 0
    gained_value = wisdom_gain_for(previous_value)
    if gained_value == 0:
        return False

    new_value = previous_value + gained_value
    if state is None:
        state = AgentAttributeStateORM(
            agent_id=actor_id,
            attribute_key=ATTRIBUTE_WISDOM,
            current_value=new_value,
        )
        session.add(state)
    else:
        state.current_value = new_value

    session.add(
        AgentAttributeGrowthORM(
            agent_id=actor_id,
            attribute_key=ATTRIBUTE_WISDOM,
            source_action_id=action.id,
            source_event_id=event_id,
            previous_value=previous_value,
            gained_value=gained_value,
            new_value=new_value,
            ruleset_version=WISDOM_RULESET_VERSION,
            source_occurred_at=_as_utc_instant(event.occurred_at),
        )
    )
    await session.flush()
    return True
