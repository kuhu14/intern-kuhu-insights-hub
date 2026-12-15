"""The run_sql tool (Week 9): run the model's SELECT on the user's own data.

Every query goes through three locks, in this order:

1. validate_sql() (app/services/sql_validator.py): one SELECT on v_sales_scoped
   only, allowed functions only, LIMIT 200 at most;
2. it runs as readonly_app (migration 0007): SELECT on v_sales_scoped only, and
   Postgres stops any statement after 5 s;
3. inside scoped_connection() (app/db/scoped.py): a read-only transaction in
   which v_sales_scoped shows only the user's region and brand.

When the query is refused or fails, the model gets a clear error and may try
again: MAX_ATTEMPTS is the first try plus 2 self-corrections per question.
After that, the user gets an apology instead of another try.

Only counts and times are logged, never the SQL or the rows: both can hold
customer data.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from time import perf_counter
from typing import Any

from psycopg import errors as pg_errors
from sqlalchemy import Engine

from app.db.scoped import scoped_connection
from app.repositories.sales_repository import DataScope
from app.services.sql_validator import MAX_ROWS, SqlValidationError, validate_sql

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 3  # the first try plus 2 self-corrections
ROWS_FOR_MODEL = 30  # the model's context is small; the user sees every row
GIVE_UP_REPLY = (
    "Sorry, I could not get that from the sales data. "
    "Please try asking in a different way."
)

# Sent to the model in Ollama's `tools` format.
RUN_SQL_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "run_sql",
        "description": (
            "Run one PostgreSQL SELECT on the view v_sales_scoped and get the "
            "rows back. The view holds only the rows this user may see."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "sql": {
                    "type": "string",
                    "description": "One SELECT statement on v_sales_scoped",
                },
            },
            "required": ["sql"],
        },
    },
}


class SqlRunError(Exception):
    """The query was refused or failed. str(error) is written for the model."""


@dataclass(frozen=True)
class SqlResult:
    sql: str  # the SQL that ran, with the LIMIT applied
    columns: list[str]
    rows: list[list[Any]]  # JSON-ready values
    duration_ms: int
    limit_added: bool

    @property
    def row_count(self) -> int:
        return len(self.rows)

    @property
    def truncated(self) -> bool:
        """True if there may be more rows than the LIMIT let through."""
        return self.limit_added and self.row_count == MAX_ROWS


def json_value(value: Any) -> Any:
    """A database value as JSON can carry it: Decimal -> float, date -> text."""
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, date | datetime):
        return value.isoformat()
    return value


def run_sql(sql: str, scope: DataScope, engine: Engine) -> SqlResult:
    """Check the query, run it with the user's scope, and return the rows.

    Raises SqlRunError (or its cause, SqlValidationError) with a message for
    the model.
    """
    try:
        checked = validate_sql(sql)
    except SqlValidationError as error:
        raise SqlRunError(str(error)) from error

    started = perf_counter()
    try:
        with scoped_connection(engine, scope) as conn:
            # The plain driver cursor, with no parameters: then psycopg leaves
            # every % and : in the SQL alone (LIKE 'Zandu Balm%').
            cursor = conn.connection.dbapi_connection.cursor()
            try:
                cursor.execute(checked.sql)
                columns = [column.name for column in cursor.description or []]
                rows = [[json_value(v) for v in row] for row in cursor.fetchall()]
            finally:
                cursor.close()
    except pg_errors.QueryCanceled as error:
        raise SqlRunError(
            "The query took longer than 5 seconds and was stopped. Write a "
            "simpler query: group and total the rows instead of joining the "
            "view to itself."
        ) from error
    except pg_errors.Error as error:
        # What Postgres said, e.g. 'column "regionn" does not exist', so the
        # model can fix it. A lost connection is not caught here: it is not
        # something the model can correct.
        diag = error.diag
        message = diag.message_primary or str(error).strip()
        if diag.message_hint:
            message = f"{message}. {diag.message_hint}"
        raise SqlRunError(f"PostgreSQL could not run the query: {message}") from error

    return SqlResult(
        sql=checked.sql,
        columns=columns,
        rows=rows,
        duration_ms=round((perf_counter() - started) * 1000),
        limit_added=checked.limit_added,
    )


@dataclass(frozen=True)
class SqlToolResult:
    """What one run_sql call gives back."""

    for_model: dict[str, Any]  # sent to the model as the tool result
    result: SqlResult | None  # the rows, if the query ran
    reply: str | None = None  # the answer to the user when the model gives up


class SqlTool:
    """run_sql for one question: the user's scope and their attempt count."""

    def __init__(self, scope: DataScope, engine: Engine) -> None:
        self._scope = scope
        self._engine = engine
        self.failures = 0

    def run(self, arguments: dict[str, Any]) -> SqlToolResult:
        sql = arguments.get("sql")
        try:
            if not isinstance(sql, str):
                raise SqlRunError("Call run_sql with one argument, sql: a SELECT.")
            result = run_sql(sql, self._scope, self._engine)
        except SqlRunError as error:
            self.failures += 1
            tries_left = MAX_ATTEMPTS - self.failures
            logger.info(
                "run_sql status=error failures=%d tries_left=%d",
                self.failures,
                tries_left,
            )
            for_model = {"error": str(error), "tries_left": tries_left}
            return SqlToolResult(
                for_model=for_model,
                result=None,
                reply=GIVE_UP_REPLY if tries_left <= 0 else None,
            )

        logger.info(
            "run_sql status=ok rows=%d duration_ms=%d",
            result.row_count,
            result.duration_ms,
        )
        return SqlToolResult(for_model=self._for_model(result), result=result)

    @staticmethod
    def _for_model(result: SqlResult) -> dict[str, Any]:
        shown = result.rows[:ROWS_FOR_MODEL]
        for_model: dict[str, Any] = {
            "columns": result.columns,
            "rows": shown,
            "row_count": result.row_count,
        }
        if result.row_count == 0:
            for_model["note"] = "No rows match. Say so plainly; it is not an error."
        elif len(shown) < result.row_count:
            for_model["note"] = (
                f"Only the first {len(shown)} of {result.row_count} rows are shown "
                "to you; the user sees them all."
            )
        if result.truncated:
            for_model["note"] = (
                f"LIMIT {MAX_ROWS} was added, so there may be more rows. "
                + for_model.get("note", "")
            ).strip()
        return for_model
