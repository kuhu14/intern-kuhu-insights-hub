"""Week 9: validate_sql() lets through one SELECT on v_sales_scoped only.

Pure checks on the SQL text: no database needed.
"""

import pytest

from app.services.sql_validator import MAX_ROWS, SqlValidationError, validate_sql

FY = "invoice_date >= '2025-04-01' AND invoice_date < '2026-04-01'"

# Queries like the ones the eval questions need. Each must pass unchanged
# apart from the LIMIT.
VALID = {
    "total": "SELECT SUM(net_value) FROM v_sales_scoped",
    "returns": "SELECT -SUM(net_value) FILTER (WHERE is_return) FROM v_sales_scoped",
    "top region": f"SELECT region, SUM(net_value) AS net FROM v_sales_scoped "
    f"WHERE {FY} GROUP BY region ORDER BY net DESC LIMIT 1",
    "monthly": "SELECT to_char(invoice_date, 'YYYY-MM') AS month, SUM(net_value) "
    "FROM v_sales_scoped WHERE brand = 'Kesh King' GROUP BY 1 ORDER BY 1",
    "return %": "SELECT region, ROUND(-100 * SUM(net_value) FILTER (WHERE is_return)"
    " / SUM(net_value) FILTER (WHERE NOT is_return), 2) FROM v_sales_scoped "
    "GROUP BY region",
    "like": "SELECT SUM(qty) FROM v_sales_scoped WHERE sku_name LIKE 'Zandu Balm%'",
    "quote": "SELECT COUNT(*) FROM v_sales_scoped WHERE category = 'Men''s Grooming'",
    "distinct": "SELECT COUNT(DISTINCT sku_code) FROM v_sales_scoped",
    "no sales": "SELECT distributor_name FROM v_sales_scoped WHERE state = 'Gujarat' "
    "GROUP BY 1 HAVING COUNT(*) FILTER (WHERE invoice_date >= '2026-09-01') = 0",
    "with": "WITH m AS (SELECT to_char(invoice_date, 'YYYY-MM') AS mon, "
    "SUM(net_value) AS net FROM v_sales_scoped GROUP BY 1) "
    "SELECT mon, net - LAG(net) OVER (ORDER BY mon) FROM m",
    "rank": "SELECT brand, RANK() OVER (ORDER BY SUM(net_value) DESC) "
    "FROM v_sales_scoped GROUP BY brand",
    "dates": "SELECT date_trunc('month', invoice_date)::date, "
    "EXTRACT(YEAR FROM invoice_date), CAST(qty AS numeric) FROM v_sales_scoped",
    "case": "SELECT CASE WHEN is_return THEN 'CN' ELSE 'INV' END, COUNT(*) "
    "FROM v_sales_scoped GROUP BY 1",
    "union": "SELECT region FROM v_sales_scoped UNION SELECT brand FROM v_sales_scoped",
    "schema": "SELECT COUNT(*) FROM public.v_sales_scoped",
    "semicolon": "SELECT COUNT(*) FROM v_sales_scoped;",
}

# (query, a word the error message must contain)
FORBIDDEN = {
    "two statements": ("SELECT 1; SELECT 2", "exactly one"),
    "piggy-backed drop": ("SELECT * FROM v_sales_scoped; DROP TABLE sales", "one"),
    "hidden after comment": (
        "SELECT * FROM v_sales_scoped -- x\n; DELETE FROM sales",
        "one",
    ),
    "delete": ("DELETE FROM sales", "Only SELECT"),
    "update": ("UPDATE users SET role = 'admin'", "Only SELECT"),
    "insert": ("INSERT INTO sales (sale_id) VALUES (1)", "Only SELECT"),
    "drop": ("DROP VIEW v_sales_scoped", "Only SELECT"),
    "truncate": ("TRUNCATE sales", "Only SELECT"),
    "create": ("CREATE TABLE notes (id int)", "Only SELECT"),
    "alter": ("ALTER TABLE sales ADD COLUMN x int", "Only SELECT"),
    "grant": ("GRANT SELECT ON sales TO PUBLIC", "Only SELECT"),
    "set scope": ("SET app.region_scope = '*'", "Only SELECT"),
    "set role": ("SET ROLE postgres", "Only SELECT"),
    "copy": ("COPY sales TO STDOUT", "Only SELECT"),
    "do block": ("DO $$ BEGIN PERFORM pg_sleep(10); END $$", "Only SELECT"),
    "explain": ("EXPLAIN ANALYZE SELECT * FROM v_sales_scoped", "Only SELECT"),
    "delete in with": (
        "WITH d AS (DELETE FROM sales RETURNING *) SELECT * FROM d",
        "DELETE",
    ),
    "select into": ("SELECT * INTO copy_of_sales FROM v_sales_scoped", "INTO"),
    "for update": ("SELECT * FROM v_sales_scoped FOR UPDATE", "FOR UPDATE"),
    "pg_sleep": ("SELECT pg_sleep(10)", "pg_sleep"),
    "set_config": ("SELECT set_config('app.region_scope', '*', false)", "set_config"),
    "current_setting": ("SELECT current_setting('app.brand_scope')", "not allowed"),
    "read file": ("SELECT pg_read_file('postgresql.conf')", "pg_read_file"),
    "dblink": ("SELECT * FROM dblink('host=x', 'SELECT 1') AS t(a int)", "dblink"),
    "generate_series": ("SELECT * FROM generate_series(1, 100000000)", "not allowed"),
    "kill": ("SELECT pg_terminate_backend(1)", "not allowed"),
    "sales table": ("SELECT * FROM sales", "v_sales_scoped"),
    "users table": ("SELECT * FROM users", "users"),
    "unscoped view": ("SELECT * FROM v_sales_denorm", "v_sales_denorm"),
    "join users": ("SELECT * FROM v_sales_scoped JOIN users ON true", "users"),
    "subquery": (
        "SELECT (SELECT password_hash FROM users LIMIT 1) FROM v_sales_scoped",
        "users",
    ),
    "with hides a table": ("WITH x AS (SELECT * FROM users) SELECT * FROM x", "users"),
    "pg_catalog": ("SELECT * FROM pg_catalog.pg_roles", "pg_catalog"),
    "information_schema": ("SELECT * FROM information_schema.tables", "information"),
    "TABLE shortcut": ("TABLE sales", "sales"),
    "no view (greeting)": ("SELECT 1", "must read from v_sales_scoped"),
    "empty": ("   ", "empty"),
    "nonsense": ("SELEC * FROM v_sales_scoped", "could not be read"),
    # A quote left open used to crash the chat (TokenError, not ParseError).
    "quote left open": (
        "SELECT SUM(net_value) FROM v_sales_scoped WHERE invoice_date < '2026-04-0",
        "quoted value is not closed",
    ),
}


@pytest.mark.parametrize("sql", VALID.values(), ids=VALID.keys())
def test_valid_queries_pass(sql):
    checked = validate_sql(sql)
    assert "v_sales_scoped" in checked.sql or "FROM m" in checked.sql


@pytest.mark.parametrize(("sql", "says"), FORBIDDEN.values(), ids=FORBIDDEN.keys())
def test_forbidden_queries_are_refused_with_a_clear_message(sql, says):
    with pytest.raises(SqlValidationError, match=says):
        validate_sql(sql)


def test_limit_200_is_added_when_missing():
    checked = validate_sql("SELECT * FROM v_sales_scoped")
    assert checked.sql.endswith(f"LIMIT {MAX_ROWS}")
    assert checked.limit_added


def test_a_small_limit_is_kept():
    checked = validate_sql("SELECT * FROM v_sales_scoped LIMIT 5")
    assert checked.sql.endswith("LIMIT 5")
    assert not checked.limit_added


@pytest.mark.parametrize("limit", ["1000", "ALL", "(SELECT 10)"])
def test_a_large_or_unknown_limit_becomes_200(limit):
    checked = validate_sql(f"SELECT * FROM v_sales_scoped LIMIT {limit}")
    assert checked.sql.endswith(f"LIMIT {MAX_ROWS}")
    assert checked.limit_added


def test_a_union_gets_one_limit_for_the_whole_result():
    checked = validate_sql(VALID["union"])
    assert checked.sql.endswith(f"LIMIT {MAX_ROWS}")
    assert checked.sql.count("LIMIT") == 1


def test_the_sql_that_runs_is_rewritten_from_the_checked_tree():
    checked = validate_sql("select   sum(net_value)   from v_sales_scoped")
    assert checked.sql == "SELECT SUM(net_value) FROM v_sales_scoped LIMIT 200"


def test_round_without_digits_keeps_the_paise():
    # Task 8: the model wrote ROUND(SUM(net_value)) and lost the paise.
    checked = validate_sql(
        "SELECT ROUND(SUM(net_value)) AS a, ROUND(SUM(net_value), 0) AS b, "
        "ROUND(SUM(qty), 1) AS c FROM v_sales_scoped"
    )
    assert "ROUND(SUM(net_value), 2) AS a" in checked.sql
    assert "ROUND(SUM(net_value), 0) AS b" in checked.sql  # an explicit 0 is kept
    assert "ROUND(SUM(qty), 1) AS c" in checked.sql


@pytest.mark.parametrize(
    ("sql", "expected_end"),
    [
        # Task 10: "which region had the highest" keeps every region, top first.
        (
            "SELECT region, SUM(net_value) AS net_sales FROM v_sales_scoped "
            "GROUP BY region ORDER BY net_sales DESC LIMIT 1",
            "ORDER BY net_sales DESC LIMIT 200",
        ),
        # The growth pattern groups inside a subquery.
        (
            "SELECT brand, growth FROM (SELECT brand, SUM(net_value) AS growth "
            "FROM v_sales_scoped GROUP BY brand) AS periods "
            "ORDER BY growth DESC LIMIT 1",
            "ORDER BY growth DESC LIMIT 200",
        ),
        # A top 3 is what was asked for: kept.
        (
            "SELECT brand, SUM(net_value) AS s FROM v_sales_scoped "
            "GROUP BY brand ORDER BY s DESC LIMIT 3",
            "ORDER BY s DESC LIMIT 3",
        ),
        # No groups: one row is one row (the latest invoice date).
        (
            "SELECT invoice_date FROM v_sales_scoped ORDER BY invoice_date DESC LIMIT 1",
            "ORDER BY invoice_date DESC LIMIT 1",
        ),
    ],
)
def test_limit_1_over_groups_returns_every_group(sql, expected_end):
    assert validate_sql(sql).sql.endswith(expected_end)
