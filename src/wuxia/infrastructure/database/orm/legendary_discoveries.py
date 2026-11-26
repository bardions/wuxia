"""Legendary interpretations derived from cross-generation canonical history."""

import uuid
from datetime import datetime

from sqlalchemy import (
    JSON,
    CheckConstraint,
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


class LegendaryDiscoveryORM(Base):
    __tablename__ = "legendary_discoveries"
    __table_args__ = (
        UniqueConstraint("sect_id", "concept", name="uq_legendary_discovery_sect_concept"),
        CheckConstraint(
            "concept IN "
            "('creation', 'paradox', 'fate', 'infinity', 'origin', 'oblivion', 'rebirth')",
            name=conv("ck_legendary_discovery_concept"),
        ),
        CheckConstraint(
            "status IN ('insufficient', 'emergent', 'contested')",
            name=conv("ck_legendary_discovery_status"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    concept: Mapped[str] = mapped_column(String(24), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    evaluation_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False
    )
    generation_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    advantage_key: Mapped[str | None] = mapped_column(String(96), nullable=True)
    vulnerability_key: Mapped[str | None] = mapped_column(String(96), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class LegendaryEvidenceORM(Base):
    __tablename__ = "legendary_discovery_evidence"
    __table_args__ = (
        UniqueConstraint(
            "legendary_discovery_id",
            "source_event_id",
            "generation_id",
            "evidence_kind",
            "polarity",
            name="uq_legendary_discovery_evidence",
        ),
        Index("ix_legendary_evidence_discovery_id", "legendary_discovery_id"),
        Index("ix_legendary_evidence_source_event_id", "source_event_id"),
        CheckConstraint(
            "evidence_kind IN ('tradition', 'discovery', 'historical_scar', 'counter_evidence')",
            name=conv("ck_legendary_evidence_kind"),
        ),
        CheckConstraint(
            "polarity IN ('supports', 'contradicts')",
            name=conv("ck_legendary_evidence_polarity"),
        ),
        CheckConstraint(
            "(evidence_kind = 'counter_evidence' AND polarity = 'contradicts') OR "
            "(evidence_kind <> 'counter_evidence' AND polarity = 'supports')",
            name=conv("ck_legendary_evidence_polarity_kind"),
        ),
        CheckConstraint("weight BETWEEN 1 AND 2", name=conv("ck_legendary_evidence_weight")),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    legendary_discovery_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("legendary_discoveries.id", ondelete="CASCADE"),
        nullable=False,
    )
    source_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False
    )
    generation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    evidence_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    polarity: Mapped[str] = mapped_column(String(16), nullable=False)
    weight: Mapped[int] = mapped_column(Integer, nullable=False)


class LegendaryEvaluationORM(Base):
    __tablename__ = "legendary_discovery_evaluations"
    __table_args__ = (
        Index("ix_legendary_evaluations_discovery_id", "legendary_discovery_id"),
    )

    event_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    legendary_discovery_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("legendary_discoveries.id", ondelete="CASCADE"),
        nullable=False,
    )
    evidence_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    support_score: Mapped[int] = mapped_column(Integer, nullable=False)
    counter_score: Mapped[int] = mapped_column(Integer, nullable=False)
    evidence_event_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    generation_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    tradeoff: Mapped[dict[str, object] | None] = mapped_column(JSON, nullable=True)
    ruleset_version: Mapped[int] = mapped_column(Integer, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
