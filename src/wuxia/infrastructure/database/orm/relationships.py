"""Relationship ORM model — directional agent-to-agent bonds."""
import uuid
from datetime import UTC, datetime

from sqlalchemy import CheckConstraint, ForeignKey, Integer, UniqueConstraint
from sqlalchemy import Enum as PgEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from wuxia.domain.agents.models import RelationshipType
from wuxia.infrastructure.database.base import Base


class RelationshipORM(Base):
    __tablename__ = "relationships"
    __table_args__ = (
        UniqueConstraint("source_agent_id", "target_agent_id", name="uq_relationships_direction"),
        CheckConstraint("source_agent_id <> target_agent_id", name="ck_relationships_no_self"),
        CheckConstraint("score BETWEEN -100 AND 100", name="ck_relationships_score_bounds"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    source_agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    target_agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    relationship_type: Mapped[RelationshipType] = mapped_column(
        PgEnum(
            RelationshipType,
            name="relationship_type",
            create_type=False,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    previous_type: Mapped[RelationshipType | None] = mapped_column(
        PgEnum(
            RelationshipType,
            name="relationship_type",
            create_type=False,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=True,
    )
    last_event_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("events.id", ondelete="SET NULL"),
        nullable=True,
    )
    updated_at: Mapped[datetime] = mapped_column(nullable=False)

    source_agent: Mapped["AgentORM"] = relationship(  # noqa: F821
        "AgentORM", foreign_keys=[source_agent_id], back_populates="outgoing_relationships"
    )
    target_agent: Mapped["AgentORM"] = relationship(  # noqa: F821
        "AgentORM", foreign_keys=[target_agent_id], back_populates="incoming_relationships"
    )

    @validates("updated_at")
    def normalize_updated_at(self, _key: str, value: datetime) -> datetime:
        if value.tzinfo is not None:
            return value.astimezone(UTC).replace(tzinfo=None)
        return value
