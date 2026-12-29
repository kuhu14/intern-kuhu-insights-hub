"""Reads users and their role's permissions from Postgres (tables from migration 0004).

Users always come from Postgres, whichever sales repository (file or postgres) runs.
"""

from dataclasses import dataclass

from sqlalchemy import Engine, Select, func, insert, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import Brand, Region, RolePermission, User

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

    def username_or_email_taken(self, username: str, email: str) -> bool:
        """True if any user has this username or email, ignoring case."""
        with Session(self._engine) as session:
            found = session.execute(
                select(User.user_id)
                .where(
                    or_(
                        func.lower(User.username) == username.lower(),
                        func.lower(User.email) == email.lower(),
                    )
                )
                .limit(1)
            ).first()
        return found is not None

    def create_pending_viewer(
        self, username: str, full_name: str, email: str, password_hash: str
    ) -> UserRecord | None:
        """Add a self-registered user: role viewer, no scope, status pending.

        None if the username or email was taken in the meantime (the unique
        constraints, for two sign-ups at the same moment).
        """
        with Session(self._engine) as session:
            try:
                user_id = session.execute(
                    insert(User)
                    .values(
                        username=username,
                        full_name=full_name,
                        email=email,
                        role="viewer",
                        region_scope=None,
                        brand_scope=None,
                        status="pending",
                        password_hash=password_hash,
                    )
                    .returning(User.user_id)
                ).scalar_one()
                session.commit()
            except IntegrityError:
                session.rollback()
                return None
        return self.get_by_id(user_id)

    def list_users(self) -> list[UserRecord]:
        """Every user, by user_id."""
        with Session(self._engine) as session:
            rows = session.execute(_users_with_roles().order_by(User.user_id)).all()
        return [_to_record(row.User, row.RolePermission) for row in rows]

    def roles(self) -> list[tuple[str, str, list[str]]]:
        """(role, description, permissions) for every role, by name."""
        with Session(self._engine) as session:
            rows = session.scalars(
                select(RolePermission).order_by(RolePermission.role)
            ).all()
            return [
                (
                    row.role,
                    row.description,
                    [name for name in PERMISSION_NAMES if getattr(row, name)],
                )
                for row in rows
            ]

    def region_names(self) -> list[str]:
        with Session(self._engine) as session:
            return list(
                session.scalars(select(Region.region_name).order_by(Region.region_name))
            )

    def brand_names(self) -> list[str]:
        with Session(self._engine) as session:
            return list(
                session.scalars(select(Brand.brand_name).order_by(Brand.brand_name))
            )

    def set_access(
        self,
        user_id: int,
        role: str,
        region_scope: str | None,
        brand_scope: str | None,
    ) -> UserRecord | None:
        """Change a user's role and scope. None if there is no such user.

        The trigger from migration 0005 raises token_version, so the user's
        current tokens stop working and they log in again with the new access.
        """
        with Session(self._engine) as session:
            result = session.execute(
                update(User)
                .where(User.user_id == user_id)
                .values(role=role, region_scope=region_scope, brand_scope=brand_scope)
            )
            session.commit()
        if result.rowcount == 0:
            return None
        return self.get_by_id(user_id)

    def set_status(self, user_id: int, status: str) -> UserRecord | None:
        """Set a user to active or disabled (approving a pending one makes it
        active). None if there is no such user."""
        with Session(self._engine) as session:
            result = session.execute(
                update(User).where(User.user_id == user_id).values(status=status)
            )
            session.commit()
        if result.rowcount == 0:
            return None
        return self.get_by_id(user_id)
