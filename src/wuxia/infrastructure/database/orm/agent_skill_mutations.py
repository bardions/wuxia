"""AgentSkillMutation state ORM model."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from wuxia.infrastructure.database.base import Base

if TYPE_CHECKING:
    from wuxia.infrastructure.database.orm.agent_skills import AgentSkillORM
    from wuxia.infrastructure.database.orm.skill_mutations import SkillMutationORM


class AgentSkillMutationORM(Base):
    __tablename__ = "agent_skill_mutations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_skill_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agent_skills.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    mutation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("skill_mutations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    unlocked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    unlocked_at: Mapped[datetime | None] = mapped_column(nullable=True)

    agent_skill: Mapped["AgentSkillORM"] = relationship("AgentSkillORM", back_populates="mutations")  # noqa: F821
    mutation: Mapped["SkillMutationORM"] = relationship(
        "SkillMutationORM", back_populates="agent_skill_states"
    )  # noqa: F821
