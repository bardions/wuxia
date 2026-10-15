"""Persists a materialized arrival as an ordinary agent, event and relationships. Idempotent."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.domain.arrivals import MaterializedArrival
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.relationships import RelationshipORM


async def persist_arrival(session: AsyncSession, arrived: MaterializedArrival) -> bool:
    """Returns False when this arrival was already persisted."""
    agent, host, event = arrived.agent, arrived.host, arrived.event
    if await session.get(AgentORM, agent.id) is not None:
        return False

    session.add(
        AgentORM(
            id=agent.id,
            sect_id=agent.sect_id,
            name=agent.name,
            cultivation_stage=agent.cultivation_stage,
            qi_affinity=agent.qi_affinity,
            loyalty=agent.loyalty,
            traits=[arrived.metadata],
            goals=[],
            identity=agent.identity.to_dict() if agent.identity else None,
            created_at=agent.created_at,
        )
    )
    session.add(
        EventORM(
            id=event.id,
            sect_id=event.sect_id,
            event_type=event.event_type,
            severity=event.severity,
            context=event.context,
            occurred_at=event.occurred_at,
        )
    )
    await session.flush()
    for participant in event.participants:
        session.add(
            EventParticipantORM(
                event_id=event.id, agent_id=participant.agent_id, role=participant.role
            )
        )
    for owner in (agent, host):
        other = host if owner is agent else agent
        rel = owner.relationship_with(other.id)
        if rel is not None:
            session.add(
                RelationshipORM(
                    sect_id=agent.sect_id,
                    source_agent_id=owner.id,
                    target_agent_id=other.id,
                    relationship_type=rel.relationship_type,
                    score=rel.score,
                    previous_type=rel.previous_type,
                    last_event_id=event.id,
                    updated_at=rel.updated_at,
                )
            )
    await session.flush()
    return True
