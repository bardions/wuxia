"""Activity ORM model — player physical input converted to raw Qi."""
import uuid
from datetime import datetime
from sqlalchemy import Float, ForeignKey, Enum as PgEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID

from wuxia.infrastructure.database.base import Base
from wuxia.domain.activity.models import ActivityType


class ActivityORM(Base):
    __tablename__ = "activities"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    player_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("players.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    activity_type: Mapped[ActivityType] = mapped_column(
        PgEnum(
            ActivityType,
            name="activity_type",
            create_type=False,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    magnitude: Mapped[float] = mapped_column(Float, nullable=False)
    raw_qi: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    recorded_at: Mapped[datetime] = mapped_column(nullable=False, index=True)

    player: Mapped["PlayerORM"] = relationship("PlayerORM", back_populates="activities")  # noqa: F821
    sect: Mapped["SectORM"] = relationship("SectORM", back_populates="activities")  # noqa: F821
