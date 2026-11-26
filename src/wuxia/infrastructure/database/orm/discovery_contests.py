"""Durable interpretation candidates, source citations, and contest outcomes."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.schema import conv

from wuxia.infrastructure.database.base import Base


class DiscoveryContestORM(Base):
    __tablename__ = "discovery_contests"
    __table_args__ = (
        UniqueConstraint("discovery_id", name="uq_discovery_contest_discovery"),
        CheckConstraint("status IN ('open', 'resolved')", name=conv("ck_discovery_contest_status")),
        CheckConstraint(
            "outcome IS NULL OR outcome IN "
            "('consensus', 'permanent_dispute', 'schism', 'synthesis')",
            name=conv("ck_discovery_contest_outcome"),
        ),
        CheckConstraint("version >= 0", name=conv("ck_discovery_contest_version")),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    discovery_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lost_discoveries.id", ondelete="CASCADE"), nullable=False
    )
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="open", server_default="open"
    )
    outcome: Mapped[str | None] = mapped_column(String(32), nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    last_event_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class InterpretationCandidateORM(Base):
    __tablename__ = "interpretation_candidates"
    __table_args__ = (
        UniqueConstraint("contest_id", "candidate_key", name="uq_interpretation_candidate_key"),
        UniqueConstraint(
            "created_event_id", name="interpretation_candidates_created_event_id_key"
        ),
        CheckConstraint(
            "length(candidate_key) BETWEEN 1 AND 80", name=conv("ck_interpretation_candidate_key")
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    contest_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("discovery_contests.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    candidate_key: Mapped[str] = mapped_column(String(80), nullable=False)
    synthesized_from: Mapped[list[str]] = mapped_column(
        JSON, nullable=False, default=list, server_default=text("'[]'::json")
    )
    created_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class InterpretationEvidenceORM(Base):
    __tablename__ = "interpretation_evidence"
    __table_args__ = (
        UniqueConstraint(
            "candidate_id",
            "source_event_id",
            "evidence_kind",
            "polarity",
            name="uq_interpretation_evidence_citation",
        ),
        CheckConstraint(
            "evidence_kind IN "
            "('primary_record', 'verified_fragment', 'independent_record', 'witness_testimony')",
            name=conv("ck_interpretation_evidence_kind"),
        ),
        CheckConstraint(
            "polarity IN ('supports', 'contradicts')",
            name=conv("ck_interpretation_evidence_polarity"),
        ),
        CheckConstraint("weight BETWEEN 1 AND 3", name=conv("ck_interpretation_evidence_weight")),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    candidate_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("interpretation_candidates.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False, index=True
    )
    evidence_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    polarity: Mapped[str] = mapped_column(String(16), nullable=False)
    weight: Mapped[int] = mapped_column(Integer, nullable=False)


class DiscoveryContestResolutionORM(Base):
    __tablename__ = "discovery_contest_resolutions"
    __table_args__ = (
        CheckConstraint(
            "outcome IN ('consensus', 'permanent_dispute', 'schism', 'synthesis')",
            name=conv("ck_discovery_contest_resolution_outcome"),
        ),
    )

    event_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    contest_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("discovery_contests.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False, index=True
    )
    outcome: Mapped[str] = mapped_column(String(32), nullable=False)
    candidate_keys: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    component_candidate_keys: Mapped[list[str]] = mapped_column(
        JSON, nullable=False, default=list, server_default=text("'[]'::json")
    )
    evidence_event_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    scores: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    ruleset_version: Mapped[int] = mapped_column(Integer, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
