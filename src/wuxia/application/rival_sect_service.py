"""Application service for rival sect interactions, feud resolution, and event emission."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from wuxia.core.exceptions import DomainError
from wuxia.domain.events.models import EventParticipantRole
from wuxia.domain.sect.models import SectTier
from wuxia.domain.sect.rival_sects import (
    FeudResolution,
    create_feud_resolution_daily_event,
    create_feud_resolution_event,
    resolve_feud_outcome,
)
from wuxia.infrastructure.database.orm.events import EventORM, EventParticipantORM
from wuxia.infrastructure.database.orm.rival_sects import (
    InterSectRelationORM,
    RivalSectDailyEventORM,
    RivalSectORM,
)
from wuxia.infrastructure.database.orm.sects import SectORM
from wuxia.infrastructure.database.orm.world_events import EventOutboxORM


class RivalSectService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def resolve_and_emit_feud(
        self,
        *,
        player_sect_id: uuid.UUID,
        rival_sect_id: uuid.UUID,
        simulation_date: date,
        event_severity: float = 0.85,
        occurred_at: datetime | None = None,
        initiator_agent_id: uuid.UUID | None = None,
        target_agent_id: uuid.UUID | None = None,
        outbox_key: str | None = None,
    ) -> tuple[EventORM, RivalSectDailyEventORM, FeudResolution]:
        """
        Execute feud resolution, update relation scores, persist canonical EventORM and RivalSectDailyEventORM,
        and stage an outbox entry for chronicle emission.
        """
        now = occurred_at or datetime.now(tz=UTC)

        player_sect = await self._session.get(SectORM, player_sect_id)
        if player_sect is None:
            raise DomainError(f"Player sect {player_sect_id} not found.")

        rival_sect = await self._session.get(RivalSectORM, rival_sect_id)
        if rival_sect is None:
            raise DomainError(f"Rival sect {rival_sect_id} not found.")

        stmt = select(InterSectRelationORM).where(
            InterSectRelationORM.player_sect_id == player_sect_id,
            InterSectRelationORM.rival_sect_id == rival_sect_id,
        )
        relation = (await self._session.execute(stmt)).scalar_one_or_none()

        relation_score = relation.relation_score if relation else -45
        espionage_pressure = relation.espionage_pressure if relation else 0.8
        competition_focus = relation.competition_focus if relation else 0.8

        player_tier = (
            player_sect.tier
            if isinstance(player_sect.tier, SectTier)
            else SectTier(player_sect.tier)
        )
        rival_tier = (
            rival_sect.tier if isinstance(rival_sect.tier, SectTier) else SectTier(rival_sect.tier)
        )

        player_recognition = float(getattr(player_sect, "momentum_current", 50.0))
        rival_recognition = 50.0

        resolution = resolve_feud_outcome(
            player_recognition=player_recognition,
            rival_recognition=rival_recognition,
            relation_score=relation_score,
            espionage_pressure=espionage_pressure,
            competition_focus=competition_focus,
            event_severity=event_severity,
            player_sect_tier=player_tier,
            rival_sect_tier=rival_tier,
        )

        if relation is not None:
            if resolution.outcome == "public_win":
                relation.relation_score = max(-100, min(100, relation.relation_score - 8))
                relation.trust_score = max(-100, min(100, relation.trust_score - 5))
            elif resolution.outcome == "public_loss":
                relation.relation_score = max(-100, min(100, relation.relation_score - 15))
                relation.trust_score = max(-100, min(100, relation.trust_score - 10))
            elif resolution.outcome == "truce":
                relation.relation_score = max(-100, min(100, relation.relation_score + 15))
                relation.trust_score = max(-100, min(100, relation.trust_score + 10))
            else:
                relation.relation_score = max(-100, min(100, relation.relation_score - 5))

            relation.last_contact_at = now
            relation.updated_at = now

        domain_event = create_feud_resolution_event(
            player_sect_id=player_sect_id,
            rival_sect_id=rival_sect_id,
            rival_sect_name=rival_sect.name,
            resolution=resolution,
            occurred_at=now,
            initiator_agent_id=initiator_agent_id,
            target_agent_id=target_agent_id,
        )

        event_orm = EventORM(
            id=domain_event.id,
            sect_id=player_sect_id,
            event_type=domain_event.event_type,
            severity=domain_event.severity,
            context=domain_event.context,
            occurred_at=domain_event.occurred_at,
            simulation_date=simulation_date,
        )
        self._session.add(event_orm)
        await self._session.flush()

        if initiator_agent_id is not None:
            self._session.add(
                EventParticipantORM(
                    event_id=event_orm.id,
                    agent_id=initiator_agent_id,
                    role=EventParticipantRole.INITIATOR,
                )
            )
        if target_agent_id is not None:
            self._session.add(
                EventParticipantORM(
                    event_id=event_orm.id,
                    agent_id=target_agent_id,
                    role=EventParticipantRole.TARGET,
                )
            )

        daily_event = create_feud_resolution_daily_event(
            player_sect_id=player_sect_id,
            rival_sect_id=rival_sect_id,
            rival_sect_name=rival_sect.name,
            resolution=resolution,
            occurred_at=now,
            simulation_date=simulation_date,
            event_id=uuid.uuid4(),
        )
        daily_event_orm = RivalSectDailyEventORM(
            id=daily_event.id,
            player_sect_id=player_sect_id,
            rival_sect_id=rival_sect_id,
            event_type=daily_event.event_type,
            severity=daily_event.severity,
            headline=daily_event.headline,
            summary=daily_event.summary,
            payload=daily_event.payload,
            occurred_at=now,
            simulation_date=simulation_date,
        )
        self._session.add(daily_event_orm)

        key = outbox_key or f"feud_resolution:{event_orm.id}"
        outbox = EventOutboxORM(
            event_id=event_orm.id,
            kind="rivalry.feud_resolved",
            idempotency_key=key,
            payload={
                "event_id": str(event_orm.id),
                "sect_id": str(player_sect_id),
                "rival_sect_id": str(rival_sect_id),
                "outcome": resolution.outcome,
                "prestige_gain": resolution.prestige_gain,
                "recruit_tier": resolution.recruit_tier,
                "occurred_at": now.isoformat(),
                "simulation_date": simulation_date.isoformat(),
            },
            metadata_json={"system": "rivalry", "simulation_date": simulation_date.isoformat()},
            status="pending",
            created_at=now,
        )
        self._session.add(outbox)
        await self._session.flush()

        return event_orm, daily_event_orm, resolution
