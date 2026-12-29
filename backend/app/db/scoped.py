"""Open a transaction that can only see one user's rows of v_sales_scoped.

v_sales_scoped (migration 0006) filters on two settings, app.region_scope and
app.brand_scope. scoped_connection() sets them from the logged-in user with
set_config(name, value, true). The true makes it the same as SET LOCAL: the
values last until the transaction ends. Unlike SET LOCAL, set_config takes
bind parameters, so a scope value is never pasted into the SQL text.

The transaction is read-only and is always rolled back, so nothing that runs
inside it can change data or leave a setting behind on the pooled connection.
"""

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Connection, Engine, text

from app.repositories.sales_repository import DataScope

# What the view treats as "no limit on this column". Not a real region or brand.
ALL = "*"

SET_SCOPE = text(
    "SELECT set_config('app.region_scope', :region, true),"
    " set_config('app.brand_scope', :brand, true)"
)


@contextmanager
def scoped_connection(engine: Engine, scope: DataScope) -> Iterator[Connection]:
    """A connection whose v_sales_scoped shows only the rows inside scope.

    with scoped_connection(engine, DataScope(region="North")) as conn:
        conn.execute(text("SELECT SUM(net_value) FROM v_sales_scoped"))
    """
    with engine.connect() as conn:
        transaction = conn.begin()
        try:
            conn.execute(text("SET TRANSACTION READ ONLY"))
            conn.execute(
                SET_SCOPE,
                {"region": scope.region or ALL, "brand": scope.brand or ALL},
            )
            yield conn
        finally:
            transaction.rollback()
