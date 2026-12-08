"""users and role_permissions

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-08

The Week 7 users table and the role -> permission table from the
week07_users_and_roles.xlsx sheets. Numbered 0004 because 0003 is the
v_sales_denorm view.

- role_permissions has one row per role and one TRUE/FALSE column per
  permission, the same shape as the sheet.
- users.role must be a role in role_permissions.
- region_scope and brand_scope are NULL when the user sees everything. They
  must name a real region or brand, so a typo or an empty string is rejected.
- Only password_hash is stored, never the plain password.
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # role_permissions first: users.role points at it.
    op.create_table(
        "role_permissions",
        sa.Column("role", sa.String(length=30), nullable=False),
        sa.Column("view_dashboard", sa.Boolean(), nullable=False),
        sa.Column("view_sales", sa.Boolean(), nullable=False),
        sa.Column("export_data", sa.Boolean(), nullable=False),
        sa.Column("use_ai_chat", sa.Boolean(), nullable=False),
        sa.Column("manage_users", sa.Boolean(), nullable=False),
        sa.Column("description", sa.String(length=200), nullable=False),
        sa.PrimaryKeyConstraint("role", name=op.f("pk_role_permissions")),
    )
    op.create_table(
        "users",
        sa.Column("user_id", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("username", sa.String(length=50), nullable=False),
        sa.Column("full_name", sa.String(length=100), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=30), nullable=False),
        sa.Column("region_scope", sa.String(length=50), nullable=True),
        sa.Column("brand_scope", sa.String(length=50), nullable=True),
        sa.Column(
            "status", sa.String(length=10), server_default="active", nullable=False
        ),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('active', 'disabled')", name=op.f("ck_users_status_valid")
        ),
        sa.ForeignKeyConstraint(
            ["role"],
            ["role_permissions.role"],
            name=op.f("fk_users_role_role_permissions"),
        ),
        sa.ForeignKeyConstraint(
            ["region_scope"],
            ["regions.region_name"],
            name=op.f("fk_users_region_scope_regions"),
        ),
        sa.ForeignKeyConstraint(
            ["brand_scope"],
            ["brands.brand_name"],
            name=op.f("fk_users_brand_scope_brands"),
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_users")),
        sa.UniqueConstraint("username", name=op.f("uq_users_username")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
    )


def downgrade() -> None:
    # users first: it points at role_permissions.
    op.drop_table("users")
    op.drop_table("role_permissions")
