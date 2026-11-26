"""Replay-safe world-history evidence and future-generation projections."""

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.schema import conv

from wuxia.infrastructure.database.base import Base


class WorldHistoryEvidenceORM(Base):
    __tablename__ = "world_history_evidence"
    __table_args__ = (
        UniqueConstraint(
            "source_event_id", "evidence_id", name="uq_world_history_evidence_source_id"
        ),
        UniqueConstraint(
            "created_event_id", name="world_history_evidence_created_event_id_key"
        ),
        Index("ix_world_history_evidence_sect_generation", "sect_id", "generation_id"),
        Index("ix_world_history_evidence_source_event", "source_event_id"),
        Index(
            "ix_world_history_evidence_simulation_date",
            "sect_id",
            "simulation_date",
            "source_event_id",
        ),
        CheckConstraint(
            "evidence_kind IN ('site', 'scar', 'fragment', 'legend', 'rediscovery', "
            "'tradition', 'counter_evidence')",
            name=conv("ck_world_history_evidence_kind"),
        ),
        CheckConstraint(
            "polarity IN ('supports', 'contradicts')",
            name=conv("ck_world_history_evidence_polarity"),
        ),
        CheckConstraint(
            "(evidence_kind = 'counter_evidence' AND polarity = 'contradicts') OR "
            "(evidence_kind <> 'counter_evidence' AND polarity = 'supports')",
            name=conv("ck_world_history_polarity_kind"),
        ),
        CheckConstraint("weight BETWEEN 1 AND 3", name=conv("ck_world_history_evidence_weight")),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"), nullable=False
    )
    evidence_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    source_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False
    )
    entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    generation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    evidence_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    polarity: Mapped[str] = mapped_column(String(16), nullable=False)
    weight: Mapped[int] = mapped_column(Integer, nullable=False)
    created_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False
    )
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    simulation_date: Mapped[date | None] = mapped_column(Date, nullable=True)


class WorldHistoryLegacyORM(Base):
    __tablename__ = "world_history_legacy"
    __table_args__ = (
        UniqueConstraint("sect_id", "generation_id", name="uq_world_history_legacy_generation"),
        UniqueConstraint(
            "projection_event_id", name="world_history_legacy_projection_event_id_key"
        ),
        Index("ix_world_history_legacy_sect", "sect_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"), nullable=False
    )
    generation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    source_generation_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    history_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    projection_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False
    )
    projection: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    simulation_date: Mapped[date | None] = mapped_column(Date, nullable=True)


class FutureGenerationImpactORM(Base):
    __tablename__ = "future_generation_impacts"
    __table_args__ = (
        UniqueConstraint("sect_id", "generation_id", name="uq_future_generation_impact"),
        UniqueConstraint(
            "impact_event_id", name="future_generation_impacts_impact_event_id_key"
        ),
        Index("ix_future_generation_impact_sect", "sect_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"), nullable=False
    )
    generation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    legacy_projection_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("world_history_legacy.id", ondelete="CASCADE"),
        nullable=False,
    )
    impact_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False
    )
    history_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    available_options: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    vulnerabilities: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    source_event_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    ruleset_version: Mapped[int] = mapped_column(Integer, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    simulation_date: Mapped[date | None] = mapped_column(Date, nullable=True)
