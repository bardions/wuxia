"""Story chain ORM model: scheduled future beats produced by past events."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy import Enum as PgEnum
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.schema import conv

from wuxia.domain.events.models import EventType
from wuxia.infrastructure.database.base import Base
from wuxia.infrastructure.database.orm.types import UTCNaiveDateTime


class StoryEventChainORM(Base):
    __tablename__ = "story_event_chains"
    __table_args__ = (
        UniqueConstraint(
            "root_event_id",
            "initiator_agent_id",
            "target_agent_id",
            "step_kind",
            name="uq_story_chain_unique_step",
        ),
        UniqueConstraint("produced_event_id", name="story_event_chains_produced_event_id_key"),
        Index("ix_story_event_chains_schedule", "status", "scheduled_for"),
        CheckConstraint(
            "initiator_agent_id <> target_agent_id", name=conv("ck_story_event_chains_no_self")
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    chain_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    root_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    initiator_agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False
    )
    target_agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False
    )
    step_kind: Mapped[str] = mapped_column(String(40), nullable=False)
    event_type: Mapped[EventType] = mapped_column(
        PgEnum(
            EventType,
            name="event_type",
            create_type=False,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    scheduled_for: Mapped[datetime] = mapped_column(UTCNaiveDateTime(), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    produced_event_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("events.id", ondelete="SET NULL"), nullable=True
    )
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_retries: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    created_at: Mapped[datetime] = mapped_column(UTCNaiveDateTime(), nullable=False)
    processed_at: Mapped[datetime | None] = mapped_column(UTCNaiveDateTime(), nullable=True)
    last_error: Mapped[str | None] = mapped_column(String(500), nullable=True)
