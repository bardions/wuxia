"""Relationship change ledger for story opportunity generation."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, Integer, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, validates
from sqlalchemy.schema import conv

from wuxia.infrastructure.database.base import Base
from wuxia.infrastructure.database.orm.types import UTCNaiveDateTime


class RelationshipChangeORM(Base):
    __tablename__ = "relationship_changes"
    __table_args__ = (
        Index("ix_relationship_changes_event_id", "relationship_event_id"),
        Index("ix_relationship_changes_occurred_at", text("occurred_at DESC")),
        Index(
            "ix_relationship_changes_simulation_date",
            "sect_id",
            "simulation_date",
            "relationship_event_id",
        ),
        CheckConstraint(
            "source_agent_id <> target_agent_id", name=conv("ck_relationship_changes_no_self")
        ),
        CheckConstraint(
            "score_before BETWEEN -100 AND 100", name=conv("ck_relationship_changes_score_before")
        ),
        CheckConstraint(
            "score_after BETWEEN -100 AND 100", name=conv("ck_relationship_changes_score_after")
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    relationship_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    interaction_kind: Mapped[str] = mapped_column(String(40), nullable=False)
    score_before: Mapped[int] = mapped_column(Integer, nullable=False)
    score_after: Mapped[int] = mapped_column(Integer, nullable=False)
    delta: Mapped[int] = mapped_column(Integer, nullable=False)
    old_type: Mapped[str] = mapped_column(String(40), nullable=False)
    new_type: Mapped[str] = mapped_column(String(40), nullable=False)
    story_hook: Mapped[str] = mapped_column(String(240), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(UTCNaiveDateTime(), nullable=False)
    simulation_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    @validates("occurred_at")
    def normalize_occurred_at(self, _key: str, value: datetime) -> datetime:
        if value.tzinfo is not None:
            return value.astimezone(UTC).replace(tzinfo=None)
        return value
