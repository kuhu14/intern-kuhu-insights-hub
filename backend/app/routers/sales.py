from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Response

from app.dependencies import get_current_user, get_sales_service, require_permission
from app.schemas.errors import AUTH_ERROR_RESPONSES, ERROR_RESPONSES
from app.schemas.sales import (
    SalesExportParams,
    SalesListParams,
    SalesPage,
    SalesSummary,
    SalesSummaryParams,
)
from app.services.sales_service import SalesService

# Every route here needs a logged-in user (401 without a valid token).
router = APIRouter(
    prefix="/sales",
    tags=["sales"],
    responses={**ERROR_RESPONSES, **AUTH_ERROR_RESPONSES},
    dependencies=[Depends(get_current_user)],
)

ServiceDep = Annotated[SalesService, Depends(get_sales_service)]


@router.get("", response_model=SalesPage, summary="List sales rows")
def list_sales(
    service: ServiceDep, params: Annotated[SalesListParams, Query()]
) -> dict[str, Any]:
    """Filtered, paginated sales rows with the total number of matching rows."""
    return service.list_sales(params)


@router.get(
    "/summary",
    response_model=SalesSummary,
    response_model_exclude_none=True,
    summary="Summarise sales",
)
def sales_summary(
    service: ServiceDep, params: Annotated[SalesSummaryParams, Query()]
) -> dict[str, Any]:
    """Total net_value, quantity and row_count, plus groups when group_by is set."""
    return service.summarize(params)


@router.get(
    "/export.csv",
    response_class=Response,
    summary="Download matching sales as CSV",
    dependencies=[Depends(require_permission("export_data"))],
    responses={200: {"content": {"text/csv": {}}, "description": "CSV file"}},
)
def export_sales_csv(
    service: ServiceDep, params: Annotated[SalesExportParams, Query()]
) -> Response:
    """Every row matching the /sales filters, as a CSV file. Needs the
    export_data permission (403 for analysts and viewers)."""
    return Response(
        content=service.export_csv(params),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="sales_export.csv"'},
    )
