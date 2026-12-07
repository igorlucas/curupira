"""create satellite_observations and plot_metrics tables

Revision ID: 0008_satellite_metrics
Revises: 0007_user_role
Create Date: 2026-12-07
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0008_satellite_metrics"
down_revision: str | None = "0007_user_role"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "satellite_observations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "plot_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("plots.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("scene_id", sa.String(length=120), nullable=False),
        sa.Column("captured_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("valid_pixel_ratio", sa.Float(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("plot_id", "scene_id", name="uq_satellite_observations_plot_scene"),
    )
    op.create_index(
        "ix_satellite_observations_plot_id", "satellite_observations", ["plot_id"]
    )

    op.create_table(
        "plot_metrics",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "plot_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("plots.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "observation_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("satellite_observations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("captured_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ndvi_mean", sa.Float(), nullable=False),
        sa.Column("ndmi_mean", sa.Float(), nullable=False),
        sa.Column("valid_pixel_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_plot_metrics_plot_id", "plot_metrics", ["plot_id"])


def downgrade() -> None:
    op.drop_index("ix_plot_metrics_plot_id", table_name="plot_metrics")
    op.drop_table("plot_metrics")
    op.drop_index("ix_satellite_observations_plot_id", table_name="satellite_observations")
    op.drop_table("satellite_observations")
