"""create plots table

Revision ID: 0003_plots
Revises: 0002_properties
Create Date: 2026-12-06
"""

import geoalchemy2
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0003_plots"
down_revision = "0002_properties"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "plots",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "property_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("properties.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=180), nullable=False),
        sa.Column(
            "polygon_geom",
            geoalchemy2.types.Geometry(geometry_type="GEOMETRY", srid=4326),
            nullable=False,
        ),
        sa.Column("area_ha", sa.Float(), nullable=False),
        sa.Column("input_source", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_plots_property_id", "plots", ["property_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_plots_property_id", table_name="plots")
    op.drop_table("plots")
