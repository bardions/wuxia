"""Persist source-backed route detection facts without inventing legacy content.

Revision ID: 2026_12_22_0060
Revises: 2026_12_22_0059
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "2026_12_22_0060"
down_revision: str | None = "2026_12_22_0059"
branch_labels: Sequence[str] | None = None
depends_on: str | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.add_column(
        "exploration_routes",
        sa.Column("detection_fact", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.create_check_constraint(
        op.f("ck_exploration_routes_source_backed_detection"),
        "exploration_routes",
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
        """'{"schema_version": 1, "fact_type": "site_origin_record"}'::jsonb)""",
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Source-backed detection is forward-only; use a corrective migration."
    )
