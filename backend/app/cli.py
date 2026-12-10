"""Utilitários CLI para administração do Curupira."""

import sys
from datetime import UTC, datetime
from uuid import uuid4

from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.infrastructure.config.settings import get_settings
from app.infrastructure.database.models import UserModel
from app.infrastructure.security.argon2_hasher import Argon2PasswordHasher


def _seed_admin_account(
    session: Session,
    *,
    email: str,
    password: str,
    name: str,
) -> str:
    user = session.execute(select(UserModel).where(UserModel.email == email)).scalar_one_or_none()
    if user is not None:
        if user.role == "admin":
            return "already-admin"
        user.role = "admin"
        session.commit()
        return "promoted"

    now = datetime.now(UTC)
    session.add(
        UserModel(
            id=uuid4(),
            name=name,
            email=email,
            password_hash=Argon2PasswordHasher().hash(password),
            role="admin",
            lgpd_consent_at=now,
            created_at=now,
        )
    )
    session.commit()
    return "created"


def seed_admin() -> None:
    settings = get_settings()
    if settings.app_env != "development":
        raise SystemExit("seed-admin só pode ser executado com APP_ENV=development.")

    email = (settings.bootstrap_admin_email or "").strip().lower()
    password = settings.bootstrap_admin_password
    name = settings.bootstrap_admin_name.strip()
    if not email or not password:
        raise SystemExit(
            "Configure BOOTSTRAP_ADMIN_EMAIL e BOOTSTRAP_ADMIN_PASSWORD no .env local."
        )
    if len(password) < 8:
        raise SystemExit("BOOTSTRAP_ADMIN_PASSWORD deve ter pelo menos 8 caracteres.")
    if len(name) < 2:
        raise SystemExit("BOOTSTRAP_ADMIN_NAME deve ter pelo menos 2 caracteres.")
    try:
        email = str(TypeAdapter(EmailStr).validate_python(email)).lower()
    except ValidationError as exc:
        raise SystemExit("BOOTSTRAP_ADMIN_EMAIL precisa ser um e-mail válido.") from exc

    engine = create_engine(settings.database_url)
    with Session(engine) as session:
        result = _seed_admin_account(session, email=email, password=password, name=name)

    messages = {
        "created": f"Administrador {email} criado.",
        "promoted": f"Conta existente {email} promovida a administradora; senha preservada.",
        "already-admin": f"A conta {email} já é administradora; nenhuma alteração feita.",
    }
    print(messages[result])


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
    if sys.argv[1:] == ["seed-admin"]:
        seed_admin()
    elif len(sys.argv) == 3 and sys.argv[1] == "promote-admin":
        promote_admin(sys.argv[2])
    else:
        print(
            "Uso: python -m app.cli seed-admin | "
            "python -m app.cli promote-admin <email>"
        )
        sys.exit(1)
