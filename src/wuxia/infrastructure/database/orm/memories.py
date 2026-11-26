"""Memory ORM model."""

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import Date, Float, ForeignKey, Index, Integer, Text, text
from sqlalchemy import Enum as PgEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from wuxia.domain.agents.models import MemoryType
from wuxia.infrastructure.database.base import Base
from wuxia.infrastructure.database.orm.types import UTCNaiveDateTime

if TYPE_CHECKING:
    from wuxia.infrastructure.database.orm.agents import AgentORM
    from wuxia.infrastructure.database.orm.events import EventORM


class MemoryORM(Base):
    __tablename__ = "memories"
    __table_args__ = (
        Index("ix_memories_timestamp", text("timestamp DESC")),
        Index("ix_memories_sect_simulation_date", "simulation_date", "agent_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False
    )
    event_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("events.id", ondelete="SET NULL"), nullable=True
    )
    source_event_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True, index=True
    )
    memory_type: Mapped[MemoryType] = mapped_column(
        PgEnum(
            MemoryType,
            name="memory_type",
            create_type=False,
            native_enum=False,
            create_constraint=False,
            length=32,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    importance: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    emotional_weight: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    replay_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    simulation_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(UTCNaiveDateTime(), nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCNaiveDateTime(), nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(UTCNaiveDateTime(), nullable=True)
    last_recalled_at: Mapped[datetime | None] = mapped_column(UTCNaiveDateTime(), nullable=True)

    agent: Mapped["AgentORM"] = relationship("AgentORM", back_populates="memories")
    event: Mapped["EventORM | None"] = relationship("EventORM", back_populates="memories")
