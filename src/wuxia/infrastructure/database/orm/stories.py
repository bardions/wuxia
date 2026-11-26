"""Story ORM model — LLM-generated narrative, one per event."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from wuxia.infrastructure.database.base import Base
from wuxia.infrastructure.database.orm.types import UTCNaiveDateTime

if TYPE_CHECKING:
    from wuxia.infrastructure.database.orm.sects import SectORM


class StoryORM(Base):
    __tablename__ = "stories"
    __table_args__ = (UniqueConstraint("event_id", name="uq_stories_event_id"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    narrative: Mapped[str] = mapped_column(Text, nullable=False)
    prompt_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completion_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    model_deployment: Mapped[str] = mapped_column(String(120), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(
        UTCNaiveDateTime(), nullable=False, index=True
    )

    sect: Mapped["SectORM"] = relationship("SectORM", back_populates="stories")
