from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd

# Maps the public group_by names to the column used for grouping.
GROUP_COLUMNS: dict[str, str] = {
    "region": "region",
    "state": "state",
    "brand": "brand",
    "sku": "sku_code",
    "channel": "channel",
    "month": "month",
}

# Groups whose display label is another column (all other groups use the key).
LABEL_COLUMNS: dict[str, str] = {"sku": "sku_name"}


@dataclass(frozen=True)
class SalesFilters:
    """Optional filters shared by filter() and aggregate(). None means 'no filter'."""

    region: str | None = None
    state: str | None = None
    brand: str | None = None
    sku_code: str | None = None
    channel: str | None = None
    date_from: date | None = None
    date_to: date | None = None
    is_return: bool | None = None


@dataclass(frozen=True)
class DataScope:
    """The rows a user may see, from their region_scope and brand_scope.

    None means no limit on that column; DataScope() sees everything. Every
    repository method takes one, so no query can forget it.
    """

    region: str | None = None
    brand: str | None = None


class SalesRepository:
    """The only place in the app that touches pandas or the CSV file."""

    def __init__(self, csv_path: Path) -> None:
        df = pd.read_csv(csv_path)
        df["invoice_date"] = pd.to_datetime(df["invoice_date"], format="%Y-%m-%d")
        df["month"] = df["invoice_date"].dt.strftime("%Y-%m")
        df["qty"] = df["qty"].astype(float)
        # Stable order so pagination always returns the same rows per page.
        self._df = df.sort_values(["invoice_date", "invoice_no"]).reset_index(drop=True)

    def _scoped(self, scope: DataScope) -> pd.DataFrame:
        """Only the rows inside the user's scope. Every query starts here."""
        df = self._df
        if scope.region is not None:
            df = df[df["region"] == scope.region]
        if scope.brand is not None:
            df = df[df["brand"] == scope.brand]
        return df

    def _apply_filters(self, filters: SalesFilters, scope: DataScope) -> pd.DataFrame:
        df = self._scoped(scope)
        mask = pd.Series(True, index=df.index)

        for column in ("region", "state", "brand", "sku_code", "channel"):
            value = getattr(filters, column)
            if value is not None:
                mask &= df[column] == value

        if filters.date_from is not None:
            mask &= df["invoice_date"] >= pd.Timestamp(filters.date_from)
        if filters.date_to is not None:
            # date_to is inclusive; dates have no time part, so <= is enough.
            mask &= df["invoice_date"] <= pd.Timestamp(filters.date_to)
        if filters.is_return is not None:
            mask &= df["is_return"] == filters.is_return

        return df[mask]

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
        matched = self._apply_filters(filters, scope)
        total = len(matched)
        if (sort_by, order) != ("invoice_date", "asc"):
            keys = list(dict.fromkeys([sort_by, "invoice_date", "invoice_no"]))
            matched = matched.sort_values(
                keys, ascending=[order == "asc"] + [True] * (len(keys) - 1)
            )

        start = (page - 1) * page_size
        page_df = matched.iloc[start : start + page_size].drop(columns=["month"])
        page_df = page_df.assign(
            invoice_date=page_df["invoice_date"].dt.strftime("%Y-%m-%d")
        )
        return page_df.to_dict(orient="records"), total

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
        matched = self._apply_filters(filters, scope)
        result: dict[str, Any] = {
            "net_value": round(float(matched["net_value"].sum()), 2),
            "quantity": float(matched["qty"].sum()),
            "row_count": len(matched),
            "groups": None,
        }

        if group_by is not None:
            column = GROUP_COLUMNS[group_by]
            label_column = LABEL_COLUMNS.get(group_by, column)
            grouped = (
                matched.groupby(column)
                .agg(
                    label=(label_column, "first"),
                    net_value=("net_value", "sum"),
                    quantity=("qty", "sum"),
                    row_count=("invoice_no", "count"),
                )
                .sort_index()
            )
            if order is not None:
                # A stable sort keeps equal values in key order.
                grouped = grouped.sort_values(
                    "net_value", ascending=order == "asc", kind="stable"
                )
            if limit is not None:
                grouped = grouped.head(limit)
            result["groups"] = [
                {
                    "key": str(key),
                    "label": str(row.label),
                    "net_value": round(float(row.net_value), 2),
                    "quantity": float(row.quantity),
                    "row_count": int(row.row_count),
                }
                for key, row in grouped.iterrows()
            ]

        return result

    def kpis(self, filters: SalesFilters, scope: DataScope) -> dict[str, Any]:
        """Return the dashboard's headline numbers for the filtered rows."""
        matched = self._apply_filters(filters, scope)
        returns = matched["is_return"]
        return {
            "net_sales": round(float(matched["net_value"].sum()), 2),
            "quantity": float(matched["qty"].sum()),
            "gross_sales": round(float(matched.loc[~returns, "net_value"].sum()), 2),
            # Return rows have negative net values; report them as a positive number.
            "returns_value": round(
                abs(float(matched.loc[returns, "net_value"].sum())), 2
            ),
            "active_distributors": int(matched["dist_code"].nunique()),
            "active_skus": int(matched["sku_code"].nunique()),
        }

    def sku_exists(self, sku_code: str) -> bool:
        return bool((self._df["sku_code"] == sku_code).any())

    def _distinct(self, columns: list[str], scope: DataScope) -> list[dict[str, Any]]:
        df = self._scoped(scope)
        unique_rows = df[columns].drop_duplicates().sort_values(columns)
        return unique_rows.to_dict(orient="records")

    def regions(self, scope: DataScope) -> list[str]:
        return [row["region"] for row in self._distinct(["region"], scope)]

    def brands(self, scope: DataScope) -> list[str]:
        return [row["brand"] for row in self._distinct(["brand"], scope)]

    def skus(self, scope: DataScope) -> list[dict[str, Any]]:
        return self._distinct(["sku_code", "sku_name", "brand"], scope)

    def distributors(self, scope: DataScope) -> list[dict[str, Any]]:
        columns = ["dist_code", "distributor_name", "region", "state"]
        return self._distinct(columns, scope)
