from tests.helpers import assert_error


def test_top_10_skus_by_net_sales(client):
    body = client.get(
        "/sales/summary", params={"group_by": "sku", "order": "desc", "limit": 10}
    ).json()
    groups = body["groups"]
    assert len(groups) == 10
    assert groups[0] == {
        "key": "EM-1007",
        "label": "Kesh King Ayurvedic Oil 200 ml",
        "net_value": 3956206.23,
        "quantity": groups[0]["quantity"],
        "row_count": groups[0]["row_count"],
    }
    values = [group["net_value"] for group in groups]
    assert values == sorted(values, reverse=True)
    # The totals still cover every row, not just the top 10.
    assert body["net_value"] == 60984552.24


def test_order_asc_puts_the_smallest_region_first(client):
    groups = client.get(
        "/sales/summary", params={"group_by": "region", "order": "asc"}
    ).json()["groups"]
    assert [group["key"] for group in groups] == ["East", "North", "South", "West"]
    assert groups[0]["net_value"] == 11979450.64


def test_largest_brand_is_navratna(client):
    body = client.get(
        "/sales/summary", params={"group_by": "brand", "order": "desc", "limit": 1}
    ).json()
    [top] = body["groups"]
    assert top["key"] == top["label"] == "Navratna"
    assert round(top["net_value"] / body["net_value"] * 100, 1) == 22.9


def test_limit_without_order_keeps_key_order(client):
    groups = client.get(
        "/sales/summary", params={"group_by": "region", "limit": 2}
    ).json()["groups"]
    assert [group["key"] for group in groups] == ["East", "North"]


def test_limit_larger_than_the_groups_returns_them_all(client):
    groups = client.get(
        "/sales/summary", params={"group_by": "region", "limit": 100}
    ).json()["groups"]
    assert len(groups) == 4


def test_monthly_trend_has_18_months_peaking_in_june_2026(client):
    groups = client.get("/sales/summary", params={"group_by": "month"}).json()["groups"]
    assert len(groups) == 18
    assert (groups[0]["key"], groups[-1]["key"]) == ("2025-04", "2026-09")
    peak = max(groups, key=lambda group: group["net_value"])
    assert (peak["key"], peak["net_value"]) == ("2026-06", 4111652.01)


def test_bad_limit_and_order_are_rejected(client):
    for params in (
        {"group_by": "sku", "limit": 0},
        {"group_by": "sku", "limit": 101},
        {"group_by": "sku", "order": "biggest"},
        {"limit": 10},
        {"order": "desc"},
    ):
        assert_error(
            client.get("/sales/summary", params=params), 422, "VALIDATION_ERROR"
        )
