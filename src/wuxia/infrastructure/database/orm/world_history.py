"""Replay-safe world-history evidence and future-generation projections."""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from wuxia.infrastructure.database.base import Base


class WorldHistoryEvidenceORM(Base):
    __tablename__ = "world_history_evidence"
    __table_args__ = (
        UniqueConstraint(
            "source_event_id", "evidence_id", name="uq_world_history_evidence_source_id"
        ),
        CheckConstraint(
            "evidence_kind IN ('site', 'scar', 'fragment', 'legend', 'rediscovery', "
            "'tradition', 'counter_evidence')",
            name="ck_world_history_evidence_kind",
        ),
        CheckConstraint(
            "polarity IN ('supports', 'contradicts')", name="ck_world_history_evidence_polarity"
        ),
        CheckConstraint(
            "(evidence_kind = 'counter_evidence' AND polarity = 'contradicts') OR "
            "(evidence_kind <> 'counter_evidence' AND polarity = 'supports')",
            name="ck_world_history_polarity_kind",
        ),
        CheckConstraint("weight BETWEEN 1 AND 3", name="ck_world_history_evidence_weight"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    evidence_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    source_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False, index=True
    )
    entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    generation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    evidence_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    polarity: Mapped[str] = mapped_column(String(16), nullable=False)
    weight: Mapped[int] = mapped_column(Integer, nullable=False)
    created_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False, unique=True
    )
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    simulation_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)


class WorldHistoryLegacyORM(Base):
    __tablename__ = "world_history_legacy"
    __table_args__ = (
        UniqueConstraint("sect_id", "generation_id", name="uq_world_history_legacy_generation"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    generation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    source_generation_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    history_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    projection_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False, unique=True
    )
    projection: Mapped[dict] = mapped_column(JSON, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    simulation_date: Mapped[date | None] = mapped_column(Date, nullable=True)


class FutureGenerationImpactORM(Base):
    __tablename__ = "future_generation_impacts"
    __table_args__ = (
        UniqueConstraint("sect_id", "generation_id", name="uq_future_generation_impact"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    generation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    legacy_projection_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("world_history_legacy.id", ondelete="CASCADE"),
        nullable=False,
    )
    impact_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False, unique=True
    )
    history_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    available_options: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    vulnerabilities: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    source_event_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    ruleset_version: Mapped[int] = mapped_column(Integer, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    simulation_date: Mapped[date | None] = mapped_column(Date, nullable=True)
