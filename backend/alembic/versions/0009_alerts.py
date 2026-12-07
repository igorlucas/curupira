"""create alerts table

Revision ID: 0009_alerts
Revises: 0008_satellite_metrics
Create Date: 2026-12-07
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0009_alerts"
down_revision: str | None = "0008_satellite_metrics"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "alerts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "property_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("properties.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "plot_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("plots.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("severity", sa.String(length=24), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("drop_pct", sa.Float(), nullable=False),
        sa.Column("days_window", sa.Integer(), nullable=False),
        sa.Column("message", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_alerts_property_id", "alerts", ["property_id"])
    op.create_index("ix_alerts_plot_id", "alerts", ["plot_id"])


def downgrade() -> None:
    op.drop_index("ix_alerts_plot_id", table_name="alerts")
    op.drop_index("ix_alerts_property_id", table_name="alerts")
    op.drop_table("alerts")
