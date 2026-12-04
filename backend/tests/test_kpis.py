from tests.helpers import assert_error


def test_kpis_without_filters(client):
    response = client.get("/kpis")
    assert response.status_code == 200
    assert response.json() == {
        "net_sales": 60984552.24,
        "quantity": 568254.0,
        "gross_sales": 61173055.1,
        "returns_value": 188502.86,
        "return_pct": 0.31,
        "active_distributors": 24,
        "active_skus": 23,
    }


def test_kpis_for_south_match_the_summary(client):
    kpis = client.get("/kpis", params={"region": "South"}).json()
    summary = client.get("/sales/summary", params={"region": "South"}).json()
    assert kpis["net_sales"] == summary["net_value"] == 15657120.63
    assert kpis["quantity"] == summary["quantity"]
    assert kpis["active_distributors"] == 6


def test_kpis_net_sales_is_gross_minus_returns(client):
    body = client.get("/kpis", params={"brand": "Navratna"}).json()
    assert body["returns_value"] > 0
    assert round(body["gross_sales"] - body["returns_value"], 2) == body["net_sales"]
    expected_pct = round(body["returns_value"] / body["gross_sales"] * 100, 2)
    assert body["return_pct"] == expected_pct


def test_kpis_with_no_matching_rows_are_zero(client):
    body = client.get(
        "/kpis", params={"date_from": "2030-01-01", "date_to": "2030-01-31"}
    ).json()
    assert body == {
        "net_sales": 0.0,
        "quantity": 0.0,
        "gross_sales": 0.0,
        "returns_value": 0.0,
        "return_pct": 0.0,
        "active_distributors": 0,
        "active_skus": 0,
    }


def test_kpis_for_returns_only_do_not_divide_by_zero(client):
    body = client.get("/kpis", params={"is_return": "true"}).json()
    assert body["gross_sales"] == 0.0
    assert body["returns_value"] == 188502.86
    assert body["return_pct"] == 0.0


def test_kpis_reject_bad_filters(client):
    assert_error(
        client.get(
            "/kpis", params={"date_from": "2026-02-01", "date_to": "2026-01-01"}
        ),
        422,
        "VALIDATION_ERROR",
    )
    assert_error(client.get("/kpis", params={"sku_code": "NOPE"}), 404, "SKU_NOT_FOUND")
