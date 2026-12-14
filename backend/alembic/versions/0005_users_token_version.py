"""users.token_version: log a user out when they or their role change

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-12

Every access token carries the user's token_version. The API reads the user
on every request and refuses (401) a token whose version is out of date, so
raising the version logs the user out everywhere at once.

Two triggers raise it, so it happens however the change is made (the admin
page, the seed script or SQL typed into psql):

- users: any change to a user's row (role, scope, status, password, name...)
  raises that user's version;
- role_permissions: a change to a role's permissions, or deleting the role,
  raises the version of every user with that role.

Alembic autogenerate does not track triggers, so this part is hand-written.
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

USER_CHANGED = """
CREATE FUNCTION users_bump_token_version() RETURNS trigger AS $$
BEGIN
    -- Compare every column except token_version itself, so a new column is
    -- covered too, and saving a row without real changes logs nobody out.
    IF to_jsonb(NEW) - 'token_version' IS DISTINCT FROM
       to_jsonb(OLD) - 'token_version' THEN
        NEW.token_version := OLD.token_version + 1;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_users_bump_token_version
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION users_bump_token_version();
"""

ROLE_CHANGED = """
CREATE FUNCTION role_permissions_bump_token_version() RETURNS trigger AS $$
BEGIN
    IF TG_OP = 'DELETE' OR to_jsonb(NEW) IS DISTINCT FROM to_jsonb(OLD) THEN
        UPDATE users SET token_version = token_version + 1
        WHERE role = OLD.role;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_role_permissions_bump_token_version
    AFTER UPDATE OR DELETE ON role_permissions
    FOR EACH ROW EXECUTE FUNCTION role_permissions_bump_token_version();
"""


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("token_version", sa.Integer(), server_default="1", nullable=False),
    )
    op.execute(USER_CHANGED)
    op.execute(ROLE_CHANGED)


def downgrade() -> None:
    op.execute(
        "DROP TRIGGER trg_role_permissions_bump_token_version ON role_permissions"
    )
    op.execute("DROP FUNCTION role_permissions_bump_token_version()")
    op.execute("DROP TRIGGER trg_users_bump_token_version ON users")
    op.execute("DROP FUNCTION users_bump_token_version()")
    op.drop_column("users", "token_version")
