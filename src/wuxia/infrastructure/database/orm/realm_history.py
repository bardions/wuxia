"""ORM models for diplomacy contracts, regional landmarks, and realm snapshots."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from wuxia.infrastructure.database.base import Base

if TYPE_CHECKING:
    from wuxia.infrastructure.database.orm.sects import SectORM


class TreatyORM(Base):
    __tablename__ = "treaties"
    __table_args__ = (
        Index(
            "uq_treaties_initiator_idempotency", "initiator_sect_id", "idempotency_key", unique=True
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    kind: Mapped[str] = mapped_column(String(64), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(160), nullable=False)
    initiator_sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    proposed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    signed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    duration_days: Mapped[int] = mapped_column(Integer, nullable=False)
    shared_mastery: Mapped[str | None] = mapped_column(String(64), nullable=True)
    trade_yield_bonus: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    breach_penalty_score: Mapped[int] = mapped_column(Integer, nullable=False, default=50)
    breached_by_sect_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    breached_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fulfilled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    initiator_sect: Mapped["SectORM"] = relationship("SectORM", foreign_keys=[initiator_sect_id])
    target_sect: Mapped["SectORM"] = relationship("SectORM", foreign_keys=[target_sect_id])


class RegionalLandmarkORM(Base):
    __tablename__ = "regional_landmarks"
    __table_args__ = (UniqueConstraint("name", name="regional_landmarks_name_key"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    region_name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    dominant_affinity: Mapped[str] = mapped_column(String(64), nullable=False)
    base_prestige_gravity: Mapped[float] = mapped_column(Float, nullable=False, default=100.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class RegionalLandmarkInfluenceORM(Base):
    __tablename__ = "regional_landmark_influence"
    __table_args__ = (
        Index("uq_landmark_sect_snapshot", "landmark_id", "sect_id", "snapshot_id", unique=True),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    landmark_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("regional_landmarks.id", ondelete="CASCADE"),
        nullable=False,
    )
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"), nullable=False
    )
    snapshot_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("seasonal_realm_snapshots.id", ondelete="CASCADE"),
        nullable=False,
    )
    share_percentage: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    calculated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SeasonalRealmSnapshotORM(Base):
    __tablename__ = "seasonal_realm_snapshots"
    __table_args__ = (
        UniqueConstraint("simulation_day", name="seasonal_realm_snapshots_simulation_day_key"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    simulation_day: Mapped[int] = mapped_column(Integer, nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    season: Mapped[str] = mapped_column(String(16), nullable=False)
    sect_records: Mapped[list[Any]] = mapped_column(JSONB, nullable=False, default=list)
    landmark_influence_maps: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    major_milestone_headlines: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    realm_chronicle: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )


class NpcSectDecisionORM(Base):
    __tablename__ = "npc_sect_decisions"
    __table_args__ = (
        Index(
            "uq_npc_decision_sect_day", "npc_sect_id", "target_sect_id", "simulation_day",
            unique=True,
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    npc_sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("rival_sects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    target_sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    simulation_day: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    decision_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    pressure_score: Mapped[float] = mapped_column(Float, nullable=False)
    signals: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    canonical_event_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("events.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
