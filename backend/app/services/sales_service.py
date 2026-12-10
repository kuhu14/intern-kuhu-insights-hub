import csv
import io
from collections.abc import Callable
from typing import Any

from app.errors import AuthError, NotFoundError
from app.repositories.protocol import SalesRepositoryProtocol
from app.repositories.sales_repository import DataScope, SalesFilters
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
    """Business logic between the routers and the repository.

    Made once per request for the logged-in user: their scope is passed to
    every repository call, so they only ever see their own rows.
    """

    def __init__(self, repository: SalesRepositoryProtocol, scope: DataScope) -> None:
        self._repository = repository
        self._scope = scope

    def _check_scope(self, params: SalesFilterParams) -> None:
        """403 if the user asks for a region or brand outside their scope."""
        scope = self._scope
        if scope.region and params.region and str(params.region) != scope.region:
            raise AuthError(
                403,
                "OUT_OF_SCOPE",
                f"You can only see the {scope.region} region.",
            )
        if scope.brand and params.brand and params.brand != scope.brand:
            raise AuthError(
                403,
                "OUT_OF_SCOPE",
                f"You can only see the {scope.brand} brand.",
            )

    def _filters(self, params: SalesFilterParams) -> SalesFilters:
        """Check the request against the scope and the SKU list, then filter."""
        self._check_scope(params)
        self._check_sku(params.sku_code)
        return to_filters(params)

    def _check_sku(self, sku_code: str | None) -> None:
        if sku_code is not None and not self._repository.sku_exists(sku_code):
            raise NotFoundError("SKU_NOT_FOUND", f"Unknown sku_code: {sku_code}")

    def list_sales(self, params: SalesListParams) -> dict[str, Any]:
        items, total = self._repository.filter(
            self._filters(params),
            self._scope,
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
        return self._repository.aggregate(
            self._filters(params),
            self._scope,
            group_by=params.group_by,
            order=params.order,
            limit=params.limit,
        )

    def kpis(self, params: SalesFilterParams) -> dict[str, Any]:
        totals = self._repository.kpis(self._filters(params), self._scope)
        gross = totals["gross_sales"]
        return_pct = totals["returns_value"] / gross * 100 if gross > 0 else 0.0
        return {**totals, "return_pct": round(return_pct, 2)}

    def export_csv(self, params: SalesExportParams) -> str:
        """Every matching row as CSV text, with a header row."""
        filters = self._filters(params)
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow(EXPORT_COLUMNS)
        page = 1
        while True:
            # In batches, so one request never asks the database for everything.
            items, total = self._repository.filter(
                filters,
                self._scope,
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
        return self._repository.regions(self._scope)

    def brands(self) -> list[str]:
        return self._repository.brands(self._scope)

    def skus(self) -> list[dict[str, Any]]:
        return self._repository.skus(self._scope)

    def distributors(self) -> list[dict[str, Any]]:
        return self._repository.distributors(self._scope)
