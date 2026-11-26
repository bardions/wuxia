"""Daily chronicle and agent journal ORM models."""

from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    false,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from wuxia.infrastructure.database.base import Base


class DailyChronicleORM(Base):
    __tablename__ = "daily_chronicles"
    __table_args__ = (UniqueConstraint("run_id", name="uq_daily_chronicles_run_id"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("daily_simulation_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    simulation_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    narrative: Mapped[str] = mapped_column(Text, nullable=False)
    style: Mapped[str] = mapped_column(String(32), nullable=False)
    locale: Mapped[str] = mapped_column(String(16), nullable=False)
    used_fallback: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    word_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    prompt_tokens: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    completion_tokens: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    model_deployment: Mapped[str | None] = mapped_column(String(120), nullable=True)
    generation_mode: Mapped[str] = mapped_column(
        String(32), nullable=False, default="llm", server_default="llm"
    )
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )

    journals: Mapped[list[AgentJournalORM]] = relationship(
        "AgentJournalORM", back_populates="chronicle", cascade="all, delete-orphan"
    )


class AgentJournalORM(Base):
    __tablename__ = "agent_journals"
    __table_args__ = (UniqueConstraint("run_id", "agent_id", name="uq_agent_journals_run_agent"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    chronicle_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("daily_chronicles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("daily_simulation_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    linked_event_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("events.id", ondelete="SET NULL"),
        nullable=True,
    )
    entry_text: Mapped[str] = mapped_column(Text, nullable=False)
    word_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )

    chronicle: Mapped[DailyChronicleORM] = relationship(
        "DailyChronicleORM", back_populates="journals"
    )
