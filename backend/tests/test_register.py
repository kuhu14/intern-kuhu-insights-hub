"""POST /auth/register: self-registration that waits for an admin (migration 0010).

Every account made here is named reg_test_* and deleted after each test, so the
shared users table goes back to the seeded 15 users even when a test fails.
"""

from collections.abc import Iterator

import pytest
from sqlalchemy import text

from app.security import create_access_token
from app.services.auth_service import login_limiter, register_limiter
from tests.helpers import assert_error

PASSWORD = "correct horse battery"  # 21 characters, without the username


def new_user(**changes) -> dict[str, str]:
    body = {
        "username": "reg_test_asha",
        "full_name": "Asha Rao",
        "email": "reg_test_asha@example.com",
        "password": PASSWORD,
    }
    body.update(changes)
    return body


@pytest.fixture(autouse=True)
def clean_up(db_engine) -> Iterator[None]:
    """No sign-ups counted before a test, and no reg_test_* users after it."""
    register_limiter.reset()
    login_limiter.reset()
    yield
    register_limiter.reset()
    login_limiter.reset()
    with db_engine.begin() as conn:
        conn.execute(text("DELETE FROM users WHERE username LIKE 'reg\\_test\\_%'"))


def register(anon_client, body: dict, address: str = "203.0.113.10"):
    # The Next.js server sends the browser's address in X-Forwarded-For.
    return anon_client.post(
        "/auth/register", json=body, headers={"X-Forwarded-For": address}
    )


def login(anon_client, username: str, password: str = PASSWORD):
    return anon_client.post(
        "/auth/login", json={"username": username, "password": password}
    )


# ---------- what a new account is ----------


def test_register_makes_a_pending_viewer_with_no_scope(anon_client, db_engine):
    response = register(anon_client, new_user())

    assert response.status_code == 201
    body = response.json()
    assert "approve" in body["message"]
    user = body["user"]
    assert user["username"] == "reg_test_asha"
    assert user["role"] == "viewer"
    assert user["status"] == "pending"
    assert user["region_scope"] is None and user["brand_scope"] is None
    assert user["user_id"] > 15  # after the seeded users, from the sequence
    assert "password" not in response.text and "hash" not in response.text

    with db_engine.connect() as conn:
        stored = conn.execute(
            text("SELECT password_hash FROM users WHERE username = 'reg_test_asha'")
        ).scalar_one()
    assert stored.startswith("$argon2id$") and PASSWORD not in stored


def test_username_and_email_are_stored_in_lower_case(anon_client):
    response = register(
        anon_client,
        new_user(username="  Reg_Test_Asha ", email=" Reg_Test_Asha@Example.com"),
    )
    assert response.status_code == 201
    assert response.json()["user"]["username"] == "reg_test_asha"
    assert response.json()["user"]["email"] == "reg_test_asha@example.com"


def test_the_password_is_kept_exactly_as_typed(anon_client, client):
    padded = "  spaces around it  "
    user_id = register(anon_client, new_user(password=padded)).json()["user"]["user_id"]
    client.patch(f"/admin/users/{user_id}/status", json={"status": "active"})

    assert login(anon_client, "reg_test_asha", padded).status_code == 200
    assert login(anon_client, "reg_test_asha", padded.strip()).status_code == 401


@pytest.mark.parametrize("extra", [{"role": "admin"}, {"region_scope": "North"}])
def test_the_caller_cannot_choose_a_role_or_scope(anon_client, extra):
    response = register(anon_client, new_user(**extra))
    assert_error(response, 422, "VALIDATION_ERROR")


# ---------- pending until an admin approves ----------


def test_a_pending_account_cannot_log_in(anon_client):
    register(anon_client, new_user())

    assert_error(login(anon_client, "reg_test_asha"), 403, "ACCOUNT_PENDING")
    # A wrong password still gets the usual 401, so nothing is given away.
    assert_error(
        login(anon_client, "reg_test_asha", "wrong password!!"),
        401,
        "INVALID_CREDENTIALS",
    )


def test_a_token_for_a_pending_account_is_refused(anon_client, db_engine):
    user_id = register(anon_client, new_user()).json()["user"]["user_id"]
    with db_engine.connect() as conn:
        version = conn.execute(
            text("SELECT token_version FROM users WHERE user_id = :id"),
            {"id": user_id},
        ).scalar_one()
    headers = {"Authorization": f"Bearer {create_access_token(user_id, version)}"}

    assert_error(anon_client.get("/sales", headers=headers), 403, "ACCOUNT_PENDING")


def test_admin_sees_the_pending_account_and_approves_it(anon_client, client):
    user_id = register(anon_client, new_user()).json()["user"]["user_id"]

    listed = {u["user_id"]: u for u in client.get("/admin/users").json()}
    assert listed[user_id]["status"] == "pending"

    approved = client.patch(f"/admin/users/{user_id}/status", json={"status": "active"})
    assert approved.status_code == 200
    assert approved.json()["status"] == "active"

    response = login(anon_client, "reg_test_asha")
    assert response.status_code == 200
    me = anon_client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {response.json()['access_token']}"},
    ).json()
    # Viewer: can look, cannot export, chat or manage users.
    assert me["permissions"] == ["view_dashboard", "view_sales"]


def test_admin_can_reject_a_pending_account(anon_client, client):
    user_id = register(anon_client, new_user()).json()["user"]["user_id"]
    client.patch(f"/admin/users/{user_id}/status", json={"status": "disabled"})

    assert_error(login(anon_client, "reg_test_asha"), 403, "ACCOUNT_DISABLED")


# ---------- duplicates ----------


@pytest.mark.parametrize(
    "changes",
    [
        {"email": "someone.else@example.com"},  # same username
        {"username": "reg_test_other"},  # same email
        {"username": "REG_TEST_ASHA", "email": "x@example.com"},  # case
    ],
)
def test_a_taken_username_or_email_gets_409(anon_client, changes):
    assert register(anon_client, new_user()).status_code == 201
    response = register(anon_client, new_user(**changes))
    assert_error(response, 409, "ALREADY_REGISTERED")


def test_a_seeded_username_cannot_be_registered_again(anon_client):
    response = register(anon_client, new_user(username="admin01"))
    assert_error(response, 409, "ALREADY_REGISTERED")


# ---------- input checks ----------


@pytest.mark.parametrize(
    "changes",
    [
        {"password": "short pass"},  # under 12 characters
        {"password": "my reg_test_asha password"},  # contains the username
        {"email": "not-an-email"},
        {"email": "two@@example.com"},
        {"username": "ab"},  # under 3 characters
        {"username": "has space"},
        {"username": "dash-ed"},
        {"full_name": " "},
    ],
)
def test_invalid_input_gets_422(anon_client, changes):
    assert_error(register(anon_client, new_user(**changes)), 422, "VALIDATION_ERROR")


# ---------- the sign-up limit ----------


def test_more_than_5_signups_an_hour_from_one_address_get_429(anon_client):
    for index in range(5):
        body = new_user(
            username=f"reg_test_{index}", email=f"reg_test_{index}@example.com"
        )
        assert register(anon_client, body).status_code == 201

    response = register(anon_client, new_user())
    assert_error(response, 429, "TOO_MANY_SIGNUPS")
    assert int(response.headers["Retry-After"]) > 0

    # Another address is not held back.
    assert register(anon_client, new_user(), address="198.51.100.7").status_code == 201
