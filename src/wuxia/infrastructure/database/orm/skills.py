"""Skill master catalogue ORM model."""

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Enum as PgEnum
from sqlalchemy import Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from wuxia.domain.agents.models import SkillCategory
from wuxia.infrastructure.database.base import Base

if TYPE_CHECKING:
    from wuxia.infrastructure.database.orm.agent_skills import AgentSkillORM
    from wuxia.infrastructure.database.orm.skill_modifiers import SkillModifierORM
    from wuxia.infrastructure.database.orm.skill_mutations import SkillMutationORM


class SkillORM(Base):
    __tablename__ = "skills"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    category: Mapped[SkillCategory] = mapped_column(
        PgEnum(
            SkillCategory,
            name="skill_category",
            create_type=False,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    max_level: Mapped[int] = mapped_column(Integer, nullable=False, default=10)

    agent_skills: Mapped[list["AgentSkillORM"]] = relationship(
        "AgentSkillORM", back_populates="skill", cascade="all, delete-orphan"
    )
    base_modifiers: Mapped[list["SkillModifierORM"]] = relationship(
        "SkillModifierORM", back_populates="skill", cascade="all, delete-orphan"
    )
    mutations: Mapped[list["SkillMutationORM"]] = relationship(
        "SkillMutationORM", back_populates="skill", cascade="all, delete-orphan"
    )
