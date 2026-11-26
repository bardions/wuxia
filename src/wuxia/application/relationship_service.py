"""Application service for production relationship updates and story opportunity emission."""

from __future__ import annotations

import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.core.exceptions import DomainError
from wuxia.domain.agents.models import RelationshipType
from wuxia.domain.agents.relationship_interactions import (
    RelationshipInteractionKind,
    RelationshipStoryOpportunity,
    build_story_hook,
    get_interaction_rule,
)
from wuxia.domain.agents.relationship_rules import derive_type
from wuxia.domain.events.models import EventParticipantRole
from wuxia.infrastructure.database.orm.agents import AgentORM
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.relationship_changes import RelationshipChangeORM
from wuxia.infrastructure.database.orm.relationships import RelationshipORM
from wuxia.infrastructure.database.orm.simulation_runs import DailySimulationRunORM
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM


@dataclass(frozen=True)
class RelationshipUpdateResult:
    event_id: uuid.UUID
    opportunities: tuple[RelationshipStoryOpportunity, ...]


class RelationshipService:
    """Mutates directional relationships and emits guaranteed story opportunities."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_bond(
        self,
        *,
        sect_id: uuid.UUID,
        source_agent_id: uuid.UUID,
        target_agent_id: uuid.UUID,
    ) -> RelationshipORM:
        if source_agent_id == target_agent_id:
            raise DomainError("Relationship lookup requires two different agents.")

        await self._require_agent_in_sect(sect_id=sect_id, agent_id=source_agent_id)
        await self._require_agent_in_sect(sect_id=sect_id, agent_id=target_agent_id)

        row = await self._session.scalar(
            select(RelationshipORM).where(
                RelationshipORM.sect_id == sect_id,
                RelationshipORM.source_agent_id == source_agent_id,
                RelationshipORM.target_agent_id == target_agent_id,
            )
        )
        if row is not None:
            return row

        return RelationshipORM(
            sect_id=sect_id,
            source_agent_id=source_agent_id,
            target_agent_id=target_agent_id,
            relationship_type=RelationshipType.NEUTRAL,
            score=0,
            previous_type=None,
            last_event_id=None,
            updated_at=datetime.now(tz=UTC),
        )

    async def list_history(
        self,
        *,
        sect_id: uuid.UUID,
        source_agent_id: uuid.UUID | None = None,
        target_agent_id: uuid.UUID | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[RelationshipChangeORM]:
        if limit <= 0:
            return []

        stmt = select(RelationshipChangeORM).where(RelationshipChangeORM.sect_id == sect_id)
        if source_agent_id is not None:
            stmt = stmt.where(RelationshipChangeORM.source_agent_id == source_agent_id)
        if target_agent_id is not None:
            stmt = stmt.where(RelationshipChangeORM.target_agent_id == target_agent_id)

        stmt = stmt.order_by(
            RelationshipChangeORM.simulation_date.desc().nulls_last(),
            RelationshipChangeORM.id.desc(),
        )
        stmt = stmt.offset(offset).limit(limit)

        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def apply_interaction(
        self,
        *,
        sect_id: uuid.UUID,
        source_agent_id: uuid.UUID,
        target_agent_id: uuid.UUID,
        interaction_kind: RelationshipInteractionKind,
        occurred_at: datetime,
        simulation_date: date | None = None,
        event_id: uuid.UUID | None = None,
        action_id: uuid.UUID | None = None,
        action_context: Mapping[str, object] | None = None,
    ) -> RelationshipUpdateResult:
        if source_agent_id == target_agent_id:
            raise DomainError("Relationship interaction requires two different agents.")

        if simulation_date is None:
            simulation_date = await self._session.scalar(
                select(DailySimulationRunORM.simulation_date)
                .where(
                    DailySimulationRunORM.sect_id == sect_id,
                    DailySimulationRunORM.committed_at.is_not(None),
                )
                .order_by(DailySimulationRunORM.simulation_date.desc())
                .limit(1)
            )
        if simulation_date is None:
            raise DomainError(
                "Relationship interaction requires canonical simulation-date provenance."
            )

        await self._require_agent_in_sect(sect_id=sect_id, agent_id=source_agent_id)
        await self._require_agent_in_sect(sect_id=sect_id, agent_id=target_agent_id)

        source_rel = await self._get_or_create_relationship(
            sect_id=sect_id,
            source_agent_id=source_agent_id,
            target_agent_id=target_agent_id,
            occurred_at=occurred_at,
        )
        target_rel = await self._get_or_create_relationship(
            sect_id=sect_id,
            source_agent_id=target_agent_id,
            target_agent_id=source_agent_id,
            occurred_at=occurred_at,
        )

        rule = get_interaction_rule(interaction_kind)
        source_before = source_rel.score
        target_before = target_rel.score
        source_old_type = source_rel.relationship_type
        target_old_type = target_rel.relationship_type

        source_rel.score = max(-100, min(100, source_rel.score + rule.source_delta))
        source_rel.relationship_type = derive_type(source_rel.score, source_old_type)
        if source_rel.relationship_type != source_old_type:
            source_rel.previous_type = source_old_type

        target_rel.score = max(-100, min(100, target_rel.score + rule.target_delta))
        target_rel.relationship_type = derive_type(target_rel.score, target_old_type)
        if target_rel.relationship_type != target_old_type:
            target_rel.previous_type = target_old_type

        source_rel.updated_at = occurred_at
        target_rel.updated_at = occurred_at

        event_values = {
            "sect_id": sect_id,
            "event_type": rule.event_type,
            "severity": self._severity_from_changes(rule.source_delta, rule.target_delta),
            "context": {
                **(action_context or {}),
                "system": "relationship",
                "interaction_kind": interaction_kind.value,
                "agent_action_id": str(action_id) if action_id else None,
                "narrative_frame": rule.narrative_frame,
                "source": {
                    "agent_id": str(source_agent_id),
                    "target_agent_id": str(target_agent_id),
                    "delta": source_rel.score - source_before,
                    "score_before": source_before,
                    "score_after": source_rel.score,
                    "type_before": source_old_type.value,
                    "type_after": source_rel.relationship_type.value,
                },
                "target": {
                    "agent_id": str(target_agent_id),
                    "target_agent_id": str(source_agent_id),
                    "delta": target_rel.score - target_before,
                    "score_before": target_before,
                    "score_after": target_rel.score,
                    "type_before": target_old_type.value,
                    "type_after": target_rel.relationship_type.value,
                },
            },
            "occurred_at": occurred_at,
            "simulation_date": simulation_date,
        }
        if event_id is not None:
            event_values["id"] = event_id
        relationship_event = EventORM(**event_values)
        self._session.add(relationship_event)
        await self._session.flush()

        self._session.add(
            EventParticipantORM(
                event_id=relationship_event.id,
                agent_id=source_agent_id,
                role=EventParticipantRole.INITIATOR,
            )
        )
        self._session.add(
            EventParticipantORM(
                event_id=relationship_event.id,
                agent_id=target_agent_id,
                role=EventParticipantRole.TARGET,
            )
        )

        source_rel.last_event_id = relationship_event.id
        target_rel.last_event_id = relationship_event.id

        source_opportunity = self._build_opportunity(
            interaction_kind=interaction_kind,
            source_agent_id=source_agent_id,
            target_agent_id=target_agent_id,
            old_type=source_old_type,
            new_type=source_rel.relationship_type,
            score_before=source_before,
            score_after=source_rel.score,
        )
        target_opportunity = self._build_opportunity(
            interaction_kind=interaction_kind,
            source_agent_id=target_agent_id,
            target_agent_id=source_agent_id,
            old_type=target_old_type,
            new_type=target_rel.relationship_type,
            score_before=target_before,
            score_after=target_rel.score,
        )

        self._session.add(
            self._to_change_row(
                sect_id=sect_id,
                event_id=relationship_event.id,
                opportunity=source_opportunity,
                interaction_kind=interaction_kind,
                occurred_at=occurred_at,
                simulation_date=simulation_date,
            )
        )
        self._session.add(
            self._to_change_row(
                sect_id=sect_id,
                event_id=relationship_event.id,
                opportunity=target_opportunity,
                interaction_kind=interaction_kind,
                occurred_at=occurred_at,
                simulation_date=simulation_date,
            )
        )

        self._session.add(
            EventOutboxORM(
                id=uuid.uuid5(relationship_event.id, "relationship-outbox"),
                event_id=relationship_event.id,
                kind="story.opportunity.relationship",
                idempotency_key=f"relationship-opportunity:{relationship_event.id}",
                payload={
                    "event_id": str(relationship_event.id),
                    "sect_id": str(sect_id),
                    "interaction_kind": interaction_kind.value,
                    "opportunities": [
                        self._opportunity_payload(source_opportunity),
                        self._opportunity_payload(target_opportunity),
                    ],
                },
                metadata_json={"source": "relationship_service"},
                status="pending",
                created_at=occurred_at if action_id else datetime.now(tz=UTC),
            )
        )

        await self._session.flush()
        return RelationshipUpdateResult(
            event_id=relationship_event.id,
            opportunities=(source_opportunity, target_opportunity),
        )

    async def _require_agent_in_sect(self, *, sect_id: uuid.UUID, agent_id: uuid.UUID) -> None:
        exists = await self._session.scalar(
            select(AgentORM.id).where(AgentORM.id == agent_id, AgentORM.sect_id == sect_id)
        )
        if exists is None:
            raise DomainError(f"Agent {agent_id} does not belong to sect {sect_id}.")

    async def _get_or_create_relationship(
        self,
        *,
        sect_id: uuid.UUID,
        source_agent_id: uuid.UUID,
        target_agent_id: uuid.UUID,
        occurred_at: datetime,
    ) -> RelationshipORM:
        row = await self._session.scalar(
            select(RelationshipORM).where(
                RelationshipORM.sect_id == sect_id,
                RelationshipORM.source_agent_id == source_agent_id,
                RelationshipORM.target_agent_id == target_agent_id,
            )
        )
        if row is not None:
            return row

        row = RelationshipORM(
            id=uuid.uuid5(
                uuid.NAMESPACE_URL,
                f"relationship:{sect_id}:{source_agent_id}:{target_agent_id}",
            ),
            sect_id=sect_id,
            source_agent_id=source_agent_id,
            target_agent_id=target_agent_id,
            relationship_type=RelationshipType.NEUTRAL,
            score=0,
            previous_type=None,
            last_event_id=None,
            updated_at=occurred_at,
        )
        self._session.add(row)
        await self._session.flush()
        return row

    def _build_opportunity(
        self,
        *,
        interaction_kind: RelationshipInteractionKind,
        source_agent_id: uuid.UUID,
        target_agent_id: uuid.UUID,
        old_type: RelationshipType,
        new_type: RelationshipType,
        score_before: int,
        score_after: int,
    ) -> RelationshipStoryOpportunity:
        return RelationshipStoryOpportunity(
            source_agent_id=source_agent_id,
            target_agent_id=target_agent_id,
            old_type=old_type,
            new_type=new_type,
            score_before=score_before,
            score_after=score_after,
            delta=score_after - score_before,
            hook=build_story_hook(
                kind=interaction_kind,
                old_type=old_type,
                new_type=new_type,
                score_before=score_before,
                score_after=score_after,
            ),
        )

    def _to_change_row(
        self,
        *,
        sect_id: uuid.UUID,
        event_id: uuid.UUID,
        opportunity: RelationshipStoryOpportunity,
        interaction_kind: RelationshipInteractionKind,
        occurred_at: datetime,
        simulation_date: date,
    ) -> RelationshipChangeORM:
        return RelationshipChangeORM(
            id=uuid.uuid5(
                event_id,
                f"relationship-change:{opportunity.source_agent_id}:{opportunity.target_agent_id}",
            ),
            sect_id=sect_id,
            source_agent_id=opportunity.source_agent_id,
            target_agent_id=opportunity.target_agent_id,
            relationship_event_id=event_id,
            interaction_kind=interaction_kind.value,
            score_before=opportunity.score_before,
            score_after=opportunity.score_after,
            delta=opportunity.delta,
            old_type=opportunity.old_type.value,
            new_type=opportunity.new_type.value,
            story_hook=opportunity.hook,
            occurred_at=occurred_at,
            simulation_date=simulation_date,
        )

    def _severity_from_changes(self, source_delta: int, target_delta: int) -> float:
        magnitude = max(abs(source_delta), abs(target_delta))
        return min(1.0, round(magnitude / 30.0, 3))

    def _opportunity_payload(self, opportunity: RelationshipStoryOpportunity) -> dict[str, object]:
        return {
            "source_agent_id": str(opportunity.source_agent_id),
            "target_agent_id": str(opportunity.target_agent_id),
            "old_type": opportunity.old_type.value,
            "new_type": opportunity.new_type.value,
            "score_before": opportunity.score_before,
            "score_after": opportunity.score_after,
            "delta": opportunity.delta,
            "story_hook": opportunity.hook,
        }
