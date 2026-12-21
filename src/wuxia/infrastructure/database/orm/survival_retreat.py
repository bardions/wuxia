"""Immutable hazard exposure, one response, and first-success source receipts."""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, SmallInteger, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.schema import conv

from wuxia.infrastructure.database.base import Base


class SurvivalExposureORM(Base):
    __tablename__ = "survival_exposures"
    __table_args__ = (
        UniqueConstraint(
            "submission_id", "hazard_source_event_id", name="uq_survival_exposure_source"
        ),
        CheckConstraint(
            "state IN ('active', 'withdrawn')", name=conv("ck_survival_exposure_state")
        ),
        CheckConstraint(
            "retreat_difficulty BETWEEN 0 AND 100", name=conv("ck_survival_exposure_difficulty")
        ),
        CheckConstraint(
            "jsonb_typeof(input_snapshot) = 'object' AND "
            'input_snapshot @> \'{"preparation":0,'
            '"preparation_provenance":"missing_producer"}\'::jsonb '
            "AND input_snapshot ?& "
            "ARRAY['roster', 'participants', 'hazard_fact', 'ruleset_version'] "
            "AND jsonb_typeof(input_snapshot->'roster') = 'array' "
            "AND jsonb_typeof(input_snapshot->'participants') = 'array'",
            name=conv("ck_survival_exposure_inputs"),
        ),
    )
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    submission_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("expedition_submissions.id", ondelete="RESTRICT"),
        nullable=False,
    )
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sects.id", ondelete="RESTRICT"), nullable=False
    )
    hazard_source_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("world_events.event_id", ondelete="RESTRICT"), nullable=False
    )
    retreat_difficulty: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    input_snapshot: Mapped[dict[str, object]] = mapped_column(
        JSONB(none_as_null=True), nullable=False
    )
    state: Mapped[str] = mapped_column(String(16), nullable=False, default="active")
    exposed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SurvivalResponseORM(Base):
    __tablename__ = "survival_responses"
    __table_args__ = (
        UniqueConstraint("player_id", "idempotency_key", name="uq_survival_response_player_key"),
        CheckConstraint(
            "outcome IN ('success', 'failure')", name=conv("ck_survival_response_outcome")
        ),
        CheckConstraint(
            "jsonb_typeof(result) = 'object' "
            "AND result ?& ARRAY['outcome','exposure_id'] "
            "AND result->>'outcome' = outcome AND result->>'exposure_id' = exposure_id::text "
            "AND ((outcome = 'success' AND result @> "
            '\'{"response":"safe_retreat","exposure_state":"withdrawn", '
            '"passage_status":"withdrawn"}\'::jsonb) OR (outcome = \'failure\' AND result @> '
            '\'{"response":"safe_retreat","exposure_state":"active", '
            '"passage_status":"awaiting_response"}\'::jsonb))',
            name=conv("ck_survival_response_result"),
        ),
    )
    exposure_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("survival_exposures.id", ondelete="RESTRICT"),
        primary_key=True,
    )
    player_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("players.id", ondelete="RESTRICT"), nullable=False
    )
    responder_agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agents.id", ondelete="RESTRICT"), nullable=False
    )
    event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("events.id", ondelete="RESTRICT"),
        nullable=False,
        unique=True,
    )
    idempotency_key: Mapped[str] = mapped_column(String(160), nullable=False)
    request_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    outcome: Mapped[str] = mapped_column(String(16), nullable=False)
    result: Mapped[dict[str, object]] = mapped_column(JSONB(none_as_null=True), nullable=False)
    responded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SurvivalSuccessORM(Base):
    __tablename__ = "survival_success_receipts"
    responder_agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("agents.id", ondelete="RESTRICT"), primary_key=True
    )
    hazard_source_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "world_events.event_id", name="fk_survival_success_hazard_source", ondelete="RESTRICT"
        ),
        primary_key=True,
    )
    response_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("events.id", ondelete="RESTRICT"), nullable=False
    )
