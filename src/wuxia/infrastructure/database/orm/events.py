"""Event and EventParticipant ORM models."""

import uuid
from datetime import UTC, date, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import Date, Float, ForeignKey, Index, Integer
from sqlalchemy import Enum as PgEnum
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from wuxia.domain.events.models import EventParticipantRole, EventType
from wuxia.infrastructure.database.base import Base
from wuxia.infrastructure.database.orm.types import UTCNaiveDateTime

if TYPE_CHECKING:
    from wuxia.infrastructure.database.orm.agents import AgentORM
    from wuxia.infrastructure.database.orm.memories import MemoryORM
    from wuxia.infrastructure.database.orm.sects import SectORM
    from wuxia.infrastructure.database.orm.stories import StoryORM


class EventORM(Base):
    __tablename__ = "events"
    __table_args__ = (
        Index("ix_events_simulation_date", "sect_id", "simulation_date"),
        Index(
            "ix_events_canonical_chronology", "sect_id", "simulation_date", "stream_version", "id"
        ),
        Index("ix_events_source_chronology", "sect_id", "simulation_date", "id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_type: Mapped[EventType] = mapped_column(
        PgEnum(
            EventType,
            name="event_type",
            create_type=False,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    severity: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    context: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    occurred_at: Mapped[datetime] = mapped_column(UTCNaiveDateTime(), nullable=False, index=True)
    stream_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    simulation_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    stream_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    story_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("stories.id", ondelete="SET NULL", use_alter=True, name="fk_events_story_id"),
        nullable=True,
    )

    sect: Mapped["SectORM"] = relationship("SectORM", back_populates="events")
    story: Mapped["StoryORM | None"] = relationship(
        "StoryORM",
        foreign_keys=[story_id],
        uselist=False,
    )
    participants: Mapped[list["EventParticipantORM"]] = relationship(
        "EventParticipantORM", back_populates="event", cascade="all, delete-orphan"
    )
    memories: Mapped[list["MemoryORM"]] = relationship(
        "MemoryORM", back_populates="event"
    )

    @validates("occurred_at")
    def normalize_occurred_at(self, _key: str, value: datetime) -> datetime:
        if value.tzinfo is not None:
            return value.astimezone(UTC).replace(tzinfo=None)
        return value


class EventParticipantORM(Base):
    __tablename__ = "event_participants"

    event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("events.id", ondelete="CASCADE"), primary_key=True
    )
    agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agents.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    )
    role: Mapped[EventParticipantRole] = mapped_column(
        PgEnum(
            EventParticipantRole,
            name="event_participant_role",
            create_type=False,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )

    event: Mapped[EventORM] = relationship("EventORM", back_populates="participants")
    agent: Mapped["AgentORM"] = relationship("AgentORM", back_populates="event_participations")
