"""Current lifecycle projection for canonical sect discoveries."""

import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.schema import conv

from wuxia.infrastructure.database.base import Base

_STATES = (
    "'unknown', 'hypothesis', 'discovery', 'tradition', 'legacy',"
    " 'lost', 'fragmented', 'rediscovered'"
)


class LostDiscoveryORM(Base):
    __tablename__ = "lost_discoveries"
    __table_args__ = (
        UniqueConstraint("sect_id", "discovery_key", name="uq_lost_discovery_sect_key"),
        CheckConstraint(f"lifecycle_state IN ({_STATES})", name=conv("ck_lost_discovery_state")),
        CheckConstraint("version >= 0", name=conv("ck_lost_discovery_version")),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    discovery_key: Mapped[str] = mapped_column(String(160), nullable=False)
    discovery_kind: Mapped[str] = mapped_column(String(64), nullable=False)
    source_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False, index=True
    )
    lifecycle_state: Mapped[str] = mapped_column(
        String(16), nullable=False, default="unknown", server_default="unknown"
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    last_transition_event_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class DiscoveryTransitionORM(Base):
    __tablename__ = "discovery_transitions"
    __table_args__ = (
        UniqueConstraint(
            "discovery_id", "source_event_id", "to_state", name="uq_discovery_transition_replay"
        ),
        CheckConstraint(
            f"from_state IN ({_STATES})", name=conv("ck_discovery_transition_from_state")
        ),
        CheckConstraint(f"to_state IN ({_STATES})", name=conv("ck_discovery_transition_to_state")),
        CheckConstraint("version > 0", name=conv("ck_discovery_transition_version")),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    discovery_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("lost_discoveries.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False
    )
    from_state: Mapped[str] = mapped_column(String(16), nullable=False)
    to_state: Mapped[str] = mapped_column(String(16), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class DiscoveryFragmentORM(Base):
    __tablename__ = "discovery_fragments"
    __table_args__ = (
        UniqueConstraint(
            "discovery_id", "source_event_id", "fragment_key", name="uq_discovery_fragment_replay"
        ),
        CheckConstraint(
            "length(fragment_key) BETWEEN 1 AND 160", name=conv("ck_discovery_fragment_key")
        ),
        CheckConstraint(
            "content_digest ~ '^[0-9a-f]{64}$'", name=conv("ck_discovery_fragment_digest")
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    discovery_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("lost_discoveries.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False
    )
    fragment_key: Mapped[str] = mapped_column(String(160), nullable=False)
    fragment_kind: Mapped[str] = mapped_column(String(64), nullable=False)
    content_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class RecoveryEvidenceORM(Base):
    __tablename__ = "discovery_recovery_evidence"
    __table_args__ = (
        UniqueConstraint(
            "discovery_id",
            "source_event_id",
            "fragment_id",
            "evidence_kind",
            name="uq_discovery_recovery_evidence_replay",
        ),
        CheckConstraint(
            "evidence_kind IN ('verified_fragment', 'independent_record', 'witness_testimony')",
            name=conv("ck_discovery_recovery_evidence_kind"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    discovery_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("lost_discoveries.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False
    )
    fragment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("discovery_fragments.id", ondelete="RESTRICT"),
        nullable=False,
    )
    evidence_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
