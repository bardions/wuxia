"""Align the events projection column with its canonical PostgreSQL enum.

Revision ID: 2026_11_10_0053
Revises: 2026_11_05_0052
"""

from collections.abc import Sequence

from alembic import op

revision: str = "2026_11_10_0053"
down_revision: str | None = "2026_11_05_0052"
branch_labels: Sequence[str] | None = None
depends_on: str | None = None
FORWARD_ONLY: bool = True


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'events'
                  AND column_name = 'event_type'
                  AND udt_name <> 'event_type'
            ) THEN
                IF EXISTS (
                    SELECT 1
                    FROM events AS event
                    WHERE NOT EXISTS (
                        SELECT 1
                        FROM pg_enum AS enum_value
                        WHERE enum_value.enumtypid = 'event_type'::regtype
                          AND enum_value.enumlabel = event.event_type::text
                    )
                ) THEN
                    RAISE EXCEPTION
                        'events.event_type contains values outside the event_type enum';
                END IF;

                ALTER TABLE events
                    ALTER COLUMN event_type TYPE event_type
                    USING event_type::text::event_type;
            END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    raise NotImplementedError(
        "Canonical event_type storage is forward-only; restore from backup/PITR "
        "or a corrective migration."
    )