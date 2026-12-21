"""Allow terminal foreign-source route blocks without a causal event.

Revision ID: 2026_12_22_0058
Revises: 2026_12_21_0057
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "2026_12_22_0058"
down_revision: str | None = "2026_12_21_0057"
branch_labels: Sequence[str] | None = None
depends_on: str | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.drop_constraint(
        op.f("ck_expedition_submissions_traversal_shape"),
        "expedition_submissions",
        type_="check",
    )
    op.create_check_constraint(
        op.f("ck_expedition_submissions_traversal_shape"),
        "expedition_submissions",
        "(route_id IS NULL AND route_version IS NULL AND route_snapshot IS NULL "
        "AND traversal_status IS NULL AND traversal_expected_return_at IS NULL "
        "AND traversal_completed_at IS NULL AND traversal_resolved_at IS NULL "
        "AND traversal_event_id IS NULL AND traversal_result IS NULL) OR "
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
        "'{\"status\":\"blocked\",\"blockers\":["
        "\"site_source_cross_sect_provenance_unavailable\"]}'::jsonb) OR "
        "(traversal_status <> 'pending' AND traversal_resolved_at IS NOT NULL "
        "AND traversal_event_id IS NOT NULL AND traversal_result IS NOT NULL "
        "AND ((traversal_status = 'completed' AND traversal_completed_at IS NOT NULL) "
        "OR (traversal_status <> 'completed' AND traversal_completed_at IS NULL)))))",
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Route traversal schema changes are forward-only; restore from backup/PITR "
        "or a corrective migration."
    )
