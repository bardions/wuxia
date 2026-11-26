"""Historical site ORM model; nullable resolution profile keeps legacy sites unresolved."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.schema import conv

from wuxia.infrastructure.database.base import Base


class HistoricalSiteORM(Base):
    __tablename__ = "historical_sites"
    __table_args__ = (
        UniqueConstraint(
            "source_event_id",
            "site_kind",
            "source_subject_id",
            name="uq_historical_sites_replay_key",
        ),
        CheckConstraint(
            "visibility_scope IN ('private', 'regional', 'world')",
            name=conv("ck_historical_sites_visibility"),
        ),
        CheckConstraint(
            "visibility_scope <> 'private' OR origin_sect_id IS NOT NULL",
            name=conv("ck_historical_sites_private_has_owner"),
        ),
        CheckConstraint(
            "lifecycle_state IN ('active', 'declining', 'ruined', 'lost', 'recovered')",
            name=conv("ck_historical_sites_lifecycle_state"),
        ),
        CheckConstraint(
            "origin_family IN ('disaster', 'discovery', 'collapse', 'war', 'migration')",
            name=conv("ck_historical_sites_origin_family"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), nullable=False, index=True
    )
    site_kind: Mapped[str] = mapped_column(String(64), nullable=False)
    origin_family: Mapped[str] = mapped_column(String(24), nullable=False, default="disaster")
    source_subject_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    region_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    origin_sect_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="SET NULL"), nullable=True, index=True
    )
    visibility_scope: Mapped[str] = mapped_column(String(16), nullable=False, default="private")
    lifecycle_state: Mapped[str] = mapped_column(String(32), nullable=False, default="ruined")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    resolution_profile: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    last_transition_event_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
