"""Player ORM model."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Index, String, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from wuxia.infrastructure.database.base import Base

if TYPE_CHECKING:
    from wuxia.infrastructure.database.orm.activities import ActivityORM
    from wuxia.infrastructure.database.orm.sects import SectORM


class PlayerORM(Base):
    __tablename__ = "players"
    __table_args__ = (
        UniqueConstraint("username", name="uq_players_username"),
        UniqueConstraint("email", name="uq_players_email"),
        Index("uq_players_email_lower", text("lower(email)"), unique=True),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_active_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    arrival_letter_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    sects: Mapped[list["SectORM"]] = relationship(
        "SectORM", back_populates="player", cascade="all, delete-orphan"
    )
    activities: Mapped[list["ActivityORM"]] = relationship(
        "ActivityORM", back_populates="player", cascade="all, delete-orphan"
    )
