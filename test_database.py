"""Developer-side smoke test for the MySQL connection."""

from types import SimpleNamespace
import uuid

import pytest

import database
from auth import User, ensure_users_table, signup_user
from database import DatabaseConnectionError, check_database_connection
from database import get_db, load_user_results, save_user_result


DATABASE_SETTINGS = {
    "DB_USER": "test_user",
    "DB_PASSWORD": "test_password",
    "DB_HOST": "db.example.com",
    "DB_PORT": "3307",
    "DB_NAME": "test_database",
}


def test_database_url_prefers_environment_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    environment_settings = {name: f"env_{value}" for name, value in DATABASE_SETTINGS.items()}
    secrets_settings = {name: f"secret_{value}" for name, value in DATABASE_SETTINGS.items()}
    environment_settings["DB_PORT"] = "3307"
    secrets_settings["DB_PORT"] = "3308"

    monkeypatch.setattr(database, "load_dotenv", lambda: None)
    monkeypatch.setattr(database, "st", SimpleNamespace(secrets=secrets_settings))
    for name, value in environment_settings.items():
        monkeypatch.setenv(name, value)

    url = database._build_database_url()

    assert url.drivername == "mysql+mysqlconnector"
    assert url.username == environment_settings["DB_USER"]
    assert url.password == environment_settings["DB_PASSWORD"]
    assert url.host == environment_settings["DB_HOST"]
    assert url.port == 3307
    assert url.database == environment_settings["DB_NAME"]


def test_database_url_uses_streamlit_secrets_when_environment_is_unset(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(database, "load_dotenv", lambda: None)
    monkeypatch.setattr(database, "st", SimpleNamespace(secrets=DATABASE_SETTINGS))
    for name in DATABASE_SETTINGS:
        monkeypatch.delenv(name, raising=False)

    url = database._build_database_url()

    assert url.username == DATABASE_SETTINGS["DB_USER"]
    assert url.password == DATABASE_SETTINGS["DB_PASSWORD"]
    assert url.host == DATABASE_SETTINGS["DB_HOST"]
    assert url.port == int(DATABASE_SETTINGS["DB_PORT"])
    assert url.database == DATABASE_SETTINGS["DB_NAME"]


@pytest.mark.parametrize("name", tuple(DATABASE_SETTINGS))
def test_missing_database_setting_has_safe_error(
    monkeypatch: pytest.MonkeyPatch,
    name: str,
) -> None:
    monkeypatch.setattr(database, "st", SimpleNamespace(secrets={}))
    monkeypatch.delenv(name, raising=False)

    with pytest.raises(DatabaseConnectionError, match=f"Missing required database setting: {name}") as error:
        database._required_setting(name)

    assert "test_password" not in str(error.value)


def test_unconfigured_streamlit_secrets_report_missing_setting(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class SecretsNotConfigured:
        @property
        def secrets(self) -> None:
            raise database.StreamlitSecretNotFoundError("Secrets are not configured")

    monkeypatch.setattr(database, "st", SecretsNotConfigured())
    monkeypatch.delenv("DB_USER", raising=False)

    with pytest.raises(DatabaseConnectionError, match="Missing required database setting: DB_USER"):
        database._required_setting("DB_USER")


def test_database_connection() -> None:
    check_database_connection()


def test_user_results_round_trip_is_scoped_to_account() -> None:
    ensure_users_table()
    email = f"results_{uuid.uuid4().hex}@example.com"
    assert signup_user("Results User", email, "StrongPass123")["success"] is True
    with get_db() as session:
        user = session.query(User).filter(User.email == email).one()
        user_id = user.id

    result_key = f"test_{uuid.uuid4().hex}"
    payload = {"score": 82, "skills": ["Python", "SQL"]}
    save_user_result(user_id, result_key, payload)
    assert load_user_results(user_id)[result_key] == payload
    assert result_key not in load_user_results(user_id + 1)


if __name__ == "__main__":
    try:
        test_database_connection()
    except DatabaseConnectionError as error:
        print(f"Database connection test failed: {error}")
        raise SystemExit(1) from error
    print("Database connection test passed.")