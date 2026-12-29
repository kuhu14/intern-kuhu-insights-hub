from functools import partial
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import settings
from app.db.session import engine
from app.errors import AuthError
from app.rag.search import search_docs
from app.repositories.chat_log_repository import ChatLogRepository
from app.repositories.protocol import SalesRepositoryProtocol
from app.repositories.sales_repository import DataScope
from app.repositories.user_repository import UserRecord, UserRepository
from app.schemas.auth import Permission
from app.security import read_access_token
from app.services.admin_service import AdminService
from app.services.auth_service import AuthService, login_limiter, register_limiter
from app.services.doc_tool import DocSearcher
from app.services.sales_service import SalesService

# Reads "Authorization: Bearer <token>". auto_error=False so a missing header
# gets our own 401 error shape instead of FastAPI's default 403.
bearer_scheme = HTTPBearer(
    auto_error=False, description="The access_token from /auth/login"
)


def get_sales_repository(request: Request) -> SalesRepositoryProtocol:
    """Give routes the repository that was built once at startup."""
    return request.app.state.sales_repository


def get_user_repository() -> UserRepository:
    return UserRepository(engine)


def get_chat_log_repository() -> ChatLogRepository:
    """chat_log is written with the app's own login, never readonly_app."""
    return ChatLogRepository(engine)


def get_doc_searcher() -> DocSearcher:
    """search_docs for the chat (Week 10), with k = RAG_TOP_K. Tests replace it."""
    return partial(search_docs, k=settings.rag_top_k)


def get_auth_service(
    users: Annotated[UserRepository, Depends(get_user_repository)],
) -> AuthService:
    return AuthService(users, login_limiter, register_limiter)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    auth: Annotated[AuthService, Depends(get_auth_service)],
) -> UserRecord:
    """The logged-in user, or 401 if the token is missing, tampered, expired or
    made before the user or their role last changed."""
    token = read_access_token(credentials.credentials) if credentials else None
    return auth.user_from_token(token)


CurrentUser = Annotated[UserRecord, Depends(get_current_user)]


def get_sales_service(
    repository: Annotated[SalesRepositoryProtocol, Depends(get_sales_repository)],
    user: CurrentUser,
) -> SalesService:
    """A service limited to the logged-in user's region and brand scope.

    Routers only ever get their service from here, so no route can skip the scope.
    """
    scope = DataScope(region=user.region_scope, brand=user.brand_scope)
    return SalesService(repository, scope)


def require_permission(permission: Permission):
    """Make a dependency that lets the request through only if the user's role
    has this permission, e.g. Depends(require_permission("export_data")).

    The check runs on the server, so hiding a button in the UI is not what
    protects the data.
    """

    def check_permission(user: CurrentUser) -> UserRecord:
        if permission not in user.permissions:
            raise AuthError(
                403,
                "PERMISSION_DENIED",
                f"Your role ({user.role}) does not have the {permission} permission.",
            )
        return user

    return check_permission


def get_admin_service(
    users: Annotated[UserRepository, Depends(get_user_repository)],
) -> AdminService:
    return AdminService(users)
