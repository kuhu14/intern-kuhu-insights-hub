"""Load the Week 7 users and role_permissions sheets into Postgres.

Run from backend/ after "alembic upgrade head" and "python scripts/seed_db.py"
(users point at regions and brands, so the masters must be loaded first):

    python scripts/seed_users.py
    python -m scripts.seed_users

Passwords: temp_password is hashed with Argon2id and then dropped. The plain
password is never printed, logged or stored, and neither is the hash.

Idempotent: role_permissions is upserted on role and users on username, so
running it twice leaves the same rows. An existing user keeps their current
password_hash, so a re-run never resets a password that was changed later.
"""

import sys
from pathlib import Path

# Let "python scripts/seed_users.py" find the app package (backend/ on sys.path).
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
from argon2 import PasswordHasher  # noqa: E402
from sqlalchemy import Connection, create_engine, func, select  # noqa: E402
from sqlalchemy.dialects.postgresql import insert  # noqa: E402

from app.config import REPO_ROOT, settings  # noqa: E402
from app.db.models import RolePermission, User  # noqa: E402

USERS_XLSX = REPO_ROOT / "datasets" / "week07" / "week07_users_and_roles.xlsx"
PERMISSIONS = [
    "view_dashboard",
    "view_sales",
    "export_data",
    "use_ai_chat",
    "manage_users",
]
USER_COLUMNS = [
    "user_id",
    "username",
    "full_name",
    "email",
    "role",
    "region_scope",
    "brand_scope",
    "status",
]
STATUSES = {"active", "disabled"}


def blank_to_none(value: object) -> str | None:
    """Empty cells (NaN) and blank strings become None, so they are stored as NULL."""
    if pd.isna(value) or str(value).strip() == "":
        return None
    return str(value).strip()


def read_role_permissions(sheets: dict[str, pd.DataFrame]) -> list[dict]:
    df = sheets["role_permissions"]
    rows = []
    for record in df.to_dict(orient="records"):
        row = {"role": str(record["role"]).strip()}
        for name in PERMISSIONS:
            value = record[name]
            if not isinstance(value, bool):
                raise SystemExit(
                    f"role_permissions: {row['role']}.{name} is not TRUE/FALSE"
                )
            row[name] = value
        row["description"] = str(record["description"]).strip()
        rows.append(row)
    return rows


def read_users(sheets: dict[str, pd.DataFrame], roles: set[str]) -> list[dict]:
    """Return one dict per user with password_hash, and without temp_password."""
    hasher = PasswordHasher()  # Argon2id with the library's recommended settings
    df = sheets["users"]
    rows = []
    for record in df.to_dict(orient="records"):
        username = str(record["username"]).strip()
        row = {
            "user_id": int(record["user_id"]),
            "username": username,
            "full_name": str(record["full_name"]).strip(),
            "email": str(record["email"]).strip().lower(),
            "role": str(record["role"]).strip(),
            "region_scope": blank_to_none(record["region_scope"]),
            "brand_scope": blank_to_none(record["brand_scope"]),
            "status": str(record["status"]).strip().lower(),
        }
        # Messages name the user only, never the password.
        if row["role"] not in roles:
            raise SystemExit(f"users: {username} has an unknown role {row['role']!r}")
        if row["status"] not in STATUSES:
            raise SystemExit(
                f"users: {username} has an unknown status {row['status']!r}"
            )
        password = record["temp_password"]
        if pd.isna(password) or str(password) == "":
            raise SystemExit(f"users: {username} has no temp_password")
        row["password_hash"] = hasher.hash(str(password))
        rows.append(row)
    # The plain passwords only lived in this DataFrame; drop them now.
    del df["temp_password"]

    usernames = [row["username"] for row in rows]
    if len(set(usernames)) != len(usernames):
        raise SystemExit("users: duplicate usernames in the sheet")
    return rows


def upsert_role_permissions(conn: Connection, rows: list[dict]) -> None:
    stmt = insert(RolePermission).values(rows)
    stmt = stmt.on_conflict_do_update(
        index_elements=["role"],
        set_={name: stmt.excluded[name] for name in [*PERMISSIONS, "description"]},
    )
    conn.execute(stmt)


def upsert_users(conn: Connection, rows: list[dict]) -> None:
    stmt = insert(User).values(rows)
    # Update the profile from the sheet, but keep the existing password_hash.
    stmt = stmt.on_conflict_do_update(
        index_elements=["username"],
        set_={name: stmt.excluded[name] for name in USER_COLUMNS if name != "username"},
    )
    conn.execute(stmt)


def print_summary(conn: Connection) -> None:
    # Only names, roles and scopes: never a password or a hash.
    roles = conn.scalar(select(func.count()).select_from(RolePermission))
    print(f"role_permissions  {roles} roles")
    users = conn.execute(
        select(
            User.user_id,
            User.username,
            User.role,
            User.region_scope,
            User.brand_scope,
            User.status,
        ).order_by(User.user_id)
    ).all()
    print(f"users             {len(users)} users")
    for user in users:
        scope = (
            " + ".join(s for s in (user.region_scope, user.brand_scope) if s)
            or "all data"
        )
        print(
            f"  {user.user_id:>3}  {user.username:<16} {user.role:<17} {scope:<16} {user.status}"
        )


def main() -> None:
    if not USERS_XLSX.exists():
        raise SystemExit(f"Not found: {USERS_XLSX}")
    sheets = pd.read_excel(USERS_XLSX, sheet_name=["users", "role_permissions"])
    role_rows = read_role_permissions(sheets)
    user_rows = read_users(sheets, {row["role"] for row in role_rows})

    # hide_parameters: if a statement fails, SQLAlchemy's error message would
    # otherwise include the values sent, which contain the password hashes.
    engine = create_engine(settings.database_url, hide_parameters=True)
    # One transaction: if anything fails, nothing is half-loaded.
    with engine.begin() as conn:
        upsert_role_permissions(conn, role_rows)
        upsert_users(conn, user_rows)
        print_summary(conn)


if __name__ == "__main__":
    main()
