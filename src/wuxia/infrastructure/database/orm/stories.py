"""Story ORM model — LLM-generated narrative, one per event."""
import uuid
from datetime import datetime
from sqlalchemy import Text, Integer, String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID

from wuxia.infrastructure.database.base import Base


class StoryORM(Base):
    __tablename__ = "stories"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("events.id", ondelete="CASCADE"),
        nullable=False, unique=True
    )
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    narrative: Mapped[str] = mapped_column(Text, nullable=False)
    prompt_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completion_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    model_deployment: Mapped[str] = mapped_column(String(120), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(nullable=False, index=True)

    sect: Mapped["SectORM"] = relationship("SectORM", back_populates="stories")  # noqa: F821
    event: Mapped["EventORM"] = relationship(  # noqa: F821
        "EventORM",
        back_populates="story",
        foreign_keys=[event_id],
        uselist=False,
    )
