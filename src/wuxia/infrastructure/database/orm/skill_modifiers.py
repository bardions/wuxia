"""SkillModifier ORM model."""

import uuid

from sqlalchemy import Float, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from wuxia.infrastructure.database.base import Base


class SkillModifierORM(Base):
    __tablename__ = "skill_modifiers"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    skill_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True
    )
    stat: Mapped[str] = mapped_column(String(80), nullable=False)
    additive: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    multiplicative: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)

    skill: Mapped["SkillORM"] = relationship("SkillORM", back_populates="base_modifiers")  # noqa: F821
