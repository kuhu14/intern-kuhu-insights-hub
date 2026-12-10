import logging

from app.errors import AuthError, NotFoundError
from app.repositories.user_repository import UserRecord, UserRepository

logger = logging.getLogger(__name__)


class AdminService:
    """User management. The router only lets users with manage_users get here."""

    def __init__(self, users: UserRepository) -> None:
        self._users = users

    def list_users(self) -> list[UserRecord]:
        return self._users.list_users()

    def set_status(self, admin: UserRecord, user_id: int, status: str) -> UserRecord:
        # Stops the last admin from locking everyone out of user management.
        if user_id == admin.user_id and status == "disabled":
            raise AuthError(
                403, "CANNOT_DISABLE_SELF", "You cannot disable your own account."
            )
        user = self._users.set_status(user_id, status)
        if user is None:
            raise NotFoundError("USER_NOT_FOUND", f"No user with user_id {user_id}.")
        # An audit line: who changed whom. Never a password or hash.
        logger.info(
            "User %s set %s (user_id %s) to %s",
            admin.username,
            user.username,
            user.user_id,
            status,
        )
        return user
