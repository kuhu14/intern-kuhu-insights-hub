"""Week 9: the readonly_app role (migration 0007) that the SQL tool logs in as.

It may only SELECT from v_sales_scoped, cannot change anything, and Postgres
cancels any statement after 5 s. Needs Postgres, "alembic upgrade head" and
"python scripts/set_readonly_password.py"; skipped if READONLY_APP_PASSWORD is
not set in .env.
"""

import time

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, OperationalError

from app.db.scoped import scoped_connection
from app.repositories.sales_repository import DataScope


def run_as_readonly(engine, sql: str, read_write: bool = False):
    """Run one statement as readonly_app, outside scoped_connection.

    read_write=True turns off the role's read-only default first, to show that
    the grants alone also stop the statement.
    """
    with engine.connect() as conn:
        with conn.begin():
            if read_write:
                conn.execute(text("SET TRANSACTION READ WRITE"))
            return conn.execute(text(sql)).all()


def test_role_has_the_right_settings(db_engine):
    query = text(
        "SELECT rolsuper, rolcreatedb, rolcreaterole, rolconfig "
        "FROM pg_roles WHERE rolname = 'readonly_app'"
    )
    with db_engine.connect() as conn:
        superuser, createdb, createrole, config = conn.execute(query).one()
    assert (superuser, createdb, createrole) == (False, False, False)
    assert "statement_timeout=5s" in config
    assert "default_transaction_read_only=on" in config


def test_readonly_app_can_read_the_scoped_view(readonly_db_engine):
    with scoped_connection(readonly_db_engine, DataScope()) as conn:
        assert conn.scalar(text("SELECT COUNT(*) FROM v_sales_scoped")) == 5418


def test_readonly_app_still_gets_only_the_users_scope(readonly_db_engine):
    query = "SELECT DISTINCT region FROM v_sales_scoped"
    with scoped_connection(readonly_db_engine, DataScope(region="North")) as conn:
        assert list(conn.scalars(text(query))) == ["North"]


@pytest.mark.parametrize(
    "relation",
    [
        "sales",
        "users",
        "role_permissions",
        "v_sales_denorm",
        "distributors",
        "skus",
        "chat_log",  # Week 9 Task 9: other users' questions
    ],
)
def test_readonly_app_cannot_read_anything_else(readonly_db_engine, relation):
    with pytest.raises(DBAPIError, match="permission denied"):
        run_as_readonly(readonly_db_engine, f"SELECT * FROM {relation} LIMIT 1")


def test_delete_from_sales_fails(readonly_db_engine):
    with pytest.raises(DBAPIError, match="read-only transaction"):
        run_as_readonly(readonly_db_engine, "DELETE FROM sales")


@pytest.mark.parametrize(
    "statement",
    [
        "DELETE FROM sales",
        "INSERT INTO regions (region_name) VALUES ('Central')",
        "UPDATE users SET role = 'admin'",
        "TRUNCATE sales",
        "DROP VIEW v_sales_scoped",
        "CREATE TABLE notes (id int)",
        "CREATE TEMP TABLE notes (id int)",
    ],
)
def test_writes_fail_even_in_a_read_write_transaction(readonly_db_engine, statement):
    with pytest.raises(DBAPIError, match="permission denied|must be owner"):
        run_as_readonly(readonly_db_engine, statement, read_write=True)


def test_statement_timeout_is_5_seconds(readonly_db_engine):
    assert run_as_readonly(readonly_db_engine, "SHOW statement_timeout") == [("5s",)]


def test_pg_sleep_is_cancelled_after_about_5_seconds(readonly_db_engine):
    started = time.monotonic()
    with pytest.raises(OperationalError, match="statement timeout"):
        run_as_readonly(readonly_db_engine, "SELECT pg_sleep(10)")
    assert 4.5 <= time.monotonic() - started < 7
