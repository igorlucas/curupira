"""create report_pdfs table

Revision ID: 0010_report_pdfs
Revises: 0009_alerts
Create Date: 2026-12-08
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0010_report_pdfs"
down_revision: str | None = "0009_alerts"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "report_pdfs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "property_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("properties.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("generated_by", sa.String(length=30), nullable=False),
        sa.Column("last_valid_observation_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_report_pdfs_property_id", "report_pdfs", ["property_id"])
    op.create_index("ix_report_pdfs_user_id", "report_pdfs", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_report_pdfs_user_id", table_name="report_pdfs")
    op.drop_index("ix_report_pdfs_property_id", table_name="report_pdfs")
    op.drop_table("report_pdfs")
