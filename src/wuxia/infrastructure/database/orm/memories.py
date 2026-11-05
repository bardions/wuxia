"""Memory ORM model."""

import uuid
from datetime import date, datetime

from sqlalchemy import Enum as PgEnum
from sqlalchemy import Date, Float, ForeignKey, Integer, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from wuxia.domain.agents.models import MemoryType
from wuxia.infrastructure.database.base import Base


class MemoryORM(Base):
    __tablename__ = "memories"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("events.id", ondelete="SET NULL"), nullable=True, index=True
    )
    source_event_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True, index=True
    )
    memory_type: Mapped[MemoryType] = mapped_column(
        PgEnum(
            MemoryType,
            name="memory_type",
            create_type=False,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    importance: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    emotional_weight: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    replay_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    simulation_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    timestamp: Mapped[datetime] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(nullable=True)
    last_recalled_at: Mapped[datetime | None] = mapped_column(nullable=True)

    agent: Mapped["AgentORM"] = relationship("AgentORM", back_populates="memories")  # noqa: F821
    event: Mapped["EventORM | None"] = relationship("EventORM", back_populates="memories")  # noqa: F821
