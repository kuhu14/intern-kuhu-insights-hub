"""Week 7: every data endpoint needs a login, and export needs export_data."""

import csv
import io

import pytest

from tests.helpers import assert_error

PROTECTED = [
    "/sales",
    "/sales/summary",
    "/sales/export.csv",
    "/kpis",
    "/regions",
    "/brands",
    "/skus",
    "/distributors",
]


def read_csv(response) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(response.text)))


@pytest.mark.parametrize("path", PROTECTED)
def test_data_endpoints_need_a_token(anon_client, path):
    assert_error(anon_client.get(path), 401, "NOT_AUTHENTICATED")


def test_bad_input_without_a_token_is_still_401(anon_client):
    # The login is checked first, so an anonymous caller learns nothing else.
    assert_error(anon_client.get("/sales?page_size=500"), 401, "NOT_AUTHENTICATED")


def test_tampered_token_is_401(anon_client, auth_headers):
    token = auth_headers("viewer01")["Authorization"]
    tampered = {
        "Authorization": token[:-2] + ("A" if token[-2] != "A" else "B") + token[-1]
    }
    assert_error(anon_client.get("/sales", headers=tampered), 401, "NOT_AUTHENTICATED")


def test_health_stays_public(anon_client):
    assert anon_client.get("/health").status_code == 200


@pytest.mark.parametrize("path", [p for p in PROTECTED if p != "/sales/export.csv"])
def test_any_logged_in_user_can_read_data(anon_client, auth_headers, path):
    assert anon_client.get(path, headers=auth_headers("viewer01")).status_code == 200


@pytest.mark.parametrize("username", ["viewer01", "analyst01"])
def test_export_without_export_data_is_403(anon_client, auth_headers, username):
    response = anon_client.get("/sales/export.csv", headers=auth_headers(username))
    assert_error(response, 403, "PERMISSION_DENIED")


def test_regional_manager_can_export(anon_client, auth_headers):
    headers = auth_headers("rm_north")
    response = anon_client.get("/sales/export.csv", headers=headers)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "attachment" in response.headers["content-disposition"]
    rows = read_csv(response)
    assert list(rows[0]) == [
        "invoice_no",
        "invoice_date",
        "region",
        "state",
        "dist_code",
        "distributor_name",
        "sku_code",
        "sku_name",
        "brand",
        "channel",
        "qty",
        "net_value",
        "is_return",
    ]
    # One CSV row per matching sale, the same rows /sales counts.
    total = anon_client.get("/sales", headers=headers).json()["total"]
    assert len(rows) == total


def test_export_uses_the_filters_and_sort(client):
    response = client.get(
        "/sales/export.csv",
        params={"region": "West", "sort_by": "net_value", "order": "desc"},
    )
    rows = read_csv(response)
    assert len(rows) == 1359
    assert {row["region"] for row in rows} == {"West"}
    values = [float(row["net_value"]) for row in rows]
    assert values == sorted(values, reverse=True)
    # Money keeps 2 decimals, quantities are whole numbers.
    assert all(len(row["net_value"].split(".")[1]) == 2 for row in rows)
    assert all(row["qty"].lstrip("-").isdigit() for row in rows)


def test_export_of_nothing_is_just_the_header(client):
    response = client.get("/sales/export.csv", params={"date_from": "2030-01-01"})
    assert response.status_code == 200
    lines = response.text.splitlines()
    assert len(lines) == 1
    assert lines[0].startswith("invoice_no,invoice_date,")
