"""AgentSkill junction ORM model."""
import uuid
from datetime import datetime
from sqlalchemy import Integer, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID

from wuxia.infrastructure.database.base import Base


class AgentSkillORM(Base):
    __tablename__ = "agent_skills"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    skill_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("skills.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    level: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    xp: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    acquired_at: Mapped[datetime] = mapped_column(nullable=False)

    agent: Mapped["AgentORM"] = relationship("AgentORM", back_populates="agent_skills")  # noqa: F821
    skill: Mapped["SkillORM"] = relationship("SkillORM", back_populates="agent_skills")  # noqa: F821
    mutations: Mapped[list["AgentSkillMutationORM"]] = relationship(  # noqa: F821
        "AgentSkillMutationORM", back_populates="agent_skill", cascade="all, delete-orphan"
    )
