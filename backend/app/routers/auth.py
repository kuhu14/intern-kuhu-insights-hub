from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.config import settings
from app.dependencies import CurrentUser, get_auth_service
from app.schemas.auth import (
    LoginRequest,
    MeResponse,
    RegisterRequest,
    RegisterResponse,
    TokenResponse,
    UserOut,
)
from app.schemas.errors import ErrorResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])

AuthDep = Annotated[AuthService, Depends(get_auth_service)]

# The Next.js server, which forwards sign-ups from the browser, runs here.
LOCAL_PEERS = {"127.0.0.1", "::1", "localhost", "testclient"}


def client_address(request: Request) -> str:
    """Who is signing up, for the sign-up limit.

    X-Forwarded-For is only believed from the Next.js server on this machine
    (anyone else could write any address in it); from elsewhere the real peer
    address counts.
    """
    peer = request.client.host if request.client else "unknown"
    forwarded = request.headers.get("x-forwarded-for", "")
    if peer in LOCAL_PEERS and forwarded:
        return forwarded.split(",")[0].strip() or peer
    return peer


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


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=201,
    summary="Create an account (waits for an admin's approval)",
    responses={
        409: {
            "model": ErrorResponse,
            "description": "The username or email is already registered",
        },
        422: {"model": ErrorResponse, "description": "Invalid input"},
        429: {"model": ErrorResponse, "description": "Too many sign-ups"},
    },
)
def register(
    body: RegisterRequest, request: Request, auth: AuthDep
) -> RegisterResponse:
    """Every new account is a **viewer** with status **pending**: it cannot log
    in (403 ACCOUNT_PENDING) until an admin sets it to active on the Users page,
    and the admin decides what it sees. The caller cannot choose a role or scope.

    The password needs at least 12 characters and must not contain the
    username. 5 sign-ups per hour from one address, then 429.
    """
    user = auth.register(
        body.username,
        body.full_name,
        body.email,
        body.password,
        client=client_address(request),
    )
    return RegisterResponse(
        user=UserOut.model_validate(user, from_attributes=True),
        message="Account created. An admin must approve it before you can log in.",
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
