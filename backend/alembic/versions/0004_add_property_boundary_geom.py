"""add boundary_geom to properties

Revision ID: 0004_property_boundary
Revises: 0003_plots
Create Date: 2026-12-06
"""

import geoalchemy2
import sqlalchemy as sa

from alembic import op

revision = "0004_property_boundary"
down_revision = "0003_plots"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "properties",
        sa.Column(
            "boundary_geom",
            geoalchemy2.types.Geometry(geometry_type="GEOMETRY", srid=4326),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("properties", "boundary_geom")
