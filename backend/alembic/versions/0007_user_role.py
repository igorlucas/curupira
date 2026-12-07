"""Adiciona coluna role na tabela users."""

import sqlalchemy as sa

from alembic import op

revision = "0007_user_role"
down_revision = "0006_access_request_phone"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("role", sa.String(length=20), nullable=False, server_default="user"),
    )
    op.alter_column("users", "lgpd_consent_at", nullable=True)
    op.execute("UPDATE users SET role = 'admin' WHERE email = 'igorlucas.ti@outlook.com'")


def downgrade() -> None:
    op.execute("UPDATE users SET lgpd_consent_at = created_at WHERE lgpd_consent_at IS NULL")
    op.alter_column("users", "lgpd_consent_at", nullable=False)
    op.drop_column("users", "role")
