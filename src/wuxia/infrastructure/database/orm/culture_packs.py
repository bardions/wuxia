"""ORM models for culture packs and sect culture binding."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import JSON, Boolean, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from wuxia.infrastructure.database.base import Base


class CulturePackORM(Base):
    __tablename__ = "culture_packs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(String(128), nullable=False)
    default_locale: Mapped[str] = mapped_column(String(16), nullable=False)
    theme: Mapped[str] = mapped_column(String(64), nullable=False)
    lore_summary: Mapped[str] = mapped_column(Text, nullable=False)
    version: Mapped[str] = mapped_column(String(16), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(nullable=False, default=lambda: datetime.now(UTC))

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
    message_value: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(nullable=False, default=lambda: datetime.now(UTC))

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
    config_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    version: Mapped[str] = mapped_column(String(16), nullable=False)
    created_at: Mapped[datetime] = mapped_column(nullable=False, default=lambda: datetime.now(UTC))

    culture_pack: Mapped[CulturePackORM] = relationship("CulturePackORM", back_populates="configs")


class SectCultureORM(Base):
    __tablename__ = "sect_cultures"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sects.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    culture_pack_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("culture_packs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    locale_code: Mapped[str] = mapped_column(String(16), nullable=False, default="en-US")
    variant_seed: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(nullable=False, default=lambda: datetime.now(UTC))

    sect: Mapped["SectORM"] = relationship("SectORM", back_populates="culture")  # noqa: F821
    culture_pack: Mapped[CulturePackORM] = relationship(
        "CulturePackORM", back_populates="sect_cultures"
    )
