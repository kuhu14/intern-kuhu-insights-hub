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

import json
import logging
import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from time import perf_counter
from typing import Any

from psycopg import errors as pg_errors
from sqlalchemy import Engine

from app.db.scoped import scoped_connection
from app.repositories.sales_repository import DataScope
from app.services.sql_explain import explain_sql
from app.services.sql_validator import MAX_ROWS, SqlValidationError, validate_sql

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 3  # the first try plus 2 self-corrections
ROWS_FOR_MODEL = 30  # the model's context is small; the user sees every row
# The rows sent to the model, as JSON text, stay under this size. Ollama's
# context holds 4096 tokens: a wide result (SELECT *) would push the system
# prompt, and its rules, out of it. 2000 characters is about 600 tokens.
CHARS_FOR_MODEL = 2000
GIVE_UP_REPLY = (
    "Sorry, I could not get that from the sales data. "
    "Please try asking in a different way."
)

# A two-column result gets a chart when it has this many rows.
CHART_MIN_ROWS = 2
CHART_MAX_LINE_POINTS = 60
CHART_MAX_BARS = 25
# Values that mark the first column as time: 2026-04, 2026-04-01, 2026-Q1, 2026.
TIME_VALUE = re.compile(r"^\d{4}(-(\d{2}|Q[1-4]|H[12]))?(-\d{2})?$")
TIME_NAMES = ("month", "date", "day", "week", "quarter", "year", "period")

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


def _is_number(value: Any) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)


def indian_digits(whole: int) -> str:
    """1244527 -> "12,44,527": the last 3 digits, then groups of 2."""
    digits = str(abs(whole))
    head, tail = digits[:-3], digits[-3:]
    groups = [head[max(i - 2, 0) : i] for i in range(len(head), 0, -2)][::-1]
    return ("-" if whole < 0 else "") + ",".join([*groups, tail] if head else [tail])


def text_for_model(value: Any) -> Any:
    """A number as the model should quote it: 464383.64 -> "4,64,383.64".

    Indian digit grouping, the same as the dashboard and the result table. The
    model copies text far more reliably than it formats numbers itself
    (llama3.1:8b turned 464383.64 into "46,38,383.64").
    """
    if isinstance(value, float):
        whole, fraction = f"{abs(value):.2f}".split(".")
        sign = "-" if value < 0 and float(f"{abs(value):.2f}") else ""
        return f"{sign}{indian_digits(int(whole))}.{fraction}"
    if _is_number(value):
        return indian_digits(value)
    return value


def highest_and_lowest(result: SqlResult) -> dict[str, str] | None:
    """For a name (or month) and a number: which row is highest and lowest.

    Worked out here, not by the model: asked to explain six monthly figures,
    llama3.1:8b named the wrong month as the lowest. Only for 3 or more rows of
    exactly two columns, a label and a number; None otherwise.
    """
    if len(result.columns) != 2 or result.row_count < 3:
        return None
    if not all(
        _is_number(value) and not _is_number(label) for label, value in result.rows
    ):
        return None
    top = max(result.rows, key=lambda row: row[1])
    bottom = min(result.rows, key=lambda row: row[1])
    return {
        "highest": f"{top[0]}: {text_for_model(top[1])}",
        "lowest": f"{bottom[0]}: {text_for_model(bottom[1])}",
    }


def chart_for(result: SqlResult) -> dict[str, str] | None:
    """How to chart a result, or None if a chart would not help.

    Only two columns, a label and a number, get a chart: a line when the
    labels are months, dates or years (a trend), bars when they are names
    (a comparison). Anything else is shown as a table only.
    """
    if len(result.columns) != 2:
        return None
    labels = [row[0] for row in result.rows]
    values = [row[1] for row in result.rows]
    if len(labels) < CHART_MIN_ROWS or not all(map(_is_number, values)):
        return None
    if any(
        label is None or _is_number(label) and not 1900 < label < 2100
        for label in labels
    ):
        return None
    over_time = all(TIME_VALUE.match(str(label)) for label in labels) or any(
        name in result.columns[0].lower() for name in TIME_NAMES
    )
    if over_time and len(labels) <= CHART_MAX_LINE_POINTS:
        return {"kind": "line", "x": result.columns[0], "y": result.columns[1]}
    if not over_time and len(labels) <= CHART_MAX_BARS:
        return {"kind": "bar", "x": result.columns[0], "y": result.columns[1]}
    return None


def answer_data(result: SqlResult) -> dict[str, Any]:
    """What the user sees next to the answer: how it was worked out in plain
    English, the SQL (one click away), the table and a chart."""
    return {
        "sql": result.sql,
        "explanation": explain_sql(result.sql),
        "columns": result.columns,
        "rows": result.rows,
        "row_count": result.row_count,
        "duration_ms": result.duration_ms,
        "truncated": result.truncated,
        "chart": chart_for(result),
    }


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
        shown: list[list[Any]] = []
        size = 0
        for row in result.rows[:ROWS_FOR_MODEL]:
            cells = [text_for_model(v) for v in row]
            size += len(json.dumps(cells, ensure_ascii=False)) + 1  # and a comma
            if shown and size > CHARS_FOR_MODEL:
                break  # always at least one row
            shown.append(cells)
        for_model: dict[str, Any] = {
            "columns": result.columns,
            "rows": shown,
            "row_count": result.row_count,
        }
        extremes = highest_and_lowest(result)
        if extremes:  # from every row, also the ones the model is not shown
            for_model.update(extremes)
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
