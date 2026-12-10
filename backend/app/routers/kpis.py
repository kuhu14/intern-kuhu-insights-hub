from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query

from app.dependencies import get_current_user, get_sales_service
from app.schemas.errors import AUTH_ERROR_RESPONSES, ERROR_RESPONSES
from app.schemas.sales import Kpis, SalesFilterParams
from app.services.sales_service import SalesService

# Needs a logged-in user (401 without a valid token).
router = APIRouter(
    prefix="/kpis",
    tags=["kpis"],
    responses={**ERROR_RESPONSES, **AUTH_ERROR_RESPONSES},
    dependencies=[Depends(get_current_user)],
)

ServiceDep = Annotated[SalesService, Depends(get_sales_service)]


@router.get("", response_model=Kpis, summary="Dashboard KPIs")
def get_kpis(
    service: ServiceDep, params: Annotated[SalesFilterParams, Query()]
) -> dict[str, Any]:
    """Headline numbers for the dashboard tiles. Takes the same filters as /sales."""
    return service.kpis(params)
