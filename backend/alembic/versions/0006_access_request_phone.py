"""Adiciona coluna phone na tabela access_requests."""

import sqlalchemy as sa

from alembic import op

revision = "0006_access_request_phone"
down_revision = "0005_access_requests"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("access_requests", sa.Column("phone", sa.String(length=40), nullable=True))
    op.create_index(
        "uq_access_requests_pending_email",
        "access_requests",
        ["email"],
        unique=True,
        postgresql_where=sa.text("status = 'pending'"),
    )


def downgrade() -> None:
    op.drop_index("uq_access_requests_pending_email", table_name="access_requests")
    op.drop_column("access_requests", "phone")
