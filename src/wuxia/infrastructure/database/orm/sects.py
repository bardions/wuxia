"""Sect ORM model — Qi embedded directly (no separate pool table)."""

import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, Float, ForeignKey, String
from sqlalchemy import Enum as PgEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from wuxia.domain.sect.models import SectSpecialization, SectSpecializationTier, SectTier
from wuxia.infrastructure.database.base import Base


class SectORM(Base):
    __tablename__ = "sects"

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
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
        default=SectSpecializationTier.FOUNDER,
    )
    evolution_mastery_states: Mapped[dict[str, object]] = mapped_column(
        JSON, nullable=False, default=dict
    )
    evolution_identity_summary: Mapped[dict[str, object]] = mapped_column(
        JSON, nullable=False, default=dict
    )

    player: Mapped["PlayerORM"] = relationship(  # noqa: F821
        "PlayerORM", back_populates="sects"
    )
    agents: Mapped[list["AgentORM"]] = relationship(  # noqa: F821
        "AgentORM", back_populates="sect", cascade="all, delete-orphan"
    )
    buildings: Mapped[list["BuildingORM"]] = relationship(  # noqa: F821
        "BuildingORM", back_populates="sect", cascade="all, delete-orphan"
    )
    events: Mapped[list["EventORM"]] = relationship(  # noqa: F821
        "EventORM", back_populates="sect", cascade="all, delete-orphan"
    )
    stories: Mapped[list["StoryORM"]] = relationship(  # noqa: F821
        "StoryORM", back_populates="sect"
    )
    activities: Mapped[list["ActivityORM"]] = relationship(  # noqa: F821
        "ActivityORM", back_populates="sect", cascade="all, delete-orphan"
    )
    qi_allocations: Mapped[list["QiAllocationORM"]] = relationship(  # noqa: F821
        "QiAllocationORM",
        back_populates="sect",
        cascade="all, delete-orphan",
    )
    culture: Mapped["SectCultureORM | None"] = relationship(  # noqa: F821
        "SectCultureORM",
        back_populates="sect",
        uselist=False,
        cascade="all, delete-orphan",
    )
