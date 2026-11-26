"""AgentSkill junction ORM model."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from wuxia.infrastructure.database.base import Base

if TYPE_CHECKING:
    from wuxia.infrastructure.database.orm.agent_skill_mutations import AgentSkillMutationORM
    from wuxia.infrastructure.database.orm.agents import AgentORM
    from wuxia.infrastructure.database.orm.skills import SkillORM


class AgentSkillORM(Base):
    __tablename__ = "agent_skills"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    skill_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True
    )
    level: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    xp: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    acquired_at: Mapped[datetime] = mapped_column(nullable=False)

    agent: Mapped["AgentORM"] = relationship("AgentORM", back_populates="agent_skills")
    skill: Mapped["SkillORM"] = relationship("SkillORM", back_populates="agent_skills")
    mutations: Mapped[list["AgentSkillMutationORM"]] = relationship(
        "AgentSkillMutationORM", back_populates="agent_skill", cascade="all, delete-orphan"
    )
