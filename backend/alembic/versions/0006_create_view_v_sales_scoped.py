"""create view v_sales_scoped: the only thing the Week 9 SQL assistant can read

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-15

The same rows and columns as v_sales_denorm (Week 4), plus city, category and
pack_size, but limited to one user's region and brand. The view reads the scope
from two settings that the app sets at the start of each request's transaction:

    SET LOCAL app.region_scope = 'North';   -- or '*' for every region
    SET LOCAL app.brand_scope  = '*';       -- or one brand, e.g. 'Zandu'

The app does this in app/db/scoped.py, from the logged-in user. SET LOCAL ends
with the transaction, so the next request on the same pooled connection
cannot see the previous user's scope.

It fails closed. If a setting was never set, current_setting(..., true)
returns NULL; after a transaction that set it ends, it returns ''. Neither
equals a region, a brand or '*', so the view returns no rows instead of
everything.

security_barrier makes Postgres apply this WHERE before any condition in the
caller's query, so a function in that query cannot see rows outside the scope.

Anyone can run SET on an app.* setting, so the view alone does not stop a user
from widening their own scope. The SQL tool only runs one SELECT that has been
checked to contain no SET and no set_config() (Week 9, Task 4).

Alembic autogenerate does not track views, so this migration is hand-written.
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

CREATE_VIEW = """
CREATE VIEW v_sales_scoped WITH (security_barrier) AS
SELECT
    s.sale_id,
    s.invoice_no,
    s.invoice_date,
    r.region_name      AS region,
    st.state_name      AS state,
    d.city,
    d.distributor_code AS dist_code,
    d.distributor_name,
    k.sku_code,
    k.sku_name,
    b.brand_name       AS brand,
    k.category,
    k.pack_size,
    s.channel,
    s.quantity         AS qty,
    s.net_value,
    s.is_return
FROM sales s
JOIN distributors d ON d.distributor_id = s.distributor_id
JOIN states st      ON st.state_id      = d.state_id
JOIN regions r      ON r.region_id      = st.region_id
JOIN skus k         ON k.sku_id         = s.sku_id
JOIN brands b       ON b.brand_id       = k.brand_id
WHERE (current_setting('app.region_scope', true) = '*'
       OR r.region_name = current_setting('app.region_scope', true))
  AND (current_setting('app.brand_scope', true) = '*'
       OR b.brand_name = current_setting('app.brand_scope', true))
"""


def upgrade() -> None:
    op.execute(CREATE_VIEW)


def downgrade() -> None:
    op.execute("DROP VIEW IF EXISTS v_sales_scoped")
