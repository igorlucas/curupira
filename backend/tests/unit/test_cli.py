from unittest.mock import Mock

from argon2 import PasswordHasher

from app.cli import _seed_admin_account


def test_seed_admin_creates_admin_with_hashed_password_and_consent() -> None:
    session = Mock()
    session.execute.return_value.scalar_one_or_none.return_value = None

    result = _seed_admin_account(
        session,
        email="admin@example.com",
        password="a-development-password",
        name="Admin User",
    )

    created_user = session.add.call_args.args[0]
    assert result == "created"
    assert created_user.email == "admin@example.com"
    assert created_user.role == "admin"
    assert created_user.lgpd_consent_at is not None
    assert PasswordHasher().verify(created_user.password_hash, "a-development-password")
    session.commit.assert_called_once()


def test_seed_admin_promotes_existing_user_without_changing_password() -> None:
    session = Mock()
    existing_user = Mock(role="user", password_hash="existing-hash")
    session.execute.return_value.scalar_one_or_none.return_value = existing_user

    result = _seed_admin_account(
        session,
        email="admin@example.com",
        password="unused-seed-password",
        name="Ignored Name",
    )

    assert result == "promoted"
    assert existing_user.role == "admin"
    assert existing_user.password_hash == "existing-hash"
    session.add.assert_not_called()
    session.commit.assert_called_once()


def test_seed_admin_does_not_change_existing_admin() -> None:
    session = Mock()
    existing_user = Mock(role="admin", password_hash="existing-hash")
    session.execute.return_value.scalar_one_or_none.return_value = existing_user

    result = _seed_admin_account(
        session,
        email="admin@example.com",
        password="unused-seed-password",
        name="Ignored Name",
    )

    assert result == "already-admin"
    assert existing_user.password_hash == "existing-hash"
    session.add.assert_not_called()
    session.commit.assert_not_called()
