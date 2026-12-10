"""Database engine and session helpers for the application."""

import json
import os
from contextlib import contextmanager
from typing import Iterator

from dotenv import load_dotenv
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker


class DatabaseConnectionError(RuntimeError):
    """Raised when the application cannot connect to MySQL."""


def _required_setting(name: str) -> str:
    value = os.getenv(name)
    if value:
        return value

    try:
        value = st.secrets.get(name)
    except StreamlitSecretNotFoundError:
        value = None

    if value:
        return str(value)
    raise DatabaseConnectionError(
        f"Missing required database setting: {name}. "
        "Set it as an environment variable or in Streamlit secrets."
    )


def _build_database_url() -> URL:
    load_dotenv()
    return URL.create(
        drivername="mysql+mysqlconnector",
        username=_required_setting("DB_USER"),
        password=_required_setting("DB_PASSWORD"),
        host=_required_setting("DB_HOST"),
        port=int(_required_setting("DB_PORT")),
        database=_required_setting("DB_NAME"),
    )


def create_database_engine() -> Engine:
    """Create a SQLAlchemy engine using settings from the local .env file."""
    try:
        return create_engine(
            _build_database_url(),
            pool_pre_ping=True,
            pool_recycle=3600,
        )
    except (ValueError, SQLAlchemyError) as error:
        raise DatabaseConnectionError("Unable to configure the MySQL database connection") from error


engine = create_database_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


@contextmanager
def get_db() -> Iterator[Session]:
    """Yield a database session and close it after use."""
    session = SessionLocal()
    try:
        yield session
    except SQLAlchemyError as error:
        session.rollback()
        raise DatabaseConnectionError("A database operation failed") from error
    finally:
        session.close()


def check_database_connection() -> None:
    """Verify that the configured MySQL database accepts a connection."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        raise DatabaseConnectionError("Unable to connect to the MySQL database") from error


def ensure_user_results_table() -> None:
    """Create the per-user analysis store after the users table exists."""
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    """
                    CREATE TABLE IF NOT EXISTS user_analysis_results (
                        user_id INTEGER NOT NULL,
                        result_key VARCHAR(100) NOT NULL,
                        payload_json LONGTEXT NOT NULL,
                        updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                            ON UPDATE CURRENT_TIMESTAMP,
                        PRIMARY KEY (user_id, result_key),
                        CONSTRAINT fk_user_analysis_results_user
                            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
                    )
                    """
                )
            )
    except SQLAlchemyError as error:
        raise DatabaseConnectionError("Unable to initialize user analysis storage") from error


def save_user_result(user_id: int, result_key: str, payload: object) -> None:
    """Store a JSON-serializable analysis under its owning user account."""
    serialized_payload = json.dumps(payload, ensure_ascii=True, separators=(",", ":"))
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    """
                    INSERT INTO user_analysis_results (user_id, result_key, payload_json)
                    VALUES (:user_id, :result_key, :payload_json)
                    ON DUPLICATE KEY UPDATE
                        payload_json = :payload_json,
                        updated_at = CURRENT_TIMESTAMP
                    """
                ),
                {
                    "user_id": user_id,
                    "result_key": result_key,
                    "payload_json": serialized_payload,
                },
            )
    except SQLAlchemyError as error:
        raise DatabaseConnectionError("Unable to save the user analysis") from error


def load_user_results(user_id: int) -> dict[str, object]:
    """Load only analysis records owned by the requested user."""
    try:
        with engine.connect() as connection:
            rows = connection.execute(
                text(
                    """
                    SELECT result_key, payload_json
                    FROM user_analysis_results
                    WHERE user_id = :user_id
                    """
                ),
                {"user_id": user_id},
            )
            return {row.result_key: json.loads(row.payload_json) for row in rows}
    except (SQLAlchemyError, json.JSONDecodeError) as error:
        raise DatabaseConnectionError("Unable to load the user analyses") from error