from typing import Annotated, Any

from fastapi import APIRouter, Depends

from app.dependencies import get_current_user, get_sales_service
from app.schemas.enums import Region
from app.schemas.errors import AUTH_ERROR_RESPONSES
from app.schemas.master_data import Distributor, Sku
from app.services.sales_service import SalesService

# Needs a logged-in user (401 without a valid token).
router = APIRouter(
    tags=["master data"],
    responses=AUTH_ERROR_RESPONSES,
    dependencies=[Depends(get_current_user)],
)

ServiceDep = Annotated[SalesService, Depends(get_sales_service)]


@router.get("/regions", response_model=list[Region], summary="List regions")
def list_regions(service: ServiceDep) -> list[str]:
    """Distinct regions found in the sales data."""
    return service.regions()


@router.get("/brands", response_model=list[str], summary="List brands")
def list_brands(service: ServiceDep) -> list[str]:
    """Distinct brands found in the sales data."""
    return service.brands()


@router.get("/skus", response_model=list[Sku], summary="List SKUs")
def list_skus(service: ServiceDep) -> list[dict[str, Any]]:
    """Distinct SKUs with their name and brand."""
    return service.skus()


@router.get(
    "/distributors", response_model=list[Distributor], summary="List distributors"
)
def list_distributors(service: ServiceDep) -> list[dict[str, Any]]:
    """Distinct distributors with their name, region and state."""
    return service.distributors()
