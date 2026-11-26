"""ORM models for AI rival sects and inter-sect events."""

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import Date, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy import Enum as PgEnum
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from wuxia.domain.sect.models import SectTier
from wuxia.domain.sect.rival_sects import RivalSectDisposition, RivalSectEventType
from wuxia.infrastructure.database.base import Base

if TYPE_CHECKING:
    from wuxia.infrastructure.database.orm.sects import SectORM


class RivalSectORM(Base):
    __tablename__ = "rival_sects"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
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
    doctrine: Mapped[str] = mapped_column(Text, nullable=False)
    aggression: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    cunning: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    commerce: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    martial_pressure: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    qi_reserve: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    preferred_locale: Mapped[str] = mapped_column(String(16), nullable=False, default="en-US")
    created_at: Mapped[datetime] = mapped_column(nullable=False)

    relations: Mapped[list["InterSectRelationORM"]] = relationship(
        "InterSectRelationORM", back_populates="rival_sect", cascade="all, delete-orphan"
    )
    daily_events: Mapped[list["RivalSectDailyEventORM"]] = relationship(
        "RivalSectDailyEventORM", back_populates="rival_sect", cascade="all, delete-orphan"
    )


class InterSectRelationORM(Base):
    __tablename__ = "inter_sect_relations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    player_sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    rival_sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("rival_sects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    disposition: Mapped[RivalSectDisposition] = mapped_column(
        PgEnum(
            RivalSectDisposition,
            name="rival_sect_disposition",
            create_type=False,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    relation_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    trust_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    trade_openness: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    espionage_pressure: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    competition_focus: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    last_contact_at: Mapped[datetime] = mapped_column(nullable=False)
    updated_at: Mapped[datetime] = mapped_column(nullable=False)

    rival_sect: Mapped[RivalSectORM] = relationship("RivalSectORM", back_populates="relations")
    player_sect: Mapped["SectORM"] = relationship("SectORM")


class RivalSectDailyEventORM(Base):
    __tablename__ = "rival_sect_daily_events"
    __table_args__ = (
        Index("ix_rival_daily_events_chronology", "player_sect_id", "simulation_date", "id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    player_sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    rival_sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("rival_sects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    event_type: Mapped[RivalSectEventType] = mapped_column(
        PgEnum(
            RivalSectEventType,
            name="rival_sect_event_type",
            create_type=False,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    severity: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    headline: Mapped[str] = mapped_column(String(180), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    occurred_at: Mapped[datetime] = mapped_column(nullable=False, index=True)
    simulation_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    rival_sect: Mapped[RivalSectORM] = relationship("RivalSectORM", back_populates="daily_events")
    player_sect: Mapped["SectORM"] = relationship("SectORM")
