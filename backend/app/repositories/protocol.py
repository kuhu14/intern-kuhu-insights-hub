from typing import Any, Protocol

from app.repositories.sales_repository import DataScope, SalesFilters


class SalesRepositoryProtocol(Protocol):
    """The public methods every sales repository must have.

    SalesRepository (CSV file) and PostgresSalesRepository both match this, so the
    service and routers work with either one without knowing which it is.

    Every data method takes the user's DataScope (row-level access, Week 7).
    """

    def filter(
        self,
        filters: SalesFilters,
        scope: DataScope,
        page: int = 1,
        page_size: int = 50,
        sort_by: str = "invoice_date",
        order: str = "asc",
    ) -> tuple[list[dict[str, Any]], int]: ...

    def aggregate(
        self,
        filters: SalesFilters,
        scope: DataScope,
        group_by: str | None = None,
        order: str | None = None,
        limit: int | None = None,
    ) -> dict[str, Any]: ...

    def kpis(self, filters: SalesFilters, scope: DataScope) -> dict[str, Any]: ...

    def sku_exists(self, sku_code: str) -> bool: ...

    def regions(self, scope: DataScope) -> list[str]: ...

    def brands(self, scope: DataScope) -> list[str]: ...

    def skus(self, scope: DataScope) -> list[dict[str, Any]]: ...

    def distributors(self, scope: DataScope) -> list[dict[str, Any]]: ...
