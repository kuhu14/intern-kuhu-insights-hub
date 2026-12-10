from typing import Annotated

from fastapi import APIRouter, Depends

from app.config import settings
from app.dependencies import CurrentUser, get_auth_service
from app.schemas.auth import LoginRequest, MeResponse, TokenResponse, UserOut
from app.schemas.errors import ErrorResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])

AuthDep = Annotated[AuthService, Depends(get_auth_service)]


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Log in and get an access token",
    responses={
        401: {"model": ErrorResponse, "description": "Wrong username or password"},
        403: {"model": ErrorResponse, "description": "Account disabled"},
        422: {"model": ErrorResponse, "description": "Invalid input"},
        429: {"model": ErrorResponse, "description": "Too many failed logins"},
    },
)
def login(body: LoginRequest, auth: AuthDep) -> TokenResponse:
    """Send the token back as `Authorization: Bearer <access_token>`. It lasts 30 minutes.

    5 wrong passwords for one username within a minute block that username for
    the rest of the minute (429).
    """
    token = auth.login(body.username, body.password)
    return TokenResponse(
        access_token=token, expires_in=settings.access_token_minutes * 60
    )


@router.get(
    "/me",
    response_model=MeResponse,
    summary="The logged-in user and their permissions",
    responses={
        401: {
            "model": ErrorResponse,
            "description": "Missing, expired or invalid token",
        },
        403: {"model": ErrorResponse, "description": "Account disabled"},
    },
)
def me(user: CurrentUser) -> MeResponse:
    return MeResponse(
        user=UserOut.model_validate(user, from_attributes=True),
        permissions=user.permissions,
    )
