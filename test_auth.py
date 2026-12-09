import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from auth import (
    PasswordResetToken,
    User,
    authenticate_user,
    ensure_users_table,
    reset_password,
    signup_user,
)
from database import get_db


def unique_email(prefix: str = "user") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}@example.com"


def test_signup_and_login_round_trip() -> None:
    ensure_users_table()
    email = unique_email("signup")

    signup_result = signup_user("Test User", email, "StrongPass123")
    assert signup_result["success"] is True

    user = authenticate_user(email, "StrongPass123")
    assert user is not None
    assert user.full_name == "Test User"


def test_duplicate_email_is_rejected() -> None:
    ensure_users_table()
    email = unique_email("duplicate")

    first = signup_user("First User", email, "StrongPass123")
    second = signup_user("Second User", email, "StrongPass123")

    assert first["success"] is True
    assert second["success"] is False
    assert "already exists" in second["message"].lower()


def test_wrong_password_is_rejected() -> None:
    ensure_users_table()
    email = unique_email("wrongpass")

    signup_user("Wrong Password User", email, "StrongPass123")
    user = authenticate_user(email, "WrongPassword456")

    assert user is None


def test_signin_with_unknown_email_is_rejected() -> None:
    ensure_users_table()
    user = authenticate_user(unique_email("unknown"), "DoesNotMatter123")

    assert user is None


def test_reset_password_requires_valid_one_time_token() -> None:
    ensure_users_table()
    email = unique_email("reset")
    reset_code = secrets.token_urlsafe(24)
    assert signup_user("Reset User", email, "StrongPass123")["success"] is True
    with get_db() as session:
        user = session.query(User).filter(User.email == email).one()
        token = PasswordResetToken(
            user_id=user.id,
            token_hash=hashlib.sha256(reset_code.encode("utf-8")).hexdigest(),
            expires_at=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(minutes=10),
        )
        session.add(token)
        session.commit()

    reset = reset_password(email, reset_code, "NewStrongPass456", "NewStrongPass456")
    assert reset["success"] is True
    assert authenticate_user(email, "NewStrongPass456") is not None
    assert reset_password(email, reset_code, "OtherStrongPass789", "OtherStrongPass789")["success"] is False
