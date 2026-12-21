"""Player-authored route profiles and first-traversal familiarity."""

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    PrimaryKeyConstraint,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.schema import conv

from wuxia.infrastructure.database.base import Base


class ExplorationRouteORM(Base):
    __tablename__ = "exploration_routes"
    __table_args__ = (
        UniqueConstraint("sect_id", "site_id", name="uq_exploration_routes_sect_site"),
        UniqueConstraint("detection_fact_id", name="uq_exploration_routes_detection_fact_id"),
        CheckConstraint(
            "detection_fact IS NULL OR "
            "(detection_kind = 'clue' AND detection_fact_id IS NOT NULL "
            "AND jsonb_typeof(detection_fact) = 'object' "
            "AND detection_fact ?& ARRAY['source_event_id', 'subject_id', "
            "'origin_family', 'source_facts'] "
            "AND jsonb_typeof(detection_fact->'source_event_id') = 'string' "
            "AND jsonb_typeof(detection_fact->'subject_id') = 'string' "
            "AND jsonb_typeof(detection_fact->'origin_family') = 'string' "
            "AND jsonb_typeof(detection_fact->'source_facts') = 'object' "
            "AND detection_fact->>'origin_family' IN "
            "('disaster', 'discovery', 'collapse', 'war', 'migration') "
            "AND detection_fact->>'source_event_id' ~ "
            "'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$' "
            "AND detection_fact->>'subject_id' ~ "
            "'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$' "
            "AND detection_fact @> "
            """'{"schema_version": 1, "fact_type": "site_origin_record"}'::jsonb) OR """
            "(detection_kind = 'hazard' AND detection_fact_id IS NOT NULL "
            "AND jsonb_typeof(detection_fact) = 'object' "
            "AND detection_fact ?& ARRAY['source_event_id', 'subject_id', "
            "'site_id', 'source_facts'] "
            "AND jsonb_typeof(detection_fact->'source_facts') = 'object' "
            "AND jsonb_typeof(detection_fact->'source_event_id') = 'string' "
            "AND jsonb_typeof(detection_fact->'subject_id') = 'string' "
            "AND jsonb_typeof(detection_fact->'site_id') = 'string' "
            "AND detection_fact->'source_facts' ? 'perception_difficulty' "
            "AND detection_fact->>'site_id' = site_id::text "
            "AND detection_fact->>'source_event_id' ~ "
            "'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$' "
            "AND detection_fact->>'subject_id' ~ "
            "'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$' "
            "AND detection_fact @> "
            """'{"schema_version": 1, "fact_type": "active_site_hazard", "source_facts": """
            """{"hazard_type": "unstable_passage", "active": true}}'::jsonb """
            "AND detection_fact->'source_facts'->'perception_difficulty' "
            "= to_jsonb(detection_threshold))",
            name=conv("ck_exploration_routes_source_backed_detection"),
        ),
        CheckConstraint("route_version > 0", name=conv("ck_exploration_routes_version")),
        CheckConstraint(
            "base_duration_seconds BETWEEN 900 AND 43200",
            name=conv("ck_exploration_routes_duration"),
        ),
        CheckConstraint(
            "(detection_kind IS NULL AND detection_threshold IS NULL "
            "AND detection_fact_id IS NULL AND detection_author_player_id IS NULL "
            "AND detection_authored_at IS NULL) OR "
            "(detection_kind IS NOT NULL AND detection_kind IN ('clue', 'hazard') "
            "AND detection_threshold IS NOT NULL AND detection_threshold BETWEEN 0 AND 100 "
            "AND detection_fact_id IS NOT NULL AND detection_author_player_id IS NOT NULL "
            "AND detection_authored_at IS NOT NULL)",
            name=conv("ck_exploration_routes_detection_fact"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sect_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sects.id", name="fk_exploration_routes_sect", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    site_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("historical_sites.id", name="fk_exploration_routes_site", ondelete="RESTRICT"),
        nullable=False,
    )
    author_player_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("players.id", name="fk_exploration_routes_author_player", ondelete="RESTRICT"),
        nullable=False,
    )
    route_version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default="1"
    )
    base_duration_seconds: Mapped[int] = mapped_column(
        Integer, nullable=False, default=900, server_default="900"
    )
    traversable: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    detection_kind: Mapped[str | None] = mapped_column(String(16), nullable=True)
    detection_threshold: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    detection_fact_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    detection_fact: Mapped[dict[str, object] | None] = mapped_column(
        JSONB(astext_type=Text(), none_as_null=True), nullable=True
    )
    detection_author_player_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "players.id",
            name="fk_exploration_routes_detection_author",
            ondelete="RESTRICT",
        ),
        nullable=True,
    )
    detection_authored_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class AgentRouteFamiliarityORM(Base):
    __tablename__ = "agent_route_familiarity"
    __table_args__ = (
        PrimaryKeyConstraint("agent_id", "route_id", name="pk_agent_route_familiarity"),
        CheckConstraint("route_version > 0", name=conv("ck_agent_route_familiarity_version")),
        Index("ix_agent_route_familiarity_route", "route_id", "agent_id"),
    )

    agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agents.id", name="fk_agent_route_familiarity_agent", ondelete="CASCADE"),
        nullable=False,
    )
    route_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "exploration_routes.id", name="fk_agent_route_familiarity_route", ondelete="RESTRICT"
        ),
        nullable=False,
    )
    first_traversal_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("events.id", name="fk_agent_route_familiarity_first_event", ondelete="RESTRICT"),
        nullable=False,
    )
    route_version: Mapped[int] = mapped_column(Integer, nullable=False)
    first_traversed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class RouteDetectionRecordORM(Base):
    __tablename__ = "route_detection_records"
    __table_args__ = (
        CheckConstraint(
            "detection_kind IN ('clue', 'hazard')",
            name=conv("ck_route_detection_records_kind"),
        ),
    )

    route_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "exploration_routes.id",
            name="fk_route_detection_records_route",
            ondelete="RESTRICT",
        ),
        primary_key=True,
    )
    detection_fact_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    detection_kind: Mapped[str] = mapped_column(String(16), nullable=False)
    detector_agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("agents.id", name="fk_route_detection_records_detector", ondelete="RESTRICT"),
        nullable=False,
    )
    first_detection_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("events.id", name="fk_route_detection_records_event", ondelete="RESTRICT"),
        nullable=False,
    )
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
