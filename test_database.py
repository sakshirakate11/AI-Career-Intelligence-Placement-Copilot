"""Developer-side smoke test for the MySQL connection."""

import uuid

from auth import User, ensure_users_table, signup_user
from database import DatabaseConnectionError, check_database_connection
from database import get_db, load_user_results, save_user_result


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