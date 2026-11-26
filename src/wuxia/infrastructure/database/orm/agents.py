"""Agent ORM model."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, Float, ForeignKey, String, UniqueConstraint
from sqlalchemy import Enum as PgEnum
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from wuxia.domain.agents.models import CultivationStage
from wuxia.infrastructure.database.base import Base

if TYPE_CHECKING:
    from wuxia.infrastructure.database.orm.agent_skills import AgentSkillORM
    from wuxia.infrastructure.database.orm.events import EventParticipantORM
    from wuxia.infrastructure.database.orm.memories import MemoryORM
    from wuxia.infrastructure.database.orm.relationships import RelationshipORM
    from wuxia.infrastructure.database.orm.sects import SectORM


class AgentORM(Base):
    __tablename__ = "agents"
    __table_args__ = (UniqueConstraint("sect_id", "name", name="uq_agents_sect_id_name"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    cultivation_stage: Mapped[CultivationStage] = mapped_column(
        PgEnum(
            CultivationStage,
            name="cultivation_stage",
            create_type=False,
            native_enum=False,
            create_constraint=False,
            length=32,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    qi_affinity: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    loyalty: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    # JSONB: flexible sub-documents, schema-evolved without migrations
    traits: Mapped[list[Any]] = mapped_column(JSONB, nullable=False, default=list)
    goals: Mapped[list[Any]] = mapped_column(JSONB, nullable=False, default=list)
    # Structured CharacterIdentity; `name` stays as its formal form until a contract phase.
    identity: Mapped[dict[str, object] | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    sect: Mapped["SectORM"] = relationship("SectORM", back_populates="agents")
    agent_skills: Mapped[list["AgentSkillORM"]] = relationship(
        "AgentSkillORM", back_populates="agent", cascade="all, delete-orphan"
    )
    memories: Mapped[list["MemoryORM"]] = relationship(
        "MemoryORM", back_populates="agent", cascade="all, delete-orphan"
    )
    outgoing_relationships: Mapped[list["RelationshipORM"]] = relationship(
        "RelationshipORM",
        foreign_keys="RelationshipORM.source_agent_id",
        back_populates="source_agent",
        cascade="all, delete-orphan",
    )
    incoming_relationships: Mapped[list["RelationshipORM"]] = relationship(
        "RelationshipORM",
        foreign_keys="RelationshipORM.target_agent_id",
        back_populates="target_agent",
        cascade="all, delete-orphan",
    )
    event_participations: Mapped[list["EventParticipantORM"]] = relationship(
        "EventParticipantORM", back_populates="agent", cascade="all, delete-orphan"
    )
