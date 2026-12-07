"""Utilitários CLI para administração do Curupira."""

import sys

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.infrastructure.config.settings import get_settings
from app.infrastructure.database.models import UserModel


def promote_admin(email: str) -> None:
    settings = get_settings()
    engine = create_engine(settings.database_url)
    with Session(engine) as session:
        user = session.execute(
            select(UserModel).where(UserModel.email == email.strip().lower())
        ).scalar_one_or_none()
        if user is None:
            print(f"Usuário não encontrado: {email}")
            sys.exit(1)
        user.role = "admin"
        session.commit()
        print(f"Usuário {user.email} promovido a admin.")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "promote-admin":
        print("Uso: python -m app.cli promote-admin <email>")
        sys.exit(1)
    promote_admin(sys.argv[2])
