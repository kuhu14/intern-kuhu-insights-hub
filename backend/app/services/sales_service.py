import csv
import io
from collections.abc import Callable
from typing import Any

from app.errors import NotFoundError
from app.repositories.protocol import SalesRepositoryProtocol
from app.repositories.sales_repository import SalesFilters
from app.schemas.sales import (
    SaleItem,
    SalesExportParams,
    SalesFilterParams,
    SalesListParams,
    SalesSummaryParams,
)

# The export has the same columns, in the same order, as a /sales item.
EXPORT_COLUMNS = list(SaleItem.model_fields)
EXPORT_BATCH_SIZE = 1000


def safe_text(value: Any) -> str:
    """A text cell that Excel will not run as a formula (CSV injection)."""
    text = str(value)
    if text.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + text
    return text


# Numbers and true/false are written plainly; everything else is text.
EXPORT_FORMATS: dict[str, Callable[[Any], str]] = {
    "qty": lambda value: str(int(value)),
    "net_value": lambda value: f"{value:.2f}",
    "is_return": lambda value: "true" if value else "false",
}


def to_filters(params: SalesFilterParams) -> SalesFilters:
    """Turn validated API query parameters into the repository's filter object."""
    return SalesFilters(
        region=params.region,
        state=params.state,
        brand=params.brand,
        sku_code=params.sku_code,
        channel=params.channel,
        date_from=params.date_from,
        date_to=params.date_to,
        is_return=params.is_return,
    )


class SalesService:
    """Business logic between the routers and the repository."""

    def __init__(self, repository: SalesRepositoryProtocol) -> None:
        self._repository = repository

    def _check_sku(self, sku_code: str | None) -> None:
        if sku_code is not None and not self._repository.sku_exists(sku_code):
            raise NotFoundError("SKU_NOT_FOUND", f"Unknown sku_code: {sku_code}")

    def list_sales(self, params: SalesListParams) -> dict[str, Any]:
        self._check_sku(params.sku_code)
        items, total = self._repository.filter(
            to_filters(params),
            page=params.page,
            page_size=params.page_size,
            sort_by=params.sort_by.value,
            order=params.order.value,
        )
        return {
            "items": items,
            "page": params.page,
            "page_size": params.page_size,
            "total": total,
        }

    def summarize(self, params: SalesSummaryParams) -> dict[str, Any]:
        self._check_sku(params.sku_code)
        return self._repository.aggregate(
            to_filters(params),
            group_by=params.group_by,
            order=params.order,
            limit=params.limit,
        )

    def kpis(self, params: SalesFilterParams) -> dict[str, Any]:
        self._check_sku(params.sku_code)
        totals = self._repository.kpis(to_filters(params))
        gross = totals["gross_sales"]
        return_pct = totals["returns_value"] / gross * 100 if gross > 0 else 0.0
        return {**totals, "return_pct": round(return_pct, 2)}

    def export_csv(self, params: SalesExportParams) -> str:
        """Every matching row as CSV text, with a header row."""
        self._check_sku(params.sku_code)
        filters = to_filters(params)
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow(EXPORT_COLUMNS)
        page = 1
        while True:
            # In batches, so one request never asks the database for everything.
            items, total = self._repository.filter(
                filters,
                page=page,
                page_size=EXPORT_BATCH_SIZE,
                sort_by=params.sort_by.value,
                order=params.order.value,
            )
            for item in items:
                writer.writerow(
                    EXPORT_FORMATS.get(column, safe_text)(item[column])
                    for column in EXPORT_COLUMNS
                )
            if page * EXPORT_BATCH_SIZE >= total:
                return buffer.getvalue()
            page += 1

    def regions(self) -> list[str]:
        return self._repository.regions()

    def brands(self) -> list[str]:
        return self._repository.brands()

    def skus(self) -> list[dict[str, Any]]:
        return self._repository.skus()

    def distributors(self) -> list[dict[str, Any]]:
        return self._repository.distributors()
