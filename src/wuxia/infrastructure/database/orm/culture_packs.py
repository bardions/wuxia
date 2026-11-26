"""ORM models for culture packs and sect culture binding."""

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
    true,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from wuxia.infrastructure.database.base import Base

if TYPE_CHECKING:
    from wuxia.infrastructure.database.orm.sects import SectORM


class CulturePackORM(Base):
    __tablename__ = "culture_packs"
    __table_args__ = (UniqueConstraint("slug", name="culture_packs_slug_key"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(64), nullable=False)
    display_name: Mapped[str] = mapped_column(String(128), nullable=False)
    default_locale: Mapped[str] = mapped_column(String(16), nullable=False)
    theme: Mapped[str] = mapped_column(String(64), nullable=False)
    lore_summary: Mapped[str] = mapped_column(Text, nullable=False)
    version: Mapped[str] = mapped_column(String(16), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=true()
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )

    localizations: Mapped[list["CultureLocalizationORM"]] = relationship(
        "CultureLocalizationORM",
        back_populates="culture_pack",
        cascade="all, delete-orphan",
    )
    configs: Mapped[list["CulturePackConfigORM"]] = relationship(
        "CulturePackConfigORM",
        back_populates="culture_pack",
        cascade="all, delete-orphan",
    )
    sect_cultures: Mapped[list["SectCultureORM"]] = relationship(
        "SectCultureORM",
        back_populates="culture_pack",
        cascade="all, delete-orphan",
    )


class CultureLocalizationORM(Base):
    __tablename__ = "culture_localizations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    culture_pack_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("culture_packs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    locale_code: Mapped[str] = mapped_column(String(16), nullable=False)
    message_key: Mapped[str] = mapped_column(String(128), nullable=False)
    message_value: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )

    __table_args__ = (
        UniqueConstraint(
            "culture_pack_id", "locale_code", "message_key", name="uq_culture_localization_key"
        ),
    )

    culture_pack: Mapped[CulturePackORM] = relationship(
        "CulturePackORM", back_populates="localizations"
    )


class CulturePackConfigORM(Base):
    __tablename__ = "culture_pack_config"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    culture_pack_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("culture_packs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    config_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    version: Mapped[str] = mapped_column(String(16), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )

    culture_pack: Mapped[CulturePackORM] = relationship("CulturePackORM", back_populates="configs")


class SectCultureORM(Base):
    __tablename__ = "sect_cultures"
    __table_args__ = (UniqueConstraint("sect_id", name="sect_cultures_sect_id_key"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sects.id", ondelete="CASCADE"),
        nullable=False,
    )
    culture_pack_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("culture_packs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    locale_code: Mapped[str] = mapped_column(
        String(16), nullable=False, default="en-US", server_default="en-US"
    )
    variant_seed: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )

    sect: Mapped["SectORM"] = relationship("SectORM", back_populates="culture")
    culture_pack: Mapped[CulturePackORM] = relationship(
        "CulturePackORM", back_populates="sect_cultures"
    )
