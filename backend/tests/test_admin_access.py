"""GET /admin/access-options and PATCH /admin/users/{id}/access: an admin sets a
user's role and scope.

The tests change a throwaway account (reg_test_*), made through /auth/register
and deleted after each test, never one of the seeded users.
"""

from collections.abc import Iterator

import pytest
from sqlalchemy import text

from app.security import create_access_token
from app.services.auth_service import register_limiter
from tests.helpers import assert_error

ADMIN01_ID = 1
ROLES = [
    "admin",
    "analyst",
    "brand_manager",
    "national_head",
    "regional_manager",
    "viewer",
]


@pytest.fixture
def account(anon_client, db_engine) -> Iterator[int]:
    """A pending viewer to change; deleted afterwards."""
    register_limiter.reset()
    response = anon_client.post(
        "/auth/register",
        json={
            "username": "reg_test_access",
            "full_name": "Access Test",
            "email": "reg_test_access@example.com",
            "password": "a long test passphrase",
        },
    )
    assert response.status_code == 201, response.text
    yield response.json()["user"]["user_id"]
    register_limiter.reset()
    with db_engine.begin() as conn:
        conn.execute(text("DELETE FROM users WHERE username LIKE 'reg\\_test\\_%'"))


def access_url(user_id: int) -> str:
    return f"/admin/users/{user_id}/access"


def access(role: str, region: str | None = None, brand: str | None = None) -> dict:
    return {"role": role, "region_scope": region, "brand_scope": brand}


def token_for(db_engine, user_id: int) -> dict[str, str]:
    with db_engine.connect() as conn:
        version = conn.execute(
            text("SELECT token_version FROM users WHERE user_id = :id"),
            {"id": user_id},
        ).scalar_one()
    return {"Authorization": f"Bearer {create_access_token(user_id, version)}"}


# ---------- options ----------


def test_options_list_every_role_region_and_brand(client):
    response = client.get("/admin/access-options")

    assert response.status_code == 200
    body = response.json()
    assert [r["role"] for r in body["roles"]] == ROLES
    viewer = next(r for r in body["roles"] if r["role"] == "viewer")
    assert viewer["permissions"] == ["view_dashboard", "view_sales"]
    assert viewer["description"]
    assert body["regions"] == ["East", "North", "South", "West"]
    assert "Navratna" in body["brands"] and body["brands"] == sorted(body["brands"])


# ---------- changing access ----------


def test_admin_sets_role_and_scope(client, account):
    response = client.patch(
        access_url(account), json=access("regional_manager", region="North")
    )

    assert response.status_code == 200
    user = response.json()
    assert user["role"] == "regional_manager"
    assert user["region_scope"] == "North"
    assert user["brand_scope"] is None
    assert user["status"] == "pending"  # the status is not changed


def test_null_scopes_mean_all_data(client, account):
    client.patch(access_url(account), json=access("brand_manager", brand="Zandu"))
    response = client.patch(access_url(account), json=access("analyst"))

    user = response.json()
    assert (user["role"], user["region_scope"], user["brand_scope"]) == (
        "analyst",
        None,
        None,
    )


def test_the_new_scope_applies_after_logging_in_again(client, account, db_engine):
    client.patch(f"/admin/users/{account}/status", json={"status": "active"})
    old_headers = token_for(db_engine, account)
    everything = client.get("/kpis", headers=old_headers).json()["net_sales"]

    client.patch(access_url(account), json=access("viewer", region="North"))

    # The old token stops working (token_version went up) ...
    assert_error(client.get("/kpis", headers=old_headers), 401, "NOT_AUTHENTICATED")
    # ... and a new one only sees North.
    north = client.get("/kpis", headers=token_for(db_engine, account)).json()
    assert 0 < north["net_sales"] < everything


def test_saving_the_same_access_does_not_log_the_user_out(client, account, db_engine):
    client.patch(f"/admin/users/{account}/status", json={"status": "active"})
    headers = token_for(db_engine, account)

    client.patch(access_url(account), json=access("viewer"))  # unchanged

    assert client.get("/kpis", headers=headers).status_code == 200


# ---------- refusals ----------


def test_an_admin_cannot_change_their_own_access(client):
    response = client.patch(access_url(ADMIN01_ID), json=access("viewer"))
    assert_error(response, 403, "CANNOT_CHANGE_OWN_ACCESS")


@pytest.mark.parametrize(
    ("body", "code"),
    [
        (access("superuser"), "UNKNOWN_ROLE"),
        (access("viewer", region="Central"), "UNKNOWN_REGION"),
        (access("viewer", region="north"), "UNKNOWN_REGION"),  # names are exact
        (access("viewer", brand="Nivea"), "UNKNOWN_BRAND"),
    ],
)
def test_unknown_values_get_422(client, account, body, code):
    assert_error(client.patch(access_url(account), json=body), 422, code)


@pytest.mark.parametrize(
    "body",
    [
        {"role": "viewer"},  # both scopes must be sent
        {**access("viewer"), "status": "active"},  # not this endpoint's job
        {**access("viewer"), "password_hash": "x"},
    ],
)
def test_incomplete_or_extra_fields_get_422(client, account, body):
    assert_error(client.patch(access_url(account), json=body), 422, "VALIDATION_ERROR")


def test_unknown_user_gets_404(client):
    response = client.patch(access_url(999_999), json=access("viewer"))
    assert_error(response, 404, "USER_NOT_FOUND")


@pytest.mark.parametrize("username", ["nsh01", "rm_north", "analyst01", "viewer01"])
def test_only_admins_may_change_access(client, auth_headers, account, username):
    headers = auth_headers(username)
    for response in (
        client.get("/admin/access-options", headers=headers),
        client.patch(access_url(account), json=access("admin"), headers=headers),
    ):
        assert_error(response, 403, "PERMISSION_DENIED")
