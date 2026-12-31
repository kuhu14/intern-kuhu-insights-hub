"""The plain-English description of a run_sql query (app/services/sql_explain.py).

The queries are the ones llama3.1:8b wrote for the Week 9 question set, as
recorded in chat_log. No database and no model.
"""

import pytest

from app.services.sql_explain import FALLBACK, SCOPE_LINE, explain_sql

NET = "Net sales means every sale added up, with returns (credit notes) taken off."
GROSS = "Gross sales means sales before returns are taken off."
RETURNS = (
    "Returns are credit notes: goods sent back, counted here as a positive amount."
)
FY_2025_26 = "invoice_date >= '2025-04-01' AND invoice_date < '2026-04-01'"


@pytest.mark.parametrize(
    ("sql", "lines"),
    [
        (
            "SELECT ROUND(SUM(net_value), 2) AS net_sales FROM v_sales_scoped LIMIT 200",
            ["Calculates net sales.", NET],
        ),
        (
            "SELECT region, ROUND(SUM(net_value), 2) AS net_sales FROM v_sales_scoped "
            f"WHERE {FY_2025_26} GROUP BY region ORDER BY net_sales DESC LIMIT 200",
            [
                "Calculates net sales for each region.",
                "Only counts sales where the invoice date is between 1 April 2025 "
                "and 31 March 2026.",
                "Sorted from highest to lowest.",
                NET,
            ],
        ),
        (
            "SELECT sku_name, ROUND(SUM(net_value), 2) AS net_sales FROM v_sales_scoped "
            f"WHERE {FY_2025_26} GROUP BY sku_name ORDER BY net_sales DESC LIMIT 5",
            [
                "Calculates net sales for each product.",
                "Only counts sales where the invoice date is between 1 April 2025 "
                "and 31 March 2026.",
                "Sorted from highest to lowest, keeping the first 5.",
                NET,
            ],
        ),
        (
            "SELECT TO_CHAR(invoice_date, 'YYYY-MM') AS month, "
            "ROUND(SUM(net_value), 2) AS net_sales FROM v_sales_scoped "
            "GROUP BY month ORDER BY month LIMIT 200",
            ["Calculates net sales for each month.", "Sorted in date order.", NET],
        ),
        (
            "SELECT ROUND(-SUM(net_value) FILTER(WHERE is_return), 2) AS returns_value "
            "FROM v_sales_scoped LIMIT 200",
            ["Calculates the value of returns.", RETURNS],
        ),
        (
            "SELECT region, ROUND(100 * -SUM(net_value) FILTER(WHERE is_return) / "
            "SUM(net_value) FILTER(WHERE NOT is_return), 2) AS return_pct "
            "FROM v_sales_scoped GROUP BY region ORDER BY return_pct DESC LIMIT 200",
            [
                "Calculates the value of returns as a percentage of gross sales, "
                "for each region.",
                "Sorted from highest to lowest.",
                GROSS,
                RETURNS,
            ],
        ),
        (
            "SELECT ROUND(100 * SUM(net_value) FILTER(WHERE channel = 'Modern Trade') "
            f"/ SUM(net_value), 2) AS share_pct FROM v_sales_scoped WHERE {FY_2025_26}",
            [
                "Calculates net sales where the channel is Modern Trade as a "
                "percentage of net sales.",
                "Only counts sales where the invoice date is between 1 April 2025 "
                "and 31 March 2026.",
                NET,
            ],
        ),
        (
            "SELECT ROUND(CAST(AVG(net_value) AS DECIMAL), 2) AS average_net_value "
            "FROM v_sales_scoped WHERE channel = 'Chemist' AND is_return = FALSE",
            [
                "Calculates the average value per sales line.",
                "Only counts sales where the channel is Chemist and the line is not "
                "a return.",
            ],
        ),
        (
            "SELECT SUM(qty) AS units FROM v_sales_scoped WHERE region = 'West' "
            f"AND sku_name LIKE 'Zandu Balm%' AND {FY_2025_26}",
            [
                "Calculates units sold (returns taken off).",
                "Only counts sales where the region is West, the product name starts "
                "with Zandu Balm and the invoice date is between 1 April 2025 and "
                "31 March 2026.",
            ],
        ),
        (
            "SELECT COUNT(DISTINCT sku_code) FROM v_sales_scoped WHERE "
            "distributor_name = 'Patna Traders' "
            "AND TO_CHAR(invoice_date, 'YYYY-MM') = '2026-08'",
            [
                "Calculates the number of different products.",
                "Only counts sales where the distributor is Patna Traders and the "
                "invoice date is in August 2026.",
            ],
        ),
        (
            "SELECT distributor_name FROM v_sales_scoped WHERE state = 'Gujarat' "
            "GROUP BY distributor_name HAVING COUNT(*) FILTER(WHERE invoice_date >= "
            "'2026-09-01' AND invoice_date < '2026-10-01') = 0",
            [
                "Lists each distributor.",
                "Only counts sales where the state is Gujarat.",
                "Keeps only the distributors where the number of sales lines from "
                "1 September 2026 to 30 September 2026 is 0.",
            ],
        ),
        (
            "SELECT brand, ROUND(later_sales - earlier_sales, 2) AS growth FROM "
            "(SELECT brand, SUM(net_value) FILTER(WHERE invoice_date >= '2025-04-01' "
            "AND invoice_date < '2025-10-01') AS earlier_sales, SUM(net_value) "
            "FILTER(WHERE invoice_date >= '2026-04-01' AND invoice_date < "
            "'2026-10-01') AS later_sales FROM v_sales_scoped GROUP BY brand) AS p "
            "ORDER BY growth DESC",
            [
                "Calculates net sales from 1 April 2026 to 30 September 2026 minus "
                "net sales from 1 April 2025 to 30 September 2025, for each brand.",
                "Sorted from highest to lowest.",
                NET,
            ],
        ),
        (
            "SELECT * FROM v_sales_scoped WHERE brand IN ('Zandu', 'He') LIMIT 10",
            [
                "Lists the matching sales lines, with every detail.",
                "Only counts sales where the brand is Zandu or He.",
                "Shows at most 10 rows.",
            ],
        ),
    ],
)
def test_queries_are_described_in_plain_english(sql, lines):
    assert explain_sql(sql) == [*lines, SCOPE_LINE]


def test_every_description_says_it_is_only_the_users_data():
    assert explain_sql("SELECT region FROM v_sales_scoped")[-1] == SCOPE_LINE


@pytest.mark.parametrize(
    "sql",
    ["not sql at all (((", "DROP TABLE sales", "", "SELECT a FROM (VALUES (1)) AS t"],
)
def test_anything_it_cannot_read_gets_a_general_line_and_no_error(sql):
    assert explain_sql(sql) == FALLBACK


def test_no_sql_words_reach_the_user():
    sql = (
        "SELECT TO_CHAR(invoice_date, 'YYYY-MM') AS month, ROUND(SUM(net_value), 2) "
        "AS net_sales FROM v_sales_scoped WHERE brand = 'Kesh King' GROUP BY month "
        "ORDER BY month LIMIT 200"
    )
    text = " ".join(explain_sql(sql))
    for word in ("SELECT", "SUM(", "GROUP BY", "net_value", "v_sales_scoped", "LIMIT"):
        assert word not in text
