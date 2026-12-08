"""Reads users and their role's permissions from Postgres (tables from migration 0004).

Users always come from Postgres, whichever sales repository (file or postgres) runs.
"""

from dataclasses import dataclass

from sqlalchemy import Engine, func, select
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

    @property
    def is_active(self) -> bool:
        return self.status == "active"


class UserRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def _get(self, condition) -> UserRecord | None:
        query = (
            select(User, RolePermission)
            .join(RolePermission, User.role == RolePermission.role)
            .where(condition)
        )
        with Session(self._engine) as session:
            row = session.execute(query).first()
        if row is None:
            return None
        user, role = row.User, row.RolePermission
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
        )

    def get_by_username(self, username: str) -> UserRecord | None:
        # Usernames are matched without case, so "RM_North" finds rm_north.
        return self._get(func.lower(User.username) == username.lower())

    def get_by_id(self, user_id: int) -> UserRecord | None:
        return self._get(User.user_id == user_id)
