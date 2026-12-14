"""Week 7 Task 6: user management, only for roles with manage_users (admin).

The status tests change the shared database, so each one puts the user back
the way it was, even when the test fails.
"""

from collections.abc import Iterator

import pytest

USER_COUNT = 15
VIEWER01_ID = 13
DISABLED01_ID = 15
ADMIN01_ID = 1


def status_url(user_id: int) -> str:
    return f"/admin/users/{user_id}/status"


@pytest.fixture
def restore_statuses(client) -> Iterator[None]:
    """Put every user's status back after the test."""
    before = {u["user_id"]: u["status"] for u in client.get("/admin/users").json()}
    yield
    for user_id, status in before.items():
        client.patch(status_url(user_id), json={"status": status})


# ---------- who may use /admin ----------


@pytest.mark.parametrize(
    "username", ["nsh01", "rm_north", "bm_navratna", "analyst01", "viewer01"]
)
def test_non_admins_get_403(client, auth_headers, username):
    for response in (
        client.get("/admin/users", headers=auth_headers(username)),
        client.patch(
            status_url(VIEWER01_ID),
            json={"status": "disabled"},
            headers=auth_headers(username),
        ),
    ):
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "PERMISSION_DENIED"


def test_no_token_gets_401(anon_client):
    assert anon_client.get("/admin/users").status_code == 401
    response = anon_client.patch(status_url(VIEWER01_ID), json={"status": "disabled"})
    assert response.status_code == 401


# ---------- GET /admin/users ----------


def test_admin_lists_every_user(client):
    response = client.get("/admin/users")
    assert response.status_code == 200
    users = response.json()
    assert len(users) == USER_COUNT
    assert [u["user_id"] for u in users] == sorted(u["user_id"] for u in users)
    assert users[0] == {
        "user_id": 1,
        "username": "admin01",
        "full_name": users[0]["full_name"],
        "email": users[0]["email"],
        "role": "admin",
        "region_scope": None,
        "brand_scope": None,
        "status": "active",
    }


def test_user_list_has_no_password_or_hash(client):
    body = client.get("/admin/users").text
    assert "password" not in body
    assert "$argon2" not in body


# ---------- PATCH /admin/users/{id}/status ----------


def test_disabling_a_user_blocks_their_token_at_once(
    client, auth_headers, restore_statuses
):
    viewer = auth_headers("viewer01")
    assert client.get("/auth/me", headers=viewer).status_code == 200

    response = client.patch(status_url(VIEWER01_ID), json={"status": "disabled"})
    assert response.status_code == 200
    assert response.json()["username"] == "viewer01"
    assert response.json()["status"] == "disabled"
    assert "password" not in response.text

    # Same token, not expired, but the account is now disabled.
    blocked = client.get("/kpis", headers=viewer)
    assert blocked.status_code == 403
    assert blocked.json()["error"]["code"] == "ACCOUNT_DISABLED"

    response = client.patch(status_url(VIEWER01_ID), json={"status": "active"})
    assert response.json()["status"] == "active"
    # Enabled again, but the change logged them out: the old token stays dead
    # and only a new login works.
    old_token = client.get("/kpis", headers=viewer)
    assert old_token.status_code == 401
    assert old_token.json()["error"]["code"] == "NOT_AUTHENTICATED"
    assert client.get("/kpis", headers=auth_headers("viewer01")).status_code == 200


def test_enabling_a_disabled_user(client, auth_headers, restore_statuses):
    response = client.patch(status_url(DISABLED01_ID), json={"status": "active"})
    assert response.status_code == 200
    assert response.json()["status"] == "active"
    assert client.get("/auth/me", headers=auth_headers("disabled01")).status_code == 200


def test_admin_cannot_disable_themselves(client):
    response = client.patch(status_url(ADMIN01_ID), json={"status": "disabled"})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "CANNOT_DISABLE_SELF"
    assert client.get("/auth/me").status_code == 200


def test_unknown_user_gets_404(client):
    response = client.patch(status_url(9999), json={"status": "disabled"})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "USER_NOT_FOUND"


@pytest.mark.parametrize(
    "body",
    [{"status": "deleted"}, {}, {"status": "active", "role": "admin"}],
)
def test_bad_body_gets_422(client, body):
    response = client.patch(status_url(VIEWER01_ID), json=body)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_bad_user_id_gets_422(client):
    assert client.patch(status_url(0), json={"status": "active"}).status_code == 422
    response = client.patch("/admin/users/abc/status", json={"status": "active"})
    assert response.status_code == 422
