"""Adiciona coluna phone na tabela access_requests."""

import sqlalchemy as sa

from alembic import op

revision = "0006_access_request_phone"
down_revision = "0005_access_requests"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("access_requests", sa.Column("phone", sa.String(length=40), nullable=True))


def downgrade() -> None:
    op.drop_column("access_requests", "phone")
