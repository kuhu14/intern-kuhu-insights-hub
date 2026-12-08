"""Week 7: row-level access. Each user only sees rows inside their scope.

Expected totals are from the access_test_cases sheet (Week 4 clean data).
"""

import csv
import io

import pytest

from tests.helpers import assert_error

# username -> (row_count, net_value) of GET /sales/summary with no filters
SCOPED_TOTALS = {
    "admin01": (5418, 60984552.24),  # no scope
    "rm_north": (1316, 14621494.11),  # region North
    "rm_west": (1359, 18726486.86),  # region West
    "bm_navratna": (1181, 13977896.17),  # brand Navratna
    "bm_boroplus": (722, 8001906.79),  # brand BoroPlus
    "analyst_south": (1376, 15657120.63),  # region South (any role can be scoped)
    "viewer_east_nav": (267, 2538502.05),  # region East AND brand Navratna
}


def summary(client, headers, **params):
    return client.get("/sales/summary", params=params, headers=headers)


@pytest.mark.parametrize("username", SCOPED_TOTALS)
def test_summary_is_limited_to_the_users_scope(anon_client, auth_headers, username):
    body = summary(anon_client, auth_headers(username)).json()
    assert (body["row_count"], body["net_value"]) == SCOPED_TOTALS[username]


def test_asking_for_your_own_region_works(anon_client, auth_headers):
    body = summary(anon_client, auth_headers("rm_north"), region="North").json()
    assert (body["row_count"], body["net_value"]) == SCOPED_TOTALS["rm_north"]


@pytest.mark.parametrize(
    "path", ["/sales", "/sales/summary", "/kpis", "/sales/export.csv"]
)
def test_region_outside_scope_is_403(anon_client, auth_headers, path):
    response = anon_client.get(
        path, params={"region": "West"}, headers=auth_headers("rm_north")
    )
    assert_error(response, 403, "OUT_OF_SCOPE")


def test_brand_outside_scope_is_403(anon_client, auth_headers):
    response = summary(anon_client, auth_headers("bm_zandu"), brand="Navratna")
    assert_error(response, 403, "OUT_OF_SCOPE")


def test_brand_scope_combines_with_a_region_filter(anon_client, auth_headers):
    body = summary(anon_client, auth_headers("bm_keshking"), region="South").json()
    assert (body["row_count"], body["net_value"]) == (189, 2369934.11)


def test_sales_rows_are_all_inside_the_scope(anon_client, auth_headers):
    headers = auth_headers("viewer_east_nav")
    body = anon_client.get("/sales", params={"page_size": 200}, headers=headers).json()
    assert body["total"] == 267
    assert {(row["region"], row["brand"]) for row in body["items"]} == {
        ("East", "Navratna")
    }


def test_kpis_use_the_scope(anon_client, auth_headers):
    body = anon_client.get("/kpis", headers=auth_headers("rm_west")).json()
    assert body["net_sales"] == SCOPED_TOTALS["rm_west"][1]


def test_groups_only_show_the_users_region(anon_client, auth_headers):
    body = summary(anon_client, auth_headers("rm_north"), group_by="region").json()
    assert [group["key"] for group in body["groups"]] == ["North"]


def test_export_is_limited_to_the_scope(anon_client, auth_headers):
    response = anon_client.get("/sales/export.csv", headers=auth_headers("rm_north"))
    rows = list(csv.DictReader(io.StringIO(response.text)))
    assert len(rows) == 1316
    assert {row["region"] for row in rows} == {"North"}


def test_lists_are_limited_to_the_scope(anon_client, auth_headers):
    rm_north = auth_headers("rm_north")
    assert anon_client.get("/regions", headers=rm_north).json() == ["North"]
    distributors = anon_client.get("/distributors", headers=rm_north).json()
    assert distributors and {d["region"] for d in distributors} == {"North"}

    bm_zandu = auth_headers("bm_zandu")
    assert anon_client.get("/brands", headers=bm_zandu).json() == ["Zandu"]
    skus = anon_client.get("/skus", headers=bm_zandu).json()
    assert skus and {sku["brand"] for sku in skus} == {"Zandu"}


def test_no_scope_sees_every_list_value(client):
    assert len(client.get("/regions").json()) == 4
    assert len(client.get("/brands").json()) == 8
