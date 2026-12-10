"""Sales repository backed by Postgres (the v_sales_denorm view and master tables).

Same public methods and return shapes as the CSV-backed SalesRepository, so the
service, routers and tests do not change.
"""

from typing import Any

from sqlalchemy import (
    Boolean,
    ColumnElement,
    Date,
    Engine,
    Integer,
    Numeric,
    Select,
    String,
    column,
    func,
    literal,
    select,
    table,
)

from app.db.models import Brand, Distributor, Region, Sku, State
from app.repositories.sales_repository import DataScope, SalesFilters

# The view is not a model (Alembic must not try to create it), so describe the
# columns we read from it here.
v_sales = table(
    "v_sales_denorm",
    column("invoice_no", String),
    column("invoice_date", Date),
    column("region", String),
    column("state", String),
    column("dist_code", String),
    column("distributor_name", String),
    column("sku_code", String),
    column("sku_name", String),
    column("brand", String),
    column("channel", String),
    column("qty", Integer),
    column("net_value", Numeric(12, 2)),
    column("is_return", Boolean),
)

# The columns returned for each sale, in the Week 3 API order.
SALE_COLUMNS = [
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

# Maps the public group_by names to the expression used for grouping.
GROUP_EXPRESSIONS: dict[str, ColumnElement[Any]] = {
    "region": v_sales.c.region,
    "state": v_sales.c.state,
    "brand": v_sales.c.brand,
    "sku": v_sales.c.sku_code,
    "channel": v_sales.c.channel,
    "month": func.to_char(v_sales.c.invoice_date, "YYYY-MM"),
}

# Text columns of the sales list, sorted like the file repository (see _sorted).
TEXT_SORT_COLUMNS = {"distributor_name", "sku_name", "brand", "channel"}

# Groups whose display label is another column (all other groups use the key).
LABEL_EXPRESSIONS: dict[str, ColumnElement[Any]] = {"sku": v_sales.c.sku_name}


def _sorted(expression: ColumnElement[Any]) -> ColumnElement[Any]:
    # COLLATE "C" sorts by plain character codes, like Python's sorted(), so the
    # order matches the file repository whatever the database's locale is.
    return expression.collate("C")


class PostgresSalesRepository:
    """Reads sales from Postgres. All SQL in the app lives here."""

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def _where(self, query: Select, filters: SalesFilters, scope: DataScope) -> Select:
        # The user's scope first: every sales query goes through here.
        if scope.region is not None:
            query = query.where(v_sales.c.region == scope.region)
        if scope.brand is not None:
            query = query.where(v_sales.c.brand == scope.brand)

        for name in ("region", "state", "brand", "sku_code", "channel"):
            value = getattr(filters, name)
            if value is not None:
                # str() turns enums such as Channel.GENERAL_TRADE into "General Trade".
                query = query.where(v_sales.c[name] == str(value))

        if filters.date_from is not None:
            query = query.where(v_sales.c.invoice_date >= filters.date_from)
        if filters.date_to is not None:
            # date_to is inclusive, the same as the file repository.
            query = query.where(v_sales.c.invoice_date <= filters.date_to)
        if filters.is_return is not None:
            query = query.where(v_sales.c.is_return == filters.is_return)

        return query

    def filter(
        self,
        filters: SalesFilters,
        scope: DataScope,
        page: int = 1,
        page_size: int = 50,
        sort_by: str = "invoice_date",
        order: str = "asc",
    ) -> tuple[list[dict[str, Any]], int]:
        """Return (rows for the requested page, total matching rows).

        All matching rows are sorted before paging. Ties are broken by date and
        then invoice number, so every row appears on exactly one page.
        """
        sort_key: ColumnElement[Any] = v_sales.c[sort_by]
        if sort_by in TEXT_SORT_COLUMNS:
            sort_key = _sorted(sort_key)
        sort_keys = [sort_key.desc() if order == "desc" else sort_key.asc()]
        if sort_by != "invoice_date":
            sort_keys.append(v_sales.c.invoice_date)
        sort_keys.append(v_sales.c.invoice_no)

        count_query = self._where(
            select(func.count()).select_from(v_sales), filters, scope
        )
        page_query = (
            self._where(
                select(*(v_sales.c[name] for name in SALE_COLUMNS)), filters, scope
            )
            # Stable order so pagination always returns the same rows per page.
            .order_by(*sort_keys)
            .limit(page_size)
            .offset((page - 1) * page_size)
        )

        with self._engine.connect() as conn:
            total = conn.scalar(count_query)
            rows = conn.execute(page_query).mappings().all()

        items = [
            {
                **row,
                "invoice_date": row["invoice_date"].isoformat(),
                "qty": float(row["qty"]),
                "net_value": float(row["net_value"]),
            }
            for row in rows
        ]
        return items, total

    def aggregate(
        self,
        filters: SalesFilters,
        scope: DataScope,
        group_by: str | None = None,
        order: str | None = None,
        limit: int | None = None,
    ) -> dict[str, Any]:
        """Return overall totals, plus per-group totals when group_by is given.

        Groups are sorted by key, or by net_value when order is "asc" or "desc".
        limit keeps only the first N groups after sorting.
        """
        measures = [
            func.coalesce(func.sum(v_sales.c.net_value), 0).label("net_value"),
            func.coalesce(func.sum(v_sales.c.qty), 0).label("quantity"),
            func.count().label("row_count"),
        ]
        totals_query = self._where(
            select(*measures).select_from(v_sales), filters, scope
        )

        with self._engine.connect() as conn:
            totals = conn.execute(totals_query).one()
            result: dict[str, Any] = {
                "net_value": round(float(totals.net_value), 2),
                "quantity": float(totals.quantity),
                "row_count": totals.row_count,
                "groups": None,
            }

            if group_by is not None:
                key = GROUP_EXPRESSIONS[group_by].label("key")
                # Every row in a group has the same label, so min() just picks it.
                label = func.min(
                    LABEL_EXPRESSIONS.get(group_by, GROUP_EXPRESSIONS[group_by])
                ).label("label")
                net_value = measures[0]
                sort_keys = [_sorted(key)]
                if order == "desc":
                    sort_keys.insert(0, net_value.desc())
                elif order == "asc":
                    sort_keys.insert(0, net_value.asc())
                groups_query = (
                    self._where(
                        select(key, label, *measures).select_from(v_sales),
                        filters,
                        scope,
                    )
                    .group_by(key)
                    .order_by(*sort_keys)
                    .limit(limit)
                )
                result["groups"] = [
                    {
                        "key": str(row.key),
                        "label": str(row.label),
                        "net_value": round(float(row.net_value), 2),
                        "quantity": float(row.quantity),
                        "row_count": row.row_count,
                    }
                    for row in conn.execute(groups_query)
                ]

        return result

    def kpis(self, filters: SalesFilters, scope: DataScope) -> dict[str, Any]:
        """Return the dashboard's headline numbers for the filtered rows."""
        net_value = v_sales.c.net_value
        query = self._where(
            select(
                func.coalesce(func.sum(net_value), 0).label("net_sales"),
                func.coalesce(func.sum(v_sales.c.qty), 0).label("quantity"),
                func.coalesce(
                    func.sum(net_value).filter(v_sales.c.is_return.is_(False)), 0
                ).label("gross_sales"),
                func.coalesce(
                    func.sum(net_value).filter(v_sales.c.is_return.is_(True)), 0
                ).label("returns_value"),
                func.count(v_sales.c.dist_code.distinct()).label("active_distributors"),
                func.count(v_sales.c.sku_code.distinct()).label("active_skus"),
            ).select_from(v_sales),
            filters,
            scope,
        )
        with self._engine.connect() as conn:
            row = conn.execute(query).one()
        return {
            "net_sales": round(float(row.net_sales), 2),
            "quantity": float(row.quantity),
            "gross_sales": round(float(row.gross_sales), 2),
            # Return rows have negative net values; report them as a positive number.
            "returns_value": round(abs(float(row.returns_value)), 2),
            "active_distributors": row.active_distributors,
            "active_skus": row.active_skus,
        }

    def sku_exists(self, sku_code: str) -> bool:
        query = select(literal(True)).where(Sku.sku_code == sku_code)
        with self._engine.connect() as conn:
            return conn.scalar(query) is not None

    def regions(self, scope: DataScope) -> list[str]:
        query = select(Region.region_name).order_by(_sorted(Region.region_name))
        if scope.region is not None:
            query = query.where(Region.region_name == scope.region)
        with self._engine.connect() as conn:
            return list(conn.scalars(query))

    def brands(self, scope: DataScope) -> list[str]:
        query = select(Brand.brand_name).order_by(_sorted(Brand.brand_name))
        if scope.brand is not None:
            query = query.where(Brand.brand_name == scope.brand)
        with self._engine.connect() as conn:
            return list(conn.scalars(query))

    def skus(self, scope: DataScope) -> list[dict[str, Any]]:
        query = (
            select(Sku.sku_code, Sku.sku_name, Brand.brand_name.label("brand"))
            .join(Brand, Sku.brand_id == Brand.brand_id)
            .order_by(_sorted(Sku.sku_code))
        )
        if scope.brand is not None:
            query = query.where(Brand.brand_name == scope.brand)
        with self._engine.connect() as conn:
            return [dict(row) for row in conn.execute(query).mappings()]

    def distributors(self, scope: DataScope) -> list[dict[str, Any]]:
        query = (
            select(
                Distributor.distributor_code.label("dist_code"),
                Distributor.distributor_name,
                Region.region_name.label("region"),
                State.state_name.label("state"),
            )
            .join(State, Distributor.state_id == State.state_id)
            .join(Region, State.region_id == Region.region_id)
            .order_by(_sorted(Distributor.distributor_code))
        )
        if scope.region is not None:
            query = query.where(Region.region_name == scope.region)
        with self._engine.connect() as conn:
            return [dict(row) for row in conn.execute(query).mappings()]
