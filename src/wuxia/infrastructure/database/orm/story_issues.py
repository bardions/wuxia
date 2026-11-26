from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.schema import conv

from wuxia.infrastructure.database.base import Base


class StoryIssueThreadORM(Base):
    __tablename__ = "story_issue_threads"
    __table_args__ = (
        CheckConstraint(
            "status IN ('open', 'active', 'escalating', 'dormant', 'resolved', 'superseded')",
            name=conv("story_issue_threads_status_check"),
        ),
        Index(
            "ix_story_issue_threads_select",
            "sect_id",
            text("human_stakes DESC"),
            text("consequence_visibility DESC"),
            text("relationship_impact DESC"),
            text("continuity DESC"),
            text("novelty DESC"),
            text("last_advanced_simulation_date DESC"),
            "root_event_id",
            postgresql_where=text("status IN ('open', 'active', 'escalating')"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    root_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    latest_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    unresolved_question: Mapped[str | None] = mapped_column(Text, nullable=True)
    unresolved_consequence_event_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("events.id", ondelete="SET NULL"), nullable=True
    )
    opened_simulation_date: Mapped[date] = mapped_column(Date, nullable=False)
    last_advanced_simulation_date: Mapped[date] = mapped_column(Date, nullable=False)
    superseded_by_thread_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("story_issue_threads.id", ondelete="SET NULL"), nullable=True
    )
    human_stakes: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    consequence_visibility: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    relationship_impact: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    continuity: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    novelty: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class StoryIssueThreadEventORM(Base):
    __tablename__ = "story_issue_thread_events"
    __table_args__ = (
        Index("ix_story_issue_thread_events_event", "event_id", "thread_id"),
        CheckConstraint(
            "transition IN ('open', 'advance', 'escalate', 'resolve', 'supersede')",
            name=conv("story_issue_thread_events_transition_check"),
        ),
    )

    thread_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("story_issue_threads.id", ondelete="CASCADE"),
        primary_key=True,
    )
    event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("events.id", ondelete="CASCADE"), primary_key=True
    )
    transition: Mapped[str] = mapped_column(String(16), nullable=False)
    simulation_date: Mapped[date] = mapped_column(Date, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class StoryIssueParticipantORM(Base):
    __tablename__ = "story_issue_participants"
    __table_args__ = (
        Index(
            "ix_story_issue_participants_recent",
            "thread_id",
            text("last_occurred_at DESC"),
            "agent_id",
        ),
        Index(
            "ix_story_issue_participants_agent_thread",
            "agent_id",
            "thread_id",
        ),
    )

    thread_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("story_issue_threads.id", ondelete="CASCADE"),
        primary_key=True,
    )
    agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), primary_key=True
    )
    last_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    last_occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")