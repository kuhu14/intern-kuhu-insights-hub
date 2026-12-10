from typing import Annotated

from fastapi import APIRouter, Depends, Path

from app.dependencies import CurrentUser, get_admin_service, require_permission
from app.schemas.admin import StatusUpdate
from app.schemas.auth import UserOut
from app.schemas.errors import AUTH_ERROR_RESPONSES, ERROR_RESPONSES
from app.services.admin_service import AdminService

# Every route here needs the manage_users permission (only the admin role has it):
# 401 without a valid token, 403 PERMISSION_DENIED for everyone else.
router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    responses=AUTH_ERROR_RESPONSES,
    dependencies=[Depends(require_permission("manage_users"))],
)

AdminDep = Annotated[AdminService, Depends(get_admin_service)]


@router.get(
    "/users",
    response_model=list[UserOut],
    summary="Every user (never a password or hash)",
)
def list_users(service: AdminDep) -> list[UserOut]:
    return [
        UserOut.model_validate(user, from_attributes=True)
        for user in service.list_users()
    ]


@router.patch(
    "/users/{user_id}/status",
    response_model=UserOut,
    summary="Enable or disable a user",
    responses=ERROR_RESPONSES,
)
def set_user_status(
    user_id: Annotated[int, Path(ge=1)],
    body: StatusUpdate,
    admin: CurrentUser,
    service: AdminDep,
) -> UserOut:
    """A disabled user gets 403 on their next request, even with a token that has
    not expired yet. You cannot disable yourself (403 CANNOT_DISABLE_SELF)."""
    user = service.set_status(admin, user_id, body.status)
    return UserOut.model_validate(user, from_attributes=True)
