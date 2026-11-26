"""Persist player-selected expedition inputs before deterministic resolution exists."""

import uuid
from datetime import datetime

from sqlalchemy import JSON, CheckConstraint, DateTime, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.schema import conv

from wuxia.infrastructure.database.base import Base


class ExpeditionSubmissionORM(Base):
    __tablename__ = "expedition_submissions"
    __table_args__ = (
        UniqueConstraint(
            "player_id", "idempotency_key", name="uq_expedition_submissions_player_key"
        ),
        Index("ix_expedition_submissions_resolution_event", "resolution_event_id"),
        CheckConstraint(
            "strategy IN ('split', 'grouped')", name=conv("ck_expedition_submissions_strategy")
        ),
        CheckConstraint(
            "status IN ('submitted', 'rejected')", name=conv("ck_expedition_submissions_status")
        ),
        CheckConstraint(
            "resolution_status IN ('pending', 'resolved')",
            name=conv("ck_expedition_submissions_resolution"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    player_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("players.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    site_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("historical_sites.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    leader_agent_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    member_agent_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    strategy: Mapped[str] = mapped_column(String(16), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(160), nullable=False)
    request_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="submitted")
    resolution_status: Mapped[str] = mapped_column(String(24), nullable=False, default="pending")
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    outcome: Mapped[dict[str, object] | None] = mapped_column(JSON, nullable=True)
    resolution_event_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )
    discovery_event_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    resolution_blockers: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolution_attempted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
