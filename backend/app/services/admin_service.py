import logging

from app.errors import AuthError, InvalidValueError, NotFoundError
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

    def access_options(self) -> dict:
        """Every role, region and brand an admin may give a user."""
        return {
            "roles": [
                {"role": role, "description": description, "permissions": perms}
                for role, description, perms in self._users.roles()
            ],
            "regions": self._users.region_names(),
            "brands": self._users.brand_names(),
        }

    def set_access(
        self,
        admin: UserRecord,
        user_id: int,
        role: str,
        region_scope: str | None,
        brand_scope: str | None,
    ) -> UserRecord:
        """Change what a user may do (role) and see (region and brand scope)."""
        # An admin who changed their own role could lose manage_users and
        # leave nobody able to manage users.
        if user_id == admin.user_id:
            raise AuthError(
                403,
                "CANNOT_CHANGE_OWN_ACCESS",
                "You cannot change your own role or scope.",
            )
        # Checked here for a clear message; the foreign keys would refuse
        # an unknown value anyway.
        if role not in {name for name, _, _ in self._users.roles()}:
            raise InvalidValueError("UNKNOWN_ROLE", f"There is no role {role!r}.")
        if region_scope is not None and region_scope not in self._users.region_names():
            raise InvalidValueError(
                "UNKNOWN_REGION", f"There is no region {region_scope!r}."
            )
        if brand_scope is not None and brand_scope not in self._users.brand_names():
            raise InvalidValueError(
                "UNKNOWN_BRAND", f"There is no brand {brand_scope!r}."
            )

        user = self._users.set_access(user_id, role, region_scope, brand_scope)
        if user is None:
            raise NotFoundError("USER_NOT_FOUND", f"No user with user_id {user_id}.")
        logger.info(
            "User %s gave %s (user_id %s) role %s, region %s, brand %s",
            admin.username,
            user.username,
            user.user_id,
            role,
            region_scope or "all",
            brand_scope or "all",
        )
        return user
