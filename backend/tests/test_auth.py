"""POST /auth/login and GET /auth/me (Week 7).

Needs Postgres with the users seeded (python scripts/seed_users.py). The test
passwords are read from the local users sheet, which is never committed, so no
password appears in this file. Skipped if the sheet or the users are missing.
"""

from datetime import UTC, datetime, timedelta

import jwt
import pandas as pd
import pytest
from sqlalchemy import text

from app.config import REPO_ROOT, settings
from app.security import create_access_token
from app.services.auth_service import login_limiter
from tests.helpers import assert_error

USERS_XLSX = REPO_ROOT / "datasets" / "week07" / "week07_users_and_roles.xlsx"


@pytest.fixture(scope="module")
def passwords(db_engine) -> dict[str, str]:
    """username -> password, from the local sheet."""
    if not USERS_XLSX.exists():
        pytest.skip(f"{USERS_XLSX.name} not found (it is never committed)")
    with db_engine.connect() as conn:
        if not conn.scalar(text("SELECT COUNT(*) FROM users")):
            pytest.skip("No users in Postgres: run python scripts/seed_users.py")
    users = pd.read_excel(USERS_XLSX, sheet_name="users")
    return dict(zip(users["username"], users["temp_password"].astype(str), strict=True))


@pytest.fixture(autouse=True)
def fresh_rate_limit():
    """Each test starts with no failed logins counted."""
    login_limiter.reset()
    yield
    login_limiter.reset()


def login(client, username: str, password: str):
    return client.post("/auth/login", json={"username": username, "password": password})


def token_for(client, passwords, username: str) -> str:
    response = login(client, username, passwords[username])
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_login_returns_a_30_minute_bearer_token(client, passwords):
    response = login(client, "rm_north", passwords["rm_north"])
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 1800
    claims = jwt.decode(body["access_token"], settings.jwt_secret, algorithms=["HS256"])
    assert claims["sub"] == "3"
    assert claims["exp"] - claims["iat"] == 30 * 60


def test_every_active_user_can_log_in(client, passwords):
    active = [name for name in passwords if name != "disabled01"]
    assert len(active) == 14
    for username in active:
        assert login(client, username, passwords[username]).status_code == 200, username


def test_unknown_user_and_wrong_password_get_the_same_401(client, passwords):
    wrong_password = login(client, "rm_north", "not-the-password")
    unknown_user = login(client, "nobody_here", "not-the-password")
    assert_error(wrong_password, 401, "INVALID_CREDENTIALS")
    # Same status and body, so the response does not reveal which usernames exist.
    assert unknown_user.status_code == 401
    assert unknown_user.json() == wrong_password.json()


def test_disabled_user_gets_403(client, passwords):
    assert_error(
        login(client, "disabled01", passwords["disabled01"]), 403, "ACCOUNT_DISABLED"
    )


def test_sixth_failed_login_in_a_minute_gets_429(client, passwords):
    for _ in range(5):
        assert login(client, "rm_west", "wrong").status_code == 401
    sixth = login(client, "rm_west", "wrong")
    assert_error(sixth, 429, "TOO_MANY_ATTEMPTS")
    assert 1 <= int(sixth.headers["Retry-After"]) <= 60
    # Even the right password is refused while the username is blocked...
    assert login(client, "rm_west", passwords["rm_west"]).status_code == 429
    # ...the limit is per username, so other users are not affected.
    assert login(client, "rm_east", passwords["rm_east"]).status_code == 200


def test_me_returns_the_user_and_permissions(client, passwords):
    token = token_for(client, passwords, "viewer_east_nav")
    response = client.get("/auth/me", headers=bearer(token))
    assert response.status_code == 200
    body = response.json()
    assert body["user"]["username"] == "viewer_east_nav"
    assert body["user"]["region_scope"] == "East"
    assert body["user"]["brand_scope"] == "Navratna"
    assert body["permissions"] == ["view_dashboard", "view_sales"]

    admin = client.get(
        "/auth/me", headers=bearer(token_for(client, passwords, "admin01"))
    )
    assert admin.json()["user"]["region_scope"] is None
    assert "manage_users" in admin.json()["permissions"]


def test_no_password_or_hash_in_responses(client, passwords):
    token = token_for(client, passwords, "admin01")
    me = client.get("/auth/me", headers=bearer(token))
    for response in (me, login(client, "admin01", passwords["admin01"])):
        assert "password" not in response.text
        assert "argon2" not in response.text
        assert passwords["admin01"] not in response.text


def test_me_without_a_token_is_401(anon_client):
    assert_error(anon_client.get("/auth/me"), 401, "NOT_AUTHENTICATED")


def test_tampered_token_is_401(client, passwords):
    token = token_for(client, passwords, "viewer01")
    header, payload, signature = token.split(".")
    # Change one character of the signature.
    tampered = f"{header}.{payload}.{signature[:-2]}{'A' if signature[-2] != 'A' else 'B'}{signature[-1]}"
    assert_error(
        client.get("/auth/me", headers=bearer(tampered)), 401, "NOT_AUTHENTICATED"
    )


def test_token_for_another_user_signed_with_the_wrong_secret_is_401(client):
    forged = jwt.encode(
        {
            "sub": "1",
            "iat": datetime.now(UTC),
            "exp": datetime.now(UTC) + timedelta(minutes=5),
        },
        "an-attacker-guessed-secret-that-is-long-enough",
        algorithm="HS256",
    )
    assert_error(
        client.get("/auth/me", headers=bearer(forged)), 401, "NOT_AUTHENTICATED"
    )


def test_unsigned_alg_none_token_is_401(client):
    unsigned = jwt.encode(
        {
            "sub": "1",
            "iat": datetime.now(UTC),
            "exp": datetime.now(UTC) + timedelta(minutes=5),
        },
        key=None,
        algorithm="none",
    )
    assert_error(
        client.get("/auth/me", headers=bearer(unsigned)), 401, "NOT_AUTHENTICATED"
    )


def test_expired_token_is_401(client, passwords):
    now = datetime.now(UTC)
    expired = jwt.encode(
        {
            "sub": "3",
            "iat": now - timedelta(minutes=31),
            "exp": now - timedelta(minutes=1),
        },
        settings.jwt_secret,
        algorithm="HS256",
    )
    assert_error(
        client.get("/auth/me", headers=bearer(expired)), 401, "NOT_AUTHENTICATED"
    )


def test_token_of_a_disabled_user_is_refused(client, passwords):
    # disabled01 cannot log in, but a token made before they were disabled
    # must stop working too, because the status is checked on every request.
    # Any version will do: the status is checked first.
    token = create_access_token(15, token_version=1)
    assert_error(client.get("/auth/me", headers=bearer(token)), 403, "ACCOUNT_DISABLED")
