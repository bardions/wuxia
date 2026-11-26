"""SkillMutation ORM model."""

import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import Enum as PgEnum
from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from wuxia.domain.agents.models import MutationTrigger
from wuxia.infrastructure.database.base import Base

if TYPE_CHECKING:
    from wuxia.infrastructure.database.orm.agent_skill_mutations import AgentSkillMutationORM
    from wuxia.infrastructure.database.orm.skills import SkillORM


class SkillMutationORM(Base):
    __tablename__ = "skill_mutations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    skill_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    unlock_level: Mapped[int] = mapped_column(Integer, nullable=False)
    trigger: Mapped[MutationTrigger] = mapped_column(
        PgEnum(
            MutationTrigger,
            name="mutation_trigger",
            create_type=False,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    modifiers: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)

    skill: Mapped["SkillORM"] = relationship("SkillORM", back_populates="mutations")
    agent_skill_states: Mapped[list["AgentSkillMutationORM"]] = relationship(
        "AgentSkillMutationORM", back_populates="mutation", cascade="all, delete-orphan"
    )
