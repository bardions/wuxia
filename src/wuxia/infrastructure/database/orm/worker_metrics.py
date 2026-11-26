"""Low-volume worker failure metrics; successful idle ticks are not stored."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.schema import conv

from wuxia.infrastructure.database.base import Base


class WorkerFailureTickORM(Base):
    __tablename__ = "worker_failure_ticks"
    __table_args__ = (
        CheckConstraint("failure_count > 0", name=conv("worker_failure_ticks_failure_count_check")),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    worker_id: Mapped[str] = mapped_column(String(120), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    failure_count: Mapped[int] = mapped_column(Integer, nullable=False)
