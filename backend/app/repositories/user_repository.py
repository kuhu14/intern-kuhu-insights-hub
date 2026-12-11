"""Reads users and their role's permissions from Postgres (tables from migration 0004).

Users always come from Postgres, whichever sales repository (file or postgres) runs.
"""

from dataclasses import dataclass

from sqlalchemy import Engine, Select, func, select, update
from sqlalchemy.orm import Session

from app.db.models import RolePermission, User

PERMISSION_NAMES = [
    "view_dashboard",
    "view_sales",
    "export_data",
    "use_ai_chat",
    "manage_users",
]


@dataclass(frozen=True)
class UserRecord:
    """One user plus the permissions their role grants."""

    user_id: int
    username: str
    full_name: str
    email: str
    role: str
    region_scope: str | None
    brand_scope: str | None
    status: str
    password_hash: str
    permissions: list[str]
    # Goes up when anything about the user or their role changes (migration
    # 0005). Tokens carry it, so an older token stops working.
    token_version: int = 1

    @property
    def is_active(self) -> bool:
        return self.status == "active"


def _users_with_roles() -> Select:
    """Each user joined to their role's row in role_permissions."""
    return select(User, RolePermission).join(
        RolePermission, User.role == RolePermission.role
    )


def _to_record(user: User, role: RolePermission) -> UserRecord:
    return UserRecord(
        user_id=user.user_id,
        username=user.username,
        full_name=user.full_name,
        email=user.email,
        role=user.role,
        region_scope=user.region_scope,
        brand_scope=user.brand_scope,
        status=user.status,
        password_hash=user.password_hash,
        permissions=[name for name in PERMISSION_NAMES if getattr(role, name)],
        token_version=user.token_version,
    )


class UserRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def _get(self, condition) -> UserRecord | None:
        with Session(self._engine) as session:
            row = session.execute(_users_with_roles().where(condition)).first()
        if row is None:
            return None
        return _to_record(row.User, row.RolePermission)

    def get_by_username(self, username: str) -> UserRecord | None:
        # Usernames are matched without case, so "RM_North" finds rm_north.
        return self._get(func.lower(User.username) == username.lower())

    def get_by_id(self, user_id: int) -> UserRecord | None:
        return self._get(User.user_id == user_id)

    def list_users(self) -> list[UserRecord]:
        """Every user, by user_id."""
        with Session(self._engine) as session:
            rows = session.execute(_users_with_roles().order_by(User.user_id)).all()
        return [_to_record(row.User, row.RolePermission) for row in rows]

    def set_status(self, user_id: int, status: str) -> UserRecord | None:
        """Set a user to active or disabled. None if there is no such user."""
        with Session(self._engine) as session:
            result = session.execute(
                update(User).where(User.user_id == user_id).values(status=status)
            )
            session.commit()
        if result.rowcount == 0:
            return None
        return self.get_by_id(user_id)
