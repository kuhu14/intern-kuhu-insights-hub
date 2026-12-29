"""users: self-registration - a 'pending' status and generated user ids

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-29

Anyone can now create an account on /register (POST /auth/register). Such an
account must not see any data until an admin has looked at it:

- status may now also be 'pending'. A pending user cannot log in (403
  ACCOUNT_PENDING) until an admin sets them to active on the Users page.
- New accounts get the next user_id from a sequence. The seeded users keep the
  ids from the users sheet (1-15); the sequence starts after the largest one,
  and seed_users.py still inserts its own ids.
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint(op.f("ck_users_status_valid"), "users", type_="check")
    op.create_check_constraint(
        op.f("ck_users_status_valid"),
        "users",
        "status IN ('active', 'disabled', 'pending')",
    )

    op.execute("CREATE SEQUENCE users_user_id_seq OWNED BY users.user_id")
    # is_called = false: the next value is the largest id plus 1 (or 1).
    op.execute(
        "SELECT setval('users_user_id_seq', COALESCE(MAX(user_id), 0) + 1, false)"
        " FROM users"
    )
    op.execute(
        "ALTER TABLE users ALTER COLUMN user_id"
        " SET DEFAULT nextval('users_user_id_seq')"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE users ALTER COLUMN user_id DROP DEFAULT")
    op.execute("DROP SEQUENCE users_user_id_seq")
    # Pending accounts never logged in; turn them into disabled ones.
    op.execute("UPDATE users SET status = 'disabled' WHERE status = 'pending'")
    op.drop_constraint(op.f("ck_users_status_valid"), "users", type_="check")
    op.create_check_constraint(
        op.f("ck_users_status_valid"), "users", "status IN ('active', 'disabled')"
    )
