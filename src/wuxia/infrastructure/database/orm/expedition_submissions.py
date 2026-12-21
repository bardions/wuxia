"""Persist player-selected expedition inputs before deterministic resolution exists."""

import uuid
from datetime import datetime

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.schema import conv

from wuxia.infrastructure.database.base import Base


class ExpeditionSubmissionORM(Base):
    __tablename__ = "expedition_submissions"
    __table_args__ = (
        UniqueConstraint(
            "player_id", "idempotency_key", name="uq_expedition_submissions_player_key"
        ),
        Index("ix_expedition_submissions_resolution_event", "resolution_event_id"),
        CheckConstraint(
            "strategy IN ('split', 'grouped')", name=conv("ck_expedition_submissions_strategy")
        ),
        CheckConstraint(
            "status IN ('submitted', 'rejected')", name=conv("ck_expedition_submissions_status")
        ),
        CheckConstraint(
            "resolution_status IN ('pending', 'resolved')",
            name=conv("ck_expedition_submissions_resolution"),
        ),
        CheckConstraint(
            "traversal_status IS NULL OR traversal_status IN "
            "('pending', 'completed', 'failed', 'blocked', 'awaiting_response', 'withdrawn')",
            name=conv("ck_expedition_submissions_traversal_status"),
        ),
        CheckConstraint(
            "traversal_retry_count >= 0",
            name=conv("ck_expedition_submissions_traversal_retry_count"),
        ),
        CheckConstraint(
            "survival_snapshot IS NULL OR (route_id IS NOT NULL "
            "AND jsonb_typeof(survival_snapshot) = 'object' "
            "AND survival_snapshot ?& ARRAY['roster','participants'] "
            "AND survival_snapshot @> "
            """'{"enabled":true,"ruleset_version":"survival_safe_retreat_v1", """
            """"preparation":0,"preparation_provenance":"missing_producer"}'::jsonb """
            "AND jsonb_typeof(survival_snapshot->'roster') = 'array' "
            "AND jsonb_typeof(survival_snapshot->'participants') = 'array')",
            name=conv("ck_expedition_submissions_survival_snapshot"),
        ),
        CheckConstraint(
            "(detector_agent_id IS NULL AND detection_snapshot IS NULL) OR "
            "(route_id IS NOT NULL AND detector_agent_id IS NOT NULL "
            "AND detection_snapshot IS NOT NULL)",
            name=conv("ck_expedition_submissions_detection_snapshot_shape"),
        ),
        CheckConstraint(
            "(route_id IS NULL AND route_version IS NULL AND route_snapshot IS NULL "
            "AND traversal_status IS NULL AND traversal_expected_return_at IS NULL "
            "AND traversal_completed_at IS NULL AND traversal_resolved_at IS NULL "
            "AND traversal_event_id IS NULL "
            "AND traversal_result IS NULL) OR "
            "(route_id IS NOT NULL AND route_version > 0 AND route_snapshot IS NOT NULL "
            "AND traversal_status IS NOT NULL AND traversal_expected_return_at IS NOT NULL "
            "AND ((traversal_status = 'pending' AND traversal_resolved_at IS NULL "
            "AND traversal_event_id IS NULL AND traversal_result IS NULL) OR "
            "(traversal_status = 'blocked' AND traversal_resolved_at IS NOT NULL "
            "AND traversal_completed_at IS NULL AND traversal_event_id IS NULL "
            "AND traversal_result IS NOT NULL "
            "AND traversal_blockers @> "
            "'[\"site_source_cross_sect_provenance_unavailable\"]'::jsonb "
            "AND traversal_result @> "
            '\'{"status":"blocked","blockers":['
            '"site_source_cross_sect_provenance_unavailable"]}\'::jsonb) OR '
            "(traversal_status <> 'pending' AND traversal_resolved_at IS NOT NULL "
            "AND traversal_event_id IS NOT NULL AND traversal_result IS NOT NULL "
            "AND ((traversal_status = 'completed' AND traversal_completed_at IS NOT NULL) "
            "OR (traversal_status <> 'completed' AND traversal_completed_at IS NULL)))))",
            name=conv("ck_expedition_submissions_traversal_shape"),
        ),
        Index(
            "ix_expedition_submissions_traversal_due",
            "traversal_expected_return_at",
            "traversal_next_attempt_at",
            "submitted_at",
            postgresql_where=text("traversal_status = 'pending'"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    player_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("players.id", name="expedition_submissions_player_id_fkey", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sects.id", name="expedition_submissions_sect_id_fkey", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    site_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "historical_sites.id", name="expedition_submissions_site_id_fkey", ondelete="RESTRICT"
        ),
        nullable=False,
        index=True,
    )
    leader_agent_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    recovery_agent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "agents.id", name="fk_expedition_submissions_recovery_agent", ondelete="RESTRICT"
        ),
        nullable=True,
    )
    route_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "exploration_routes.id",
            name="fk_expedition_submissions_route",
            ondelete="RESTRICT",
        ),
        nullable=True,
    )
    route_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    route_snapshot: Mapped[dict[str, object] | None] = mapped_column(
        JSONB(none_as_null=True), nullable=True
    )
    detector_agent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "agents.id",
            name="fk_expedition_submissions_detector_agent",
            ondelete="RESTRICT",
        ),
        nullable=True,
    )
    detection_snapshot: Mapped[dict[str, object] | None] = mapped_column(
        JSONB(none_as_null=True), nullable=True
    )
    survival_snapshot: Mapped[dict[str, object] | None] = mapped_column(
        JSONB(none_as_null=True), nullable=True
    )
    traversal_status: Mapped[str | None] = mapped_column(String(24), nullable=True)
    traversal_expected_return_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    traversal_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    traversal_resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    traversal_event_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "events.id",
            name="fk_expedition_submissions_traversal_event",
            ondelete="RESTRICT",
        ),
        nullable=True,
    )
    traversal_result: Mapped[dict[str, object] | None] = mapped_column(
        JSONB(none_as_null=True), nullable=True
    )
    traversal_blockers: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    traversal_retry_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    traversal_last_error: Mapped[str | None] = mapped_column(String(64), nullable=True)
    traversal_next_attempt_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    traversal_dead_lettered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    member_agent_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    strategy: Mapped[str] = mapped_column(String(16), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(160), nullable=False)
    request_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="submitted", server_default="submitted"
    )
    resolution_status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="pending", server_default="pending"
    )
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    outcome: Mapped[dict[str, object] | None] = mapped_column(JSON, nullable=True)
    resolution_event_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    discovery_event_ids: Mapped[list[str]] = mapped_column(
        JSON, nullable=False, default=list, server_default=text("'[]'::json")
    )
    resolution_blockers: Mapped[list[str]] = mapped_column(
        JSON, nullable=False, default=list, server_default=text("'[]'::json")
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolution_attempted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
