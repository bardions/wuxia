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
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.schema import conv

from wuxia.domain.agents.character_development import (
    ATTRIBUTE_DISCOVERY,
    ATTRIBUTE_EXPLORATION,
    ATTRIBUTE_PERCEPTION,
    ATTRIBUTE_WISDOM,
)
from wuxia.domain.agents.physical_challenge import ATTRIBUTE_STRENGTH
from wuxia.domain.agents.survival_retreat import ATTRIBUTE_SURVIVAL
from wuxia.infrastructure.database.base import Base


class AgentAttributeStateORM(Base):
    __tablename__ = "agent_attribute_states"
    __table_args__ = (
        PrimaryKeyConstraint("agent_id", "attribute_key", name="pk_agent_attribute_states"),
        CheckConstraint(
            "attribute_key IN "
            f"('{ATTRIBUTE_WISDOM}', '{ATTRIBUTE_DISCOVERY}', '{ATTRIBUTE_EXPLORATION}', "
            f"'{ATTRIBUTE_PERCEPTION}', '{ATTRIBUTE_SURVIVAL}', '{ATTRIBUTE_STRENGTH}')",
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
            "attribute_key IN "
            f"('{ATTRIBUTE_WISDOM}', '{ATTRIBUTE_DISCOVERY}', '{ATTRIBUTE_EXPLORATION}', "
            f"'{ATTRIBUTE_PERCEPTION}', '{ATTRIBUTE_SURVIVAL}', '{ATTRIBUTE_STRENGTH}')",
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
        CheckConstraint(
            "(attribute_key = 'wisdom' AND source_action_id IS NOT NULL) "
            "OR (attribute_key IN "
            "('discovery', 'exploration', 'perception', 'survival', 'strength') "
            "AND source_action_id IS NULL)",
            name=conv("ck_agent_attribute_growth_source_identity"),
        ),
        UniqueConstraint(
            "source_action_id",
            "attribute_key",
            name="uq_agent_attribute_growth_source",
        ),
        Index(
            "uq_agent_attribute_growth_agent_attribute_event",
            "agent_id",
            "attribute_key",
            "source_event_id",
            unique=True,
            postgresql_where=text("source_action_id IS NULL"),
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
        nullable=True,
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
