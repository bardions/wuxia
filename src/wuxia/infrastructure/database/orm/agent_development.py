"""Persisted, event-attributed character development."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    PrimaryKeyConstraint,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.schema import conv

from wuxia.domain.agents.character_development import ATTRIBUTE_WISDOM
from wuxia.infrastructure.database.base import Base


class AgentAttributeStateORM(Base):
    __tablename__ = "agent_attribute_states"
    __table_args__ = (
        PrimaryKeyConstraint("agent_id", "attribute_key", name="pk_agent_attribute_states"),
        CheckConstraint(
            f"attribute_key = '{ATTRIBUTE_WISDOM}'",
            name=conv("ck_agent_attribute_states_supported_key"),
        ),
        CheckConstraint(
            "current_value >= 0 AND current_value <= 100",
            name=conv("ck_agent_attribute_states_value_range"),
        ),
    )

    agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "agents.id",
            name="fk_agent_attribute_states_agent",
            ondelete="CASCADE",
        ),
        primary_key=True,
    )
    attribute_key: Mapped[str] = mapped_column(String(32), primary_key=True)
    current_value: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(tz=UTC),
        onupdate=lambda: datetime.now(tz=UTC),
        server_default=func.now(),
    )


class AgentAttributeGrowthORM(Base):
    __tablename__ = "agent_attribute_growth_records"
    __table_args__ = (
        CheckConstraint(
            f"attribute_key = '{ATTRIBUTE_WISDOM}'",
            name=conv("ck_agent_attribute_growth_records_supported_key"),
        ),
        CheckConstraint(
            "previous_value >= 0 AND previous_value < 100",
            name=conv("ck_agent_attribute_growth_records_previous_range"),
        ),
        CheckConstraint(
            "gained_value > 0 AND new_value <= 100 AND new_value = previous_value + gained_value",
            name=conv("ck_agent_attribute_growth_records_value_transition"),
        ),
        UniqueConstraint(
            "source_action_id",
            "attribute_key",
            name="uq_agent_attribute_growth_source",
        ),
        PrimaryKeyConstraint(name="pk_agent_attribute_growth_records"),
        Index(
            "ix_agent_attribute_growth_agent_created",
            "agent_id",
            "created_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "agents.id",
            name="fk_agent_attribute_growth_records_agent",
            ondelete="CASCADE",
        ),
        nullable=False,
    )
    attribute_key: Mapped[str] = mapped_column(String(32), nullable=False)
    source_action_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "sect_action_idempotency.id",
            name="fk_agent_attribute_growth_action",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )
    source_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "events.id",
            name="fk_agent_attribute_growth_event",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )
    previous_value: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    gained_value: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    new_value: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    ruleset_version: Mapped[str] = mapped_column(String(64), nullable=False)
    source_occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(tz=UTC),
        server_default=func.now(),
    )
