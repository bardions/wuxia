"""Qi allocation ORM model."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Float, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from wuxia.infrastructure.database.base import Base

if TYPE_CHECKING:
    from wuxia.infrastructure.database.orm.sects import SectORM


class QiAllocationORM(Base):
    __tablename__ = "qi_allocations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    qi_before: Mapped[float] = mapped_column(Float, nullable=False)
    qi_after: Mapped[float] = mapped_column(Float, nullable=False)
    reserve_qi: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    operations_qi: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    development_qi: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    agent_pool_qi: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    emergency_qi: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    note: Mapped[str | None] = mapped_column(String(255), nullable=True)
    allocated_at: Mapped[datetime] = mapped_column(nullable=False, index=True)

    sect: Mapped["SectORM"] = relationship("SectORM", back_populates="qi_allocations")
