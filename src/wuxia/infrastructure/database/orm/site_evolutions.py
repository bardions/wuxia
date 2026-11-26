"""Append-only canonical historical-site lifecycle projection."""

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
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.schema import conv

from wuxia.infrastructure.database.base import Base


class SiteEvolutionORM(Base):
    __tablename__ = "site_evolutions"
    __table_args__ = (
        UniqueConstraint("site_id", "source_event_id", "to_state", name="uq_site_evolution_replay"),
        UniqueConstraint("event_id", name="site_evolutions_event_id_key"),
        Index("ix_site_evolutions_simulation_date", "simulation_date", "site_id", "event_id"),
        CheckConstraint(
            "from_state IS NULL OR from_state IN "
            "('active', 'declining', 'ruined', 'lost', 'recovered')",
            name=conv("ck_site_evolution_from_state"),
        ),
        CheckConstraint(
            "to_state IN ('active', 'declining', 'ruined', 'lost', 'recovered')",
            name=conv("ck_site_evolution_to_state"),
        ),
        CheckConstraint(
            "source_family IN ('disaster', 'discovery', 'collapse', 'war', 'migration')",
            name=conv("ck_site_evolution_family"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    site_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("historical_sites.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False, index=True
    )
    event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False, index=True
    )
    from_state: Mapped[str | None] = mapped_column(String(16), nullable=True)
    to_state: Mapped[str] = mapped_column(String(16), nullable=False)
    source_family: Mapped[str] = mapped_column(String(24), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    site_version: Mapped[int] = mapped_column(Integer, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    simulation_date: Mapped[date | None] = mapped_column(Date, nullable=True)
