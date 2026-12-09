import hashlib
import os
import re
import secrets
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Any

from sqlalchemy import String, Integer, DateTime, ForeignKey, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from werkzeug.security import check_password_hash, generate_password_hash

from database import ensure_user_results_table, get_db, engine


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[str] = mapped_column(DateTime, nullable=False, server_default=func.current_timestamp())


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.current_timestamp())


def ensure_users_table() -> None:
    """Create authentication tables if they don't already exist."""
    Base.metadata.create_all(bind=engine)
    ensure_user_results_table()


def _validate_email(email: str) -> bool:
    return bool(re.fullmatch(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$", (email or "").strip()))


def _validate_password(password: str) -> bool:
    return (
        len(password) >= 12
        and any(character.islower() for character in password)
        and any(character.isupper() for character in password)
        and any(character.isdigit() for character in password)
    )


def _hash_password(password: str) -> str:
    return generate_password_hash(password, method="pbkdf2:sha256:600000")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def signup_user(full_name: str, email: str, password: str, confirm_password: str | None = None) -> dict[str, Any]:
    """Create a new user account using a hashed password."""
    cleaned_name = (full_name or "").strip()
    cleaned_email = (email or "").strip().lower()

    if not cleaned_name or not cleaned_email or not password:
        return {"success": False, "message": "All fields are required."}

    if not _validate_email(cleaned_email):
        return {"success": False, "message": "Please enter a valid email address."}

    if confirm_password is not None and password != confirm_password:
        return {"success": False, "message": "Passwords do not match."}

    if not _validate_password(password):
        return {
            "success": False,
            "message": "Use at least 12 characters with uppercase, lowercase, and a number.",
        }

    with get_db() as session:
        existing_user = session.query(User).filter(User.email == cleaned_email).first()
        if existing_user is not None:
            return {"success": False, "message": "An account with this email already exists."}

        try:
            user = User(
                full_name=cleaned_name,
                email=cleaned_email,
                password_hash=_hash_password(password),
            )
            session.add(user)
            session.commit()
            return {"success": True, "message": "Account created successfully! Please sign in."}
        except IntegrityError:
            session.rollback()
            return {"success": False, "message": "An account with this email already exists."}


def authenticate_user(email: str, password: str):
    """Verify a user's email and password and return the user on success."""
    if not email or not password:
        return None

    cleaned_email = (email or "").strip().lower()
    with get_db() as session:
        user = session.query(User).filter(User.email == cleaned_email).first()
        if user is None:
            return None

        if check_password_hash(user.password_hash, password):
            return user
        return None


def request_password_reset(email: str) -> dict[str, Any]:
    """Email a short-lived reset code without revealing whether an account exists."""
    cleaned_email = (email or "").strip().lower()
    if not _validate_email(cleaned_email):
        return {"success": False, "message": "Please enter a valid email address."}

    smtp_host = os.getenv("SMTP_HOST")
    smtp_user = os.getenv("SMTP_USER")
    smtp_password = os.getenv("SMTP_PASSWORD")
    sender = os.getenv("SMTP_FROM", smtp_user or "")
    if not smtp_host or not smtp_user or not smtp_password or not sender:
        return {
            "success": False,
            "message": "Password reset email is not configured. Set SMTP_HOST, SMTP_USER, SMTP_PASSWORD, and SMTP_FROM to enable it.",
        }

    try:
        with get_db() as session:
            user = session.query(User).filter(User.email == cleaned_email).first()
            if user is None:
                return {"success": True, "message": "If an account exists for that email, reset instructions will be sent."}

            token = secrets.token_urlsafe(32)
            session.query(PasswordResetToken).filter(
                PasswordResetToken.user_id == user.id,
                PasswordResetToken.used_at.is_(None),
            ).update({PasswordResetToken.used_at: _utcnow()}, synchronize_session=False)
            session.add(
                PasswordResetToken(
                    user_id=user.id,
                    token_hash=hashlib.sha256(token.encode("utf-8")).hexdigest(),
                    expires_at=_utcnow() + timedelta(minutes=20),
                )
            )
            session.commit()

        message = EmailMessage()
        message["Subject"] = "Your AI Career Copilot password reset code"
        message["From"] = sender
        message["To"] = cleaned_email
        message.set_content(
            f"Your password reset code is:\n\n{token}\n\n"
            "It expires in 20 minutes. If you did not request this, you can ignore this email."
        )
        smtp_port = int(os.getenv("SMTP_PORT", "587"))
        if smtp_port == 465:
            with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=10) as server:
                server.login(smtp_user, smtp_password)
                server.send_message(message)
        else:
            with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
                server.starttls()
                server.login(smtp_user, smtp_password)
                server.send_message(message)
    except (OSError, smtplib.SMTPException, SQLAlchemyError, ValueError):
        return {"success": False, "message": "We couldn't send reset instructions. Please try again later."}

    return {"success": True, "message": "If an account exists for that email, reset instructions will be sent."}


def reset_password(
    email: str,
    token: str,
    password: str,
    confirm_password: str,
) -> dict[str, Any]:
    """Replace a password using a valid, unused, time-limited emailed token."""
    cleaned_email = (email or "").strip().lower()
    if not _validate_email(cleaned_email) or not token:
        return {"success": False, "message": "Enter the account email and reset code."}
    if password != confirm_password:
        return {"success": False, "message": "Passwords do not match."}
    if not _validate_password(password):
        return {
            "success": False,
            "message": "Use at least 12 characters with uppercase, lowercase, and a number.",
        }

    token_hash = hashlib.sha256(token.strip().encode("utf-8")).hexdigest()
    with get_db() as session:
        user = session.query(User).filter(User.email == cleaned_email).first()
        if user is None:
            return {"success": False, "message": "The reset code is invalid or has expired."}
        reset_token = session.query(PasswordResetToken).filter(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.token_hash == token_hash,
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.expires_at > _utcnow(),
        ).first()
        if reset_token is None:
            return {"success": False, "message": "The reset code is invalid or has expired."}

        user.password_hash = _hash_password(password)
        reset_token.used_at = _utcnow()
        session.query(PasswordResetToken).filter(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        ).update({PasswordResetToken.used_at: _utcnow()}, synchronize_session=False)
        session.commit()
    return {"success": True, "message": "Your password has been reset. Sign in with your new password."}
