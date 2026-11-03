"""Agent ORM model."""

import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, Float, ForeignKey, String
from sqlalchemy import Enum as PgEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from wuxia.domain.agents.models import CultivationStage
from wuxia.infrastructure.database.base import Base


class AgentORM(Base):
    __tablename__ = "agents"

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
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    qi_affinity: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    loyalty: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    # JSONB: flexible sub-documents, schema-evolved without migrations
    traits: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    goals: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    # Structured CharacterIdentity; `name` stays as its formal form until a contract phase.
    identity: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    sect: Mapped["SectORM"] = relationship("SectORM", back_populates="agents")  # noqa: F821
    agent_skills: Mapped[list["AgentSkillORM"]] = relationship(  # noqa: F821
        "AgentSkillORM", back_populates="agent", cascade="all, delete-orphan"
    )
    memories: Mapped[list["MemoryORM"]] = relationship(  # noqa: F821
        "MemoryORM", back_populates="agent", cascade="all, delete-orphan"
    )
    outgoing_relationships: Mapped[list["RelationshipORM"]] = relationship(  # noqa: F821
        "RelationshipORM",
        foreign_keys="RelationshipORM.source_agent_id",
        back_populates="source_agent",
        cascade="all, delete-orphan",
    )
    incoming_relationships: Mapped[list["RelationshipORM"]] = relationship(  # noqa: F821
        "RelationshipORM",
        foreign_keys="RelationshipORM.target_agent_id",
        back_populates="target_agent",
        cascade="all, delete-orphan",
    )
    event_participations: Mapped[list["EventParticipantORM"]] = relationship(  # noqa: F821
        "EventParticipantORM", back_populates="agent", cascade="all, delete-orphan"
    )
