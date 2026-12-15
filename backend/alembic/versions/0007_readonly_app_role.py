"""role readonly_app: the login the Week 9 SQL tool uses, SELECT on v_sales_scoped only

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-15

The SQL the language model writes runs as readonly_app, never as the app's
own user. So even a query that slips past the validator (Week 9, Task 4) can
only read v_sales_scoped, cannot change anything, and is stopped after 5 s:

- LOGIN, but no superuser, no CREATEDB, no CREATEROLE, at most 10 connections.
- CONNECT on this database, USAGE on schema public and SELECT on v_sales_scoped.
  Nothing else: no other table or view (sales, users, v_sales_denorm...).
- statement_timeout = 5s: Postgres cancels any statement that runs longer.
- default_transaction_read_only = on: writes fail even if a grant is added later.
- idle_in_transaction_session_timeout = 10s: a stuck transaction is closed.
- TEMPORARY is taken from PUBLIC, so readonly_app cannot create temp tables.
  The app's own user owns the database, so it keeps that right.

The role has no password here, so it cannot log in yet. Set one from .env with
    python scripts/set_readonly_password.py
so no password is ever written in the code.

Creating a role needs the CREATEROLE right. Give it to the app's user once,
as the postgres superuser:  ALTER ROLE insights CREATEROLE;
(Docker's POSTGRES_USER is already a superuser.)

A role belongs to the whole Postgres server, not to one database, so the
upgrade reuses readonly_app if it already exists.
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

CREATE_ROLE = """
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'readonly_app') THEN
        CREATE ROLE readonly_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
            NOINHERIT CONNECTION LIMIT 10;
    END IF;
    EXECUTE format('GRANT CONNECT ON DATABASE %I TO readonly_app',
                   current_database());
    EXECUTE format('REVOKE TEMPORARY ON DATABASE %I FROM PUBLIC',
                   current_database());
END
$$;
ALTER ROLE readonly_app SET statement_timeout = '5s';
ALTER ROLE readonly_app SET default_transaction_read_only = on;
ALTER ROLE readonly_app SET idle_in_transaction_session_timeout = '10s';
GRANT USAGE ON SCHEMA public TO readonly_app;
GRANT SELECT ON v_sales_scoped TO readonly_app;
"""

DROP_ROLE = """
REVOKE SELECT ON v_sales_scoped FROM readonly_app;
REVOKE USAGE ON SCHEMA public FROM readonly_app;
DO $$
BEGIN
    EXECUTE format('REVOKE CONNECT ON DATABASE %I FROM readonly_app',
                   current_database());
    EXECUTE format('GRANT TEMPORARY ON DATABASE %I TO PUBLIC',
                   current_database());
END
$$;
DROP ROLE readonly_app;
"""


def upgrade() -> None:
    op.execute(CREATE_ROLE)


def downgrade() -> None:
    op.execute(DROP_ROLE)
