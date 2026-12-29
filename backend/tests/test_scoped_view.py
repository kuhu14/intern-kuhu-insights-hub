"""Week 9: v_sales_scoped shows each user only the rows inside their scope.

The scope comes from app.region_scope and app.brand_scope, set for one
transaction by scoped_connection(). Needs Postgres with "alembic upgrade head"
done; skipped when it is not reachable.
"""

from decimal import Decimal

import pytest
from sqlalchemy import text
from sqlalchemy.exc import InternalError

from app.db.scoped import scoped_connection
from app.repositories.sales_repository import DataScope
from tests.test_row_level import SCOPED_TOTALS

TOTALS = "SELECT COUNT(*), SUM(net_value) FROM v_sales_scoped"

# The same users as the Week 7 row-level tests, with their scope.
SCOPES = {
    "admin01": DataScope(),
    "rm_north": DataScope(region="North"),
    "rm_west": DataScope(region="West"),
    "bm_navratna": DataScope(brand="Navratna"),
    "bm_boroplus": DataScope(brand="BoroPlus"),
    "analyst_south": DataScope(region="South"),
    "viewer_east_nav": DataScope(region="East", brand="Navratna"),
}


@pytest.mark.parametrize("username", SCOPES)
def test_view_matches_the_week7_scoped_totals(db_engine, username):
    with scoped_connection(db_engine, SCOPES[username]) as conn:
        count, total = conn.execute(text(TOTALS)).one()
    assert (count, float(total)) == SCOPED_TOTALS[username]


def test_q03_top_region_in_fy_2025_26_for_admin_is_west(db_engine):
    query = (
        "SELECT region, SUM(net_value) AS net FROM v_sales_scoped "
        "WHERE invoice_date >= '2025-04-01' AND invoice_date < '2026-04-01' "
        "GROUP BY region ORDER BY net DESC LIMIT 1"
    )
    with scoped_connection(db_engine, DataScope()) as conn:
        assert conn.execute(text(query)).one() == ("West", Decimal("12445272.73"))


def test_rm_north_sees_only_north(db_engine):
    with scoped_connection(db_engine, DataScope(region="North")) as conn:
        regions = conn.scalars(text("SELECT DISTINCT region FROM v_sales_scoped"))
        assert list(regions) == ["North"]


def test_a_where_clause_cannot_widen_the_scope(db_engine):
    query = "SELECT COUNT(*) FROM v_sales_scoped WHERE region <> 'North'"
    with scoped_connection(db_engine, DataScope(region="North")) as conn:
        assert conn.scalar(text(query)) == 0


def test_view_has_the_extra_columns_for_the_assistant(db_engine):
    query = "SELECT city, category, pack_size FROM v_sales_scoped WHERE sale_id = 1"
    with scoped_connection(db_engine, DataScope()) as conn:
        city, category, pack_size = conn.execute(text(query)).one()
    assert city and category and pack_size


def test_no_rows_when_the_scope_was_never_set(db_engine):
    with db_engine.connect() as conn:
        assert conn.scalar(text("SELECT COUNT(*) FROM v_sales_scoped")) == 0


def test_scope_ends_with_the_transaction(db_engine):
    with scoped_connection(db_engine, DataScope()) as conn:
        conn.scalar(text("SELECT 1"))
        connection = conn.connection.dbapi_connection
    # Same physical connection, next transaction: the setting is gone.
    cursor = connection.cursor()
    cursor.execute("SELECT current_setting('app.region_scope', true)")
    assert cursor.fetchone()[0] in (None, "")
    cursor.execute("SELECT COUNT(*) FROM v_sales_scoped")
    assert cursor.fetchone()[0] == 0
    connection.rollback()


def test_scoped_connection_is_read_only(db_engine):
    with scoped_connection(db_engine, DataScope()) as conn:
        with pytest.raises(InternalError, match="read-only transaction"):
            conn.execute(text("DELETE FROM sales WHERE sale_id = 1"))
