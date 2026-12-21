"""Sect ORM model — Qi embedded directly (no separate pool table)."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, ForeignKey, String
from sqlalchemy import Enum as PgEnum
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, query_expression, relationship

from wuxia.domain.sect.models import SectSpecialization, SectSpecializationTier, SectTier
from wuxia.infrastructure.database.base import Base

if TYPE_CHECKING:
    from wuxia.infrastructure.database.orm.activities import ActivityORM
    from wuxia.infrastructure.database.orm.agents import AgentORM
    from wuxia.infrastructure.database.orm.buildings import BuildingORM
    from wuxia.infrastructure.database.orm.culture_packs import SectCultureORM
    from wuxia.infrastructure.database.orm.events import EventORM
    from wuxia.infrastructure.database.orm.players import PlayerORM
    from wuxia.infrastructure.database.orm.qi_allocations import QiAllocationORM
    from wuxia.infrastructure.database.orm.stories import StoryORM


class SectORM(Base):
    __tablename__ = "sects"

    founding_responses_completed: Mapped[int | None] = query_expression()

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    player_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("players.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    tier: Mapped[SectTier] = mapped_column(
        PgEnum(
            SectTier,
            name="sect_tier",
            create_type=False,
            native_enum=False,
            create_constraint=False,
            length=32,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    qi_current: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    qi_lifetime_total: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    qi_last_updated: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    momentum_current: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    momentum_cap: Mapped[float] = mapped_column(Float, nullable=False, default=100.0)
    momentum_last_updated: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )
    specialization: Mapped[SectSpecialization] = mapped_column(
        PgEnum(
            SectSpecialization,
            name="sect_specialization",
            create_type=False,
            native_enum=False,
            create_constraint=False,
            length=32,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
        default=SectSpecialization.BALANCED,
    )
    specialization_tier: Mapped[SectSpecializationTier] = mapped_column(
        PgEnum(
            SectSpecializationTier,
            name="sect_specialization_tier",
            create_type=False,
            native_enum=False,
            create_constraint=False,
            length=32,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
        default=SectSpecializationTier.FOUNDER,
    )
    evolution_mastery_states: Mapped[dict[str, object]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    evolution_identity_summary: Mapped[dict[str, object]] = mapped_column(
        JSONB, nullable=False, default=dict
    )

    player: Mapped["PlayerORM"] = relationship(
        "PlayerORM", back_populates="sects"
    )
    agents: Mapped[list["AgentORM"]] = relationship(
        "AgentORM", back_populates="sect", cascade="all, delete-orphan"
    )
    buildings: Mapped[list["BuildingORM"]] = relationship(
        "BuildingORM", back_populates="sect", cascade="all, delete-orphan"
    )
    events: Mapped[list["EventORM"]] = relationship(
        "EventORM", back_populates="sect", cascade="all, delete-orphan"
    )
    stories: Mapped[list["StoryORM"]] = relationship(
        "StoryORM", back_populates="sect"
    )
    activities: Mapped[list["ActivityORM"]] = relationship(
        "ActivityORM", back_populates="sect", cascade="all, delete-orphan"
    )
    qi_allocations: Mapped[list["QiAllocationORM"]] = relationship(
        "QiAllocationORM",
        back_populates="sect",
        cascade="all, delete-orphan",
    )
    culture: Mapped["SectCultureORM | None"] = relationship(
        "SectCultureORM",
        back_populates="sect",
        uselist=False,
        cascade="all, delete-orphan",
    )
