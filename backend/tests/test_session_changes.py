"""A change to a user or their role logs that user out at once (migration 0005).

Each test changes the shared database the way an admin might (straight in SQL,
so the database triggers are what is tested) and always puts it back.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta

import jwt
from sqlalchemy import text

from app.config import settings
from app.db.session import engine
from tests.helpers import assert_error


def run_sql(sql: str, **values) -> None:
    with engine.begin() as conn:
        conn.execute(text(sql), values)


@contextmanager
def changed(sql: str, undo: str, **values) -> Iterator[None]:
    """Make a change for the length of a `with` block, then undo it."""
    run_sql(sql, **values)
    try:
        yield
    finally:
        run_sql(undo, **values)


def test_a_new_scope_logs_the_user_out(client, auth_headers):
    old = auth_headers("rm_north")
    assert client.get("/auth/me", headers=old).status_code == 200

    with changed(
        "UPDATE users SET region_scope = 'South' WHERE username = 'rm_north'",
        "UPDATE users SET region_scope = 'North' WHERE username = 'rm_north'",
    ):
        response = client.get("/sales/summary", headers=old)
        assert_error(response, 401, "NOT_AUTHENTICATED")
        assert "changed" in response.json()["error"]["message"]

        # After logging in again they get the new scope straight away.
        me = client.get("/auth/me", headers=auth_headers("rm_north")).json()
        assert me["user"]["region_scope"] == "South"


def test_a_new_role_logs_the_user_out(client, auth_headers):
    old = auth_headers("viewer01")
    with changed(
        "UPDATE users SET role = 'analyst' WHERE username = 'viewer01'",
        "UPDATE users SET role = 'viewer' WHERE username = 'viewer01'",
    ):
        assert_error(client.get("/kpis", headers=old), 401, "NOT_AUTHENTICATED")
        me = client.get("/auth/me", headers=auth_headers("viewer01")).json()
        assert "use_ai_chat" in me["permissions"]


def test_a_new_password_logs_the_user_out(client, auth_headers):
    old = auth_headers("analyst01")
    # Swaps the hash and puts the same one back, so the password still works.
    with engine.connect() as conn:
        hash_ = conn.scalar(
            text("SELECT password_hash FROM users WHERE username = 'analyst01'")
        )
    with changed(
        "UPDATE users SET password_hash = 'changed' WHERE username = 'analyst01'",
        "UPDATE users SET password_hash = :hash WHERE username = 'analyst01'",
        hash=hash_,
    ):
        assert_error(client.get("/kpis", headers=old), 401, "NOT_AUTHENTICATED")


def test_changing_a_roles_permissions_logs_out_everyone_with_it(client, auth_headers):
    viewers = [auth_headers("viewer01"), auth_headers("viewer_east_nav")]
    analyst = auth_headers("analyst01")

    with changed(
        "UPDATE role_permissions SET use_ai_chat = true WHERE role = 'viewer'",
        "UPDATE role_permissions SET use_ai_chat = false WHERE role = 'viewer'",
    ):
        for viewer in viewers:
            assert_error(client.get("/kpis", headers=viewer), 401, "NOT_AUTHENTICATED")
        # Other roles are not touched.
        assert client.get("/kpis", headers=analyst).status_code == 200
        me = client.get("/auth/me", headers=auth_headers("viewer01")).json()
        assert "use_ai_chat" in me["permissions"]


def test_saving_a_user_without_changes_keeps_them_logged_in(client, auth_headers):
    headers = auth_headers("rm_north")
    run_sql("UPDATE users SET status = status WHERE username = 'rm_north'")
    assert client.get("/kpis", headers=headers).status_code == 200


def test_a_token_without_a_version_is_refused(client):
    """Tokens made before this change have no "ver": they must log in again."""
    now = datetime.now(UTC)
    old_style = jwt.encode(
        {"sub": "1", "iat": now, "exp": now + timedelta(minutes=5)},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {old_style}"})
    assert_error(response, 401, "NOT_AUTHENTICATED")
