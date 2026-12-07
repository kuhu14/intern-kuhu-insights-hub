from tests.helpers import assert_error


def all_rows(client, **params):
    """Every matching row, page by page, in the order the API returns them."""
    rows, page = [], 1
    while True:
        body = client.get(
            "/sales", params={**params, "page": page, "page_size": 200}
        ).json()
        rows += body["items"]
        if len(rows) >= body["total"]:
            return rows, body["total"]
        page += 1


def test_default_order_is_oldest_first(client):
    default = client.get("/sales").json()["items"]
    explicit = client.get(
        "/sales", params={"sort_by": "invoice_date", "order": "asc"}
    ).json()["items"]
    assert default == explicit
    dates = [row["invoice_date"] for row in default]
    assert dates == sorted(dates)


def test_net_value_desc_sorts_every_row_before_paging(client):
    rows, total = all_rows(client, sort_by="net_value", order="desc")
    values = [row["net_value"] for row in rows]
    assert values == sorted(values, reverse=True)
    # Ties are broken the same way on every page, so no row is repeated or lost.
    assert len({row["invoice_no"] for row in rows}) == total == 5418


def test_newest_first(client):
    items = client.get(
        "/sales", params={"sort_by": "invoice_date", "order": "desc"}
    ).json()["items"]
    dates = [row["invoice_date"] for row in items]
    assert dates == sorted(dates, reverse=True)
    assert dates[0].startswith("2026-09")


def test_quantity_asc_puts_returns_first(client):
    items = client.get("/sales", params={"sort_by": "qty", "order": "asc"}).json()[
        "items"
    ]
    quantities = [row["qty"] for row in items]
    assert quantities == sorted(quantities)
    # Returns have negative quantities, so they come before every sale.
    assert items[0]["is_return"] is True


def test_text_sort_works_with_filters(client):
    rows, _ = all_rows(client, region="South", sort_by="brand", order="asc")
    brands = [row["brand"] for row in rows]
    assert brands == sorted(brands)
    assert {row["region"] for row in rows} == {"South"}


def test_sort_by_unknown_column_is_rejected(client):
    assert_error(
        client.get("/sales", params={"sort_by": "password"}), 422, "VALIDATION_ERROR"
    )
    assert_error(
        client.get("/sales", params={"sort_by": "qty", "order": "up"}),
        422,
        "VALIDATION_ERROR",
    )
