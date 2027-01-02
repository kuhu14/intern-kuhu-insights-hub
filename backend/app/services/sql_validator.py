"""Check the SQL the language model writes before it runs (Week 9).

validate_sql() parses the text with sqlglot (PostgreSQL dialect) and accepts it
only if:

1. it is exactly one statement;
2. that statement is a SELECT (WITH ... SELECT and UNION of SELECTs included),
   with nothing inside that writes or locks: no INSERT, UPDATE, DELETE, MERGE,
   SELECT INTO, FOR UPDATE, SET, COPY, CREATE, DROP...;
3. it reads v_sales_scoped, and only v_sales_scoped (and its own WITH names),
   never another table, view or schema such as pg_catalog or information_schema;
4. every function is on the ALLOWED_FUNCTIONS list, so pg_sleep, set_config,
   pg_read_file, dblink, generate_series and the like are refused;
5. it returns at most MAX_ROWS rows: LIMIT 200 is added when there is no LIMIT,
   and a larger LIMIT is lowered to 200.

One more change is made (Week 9, Task 8): ROUND(x) with no digits becomes
ROUND(x, 2). Money has paise, and the model sometimes left out the 2, which
turned 464383.64 into 464384. An explicit ROUND(x, 0) is kept.

And one more (Week 9, Task 10): a grouped, sorted query that ends in LIMIT 1
("which region had the highest sales") gets every group back, largest or
smallest still first. The answer is the same first row, and the explanation
and the table can compare it with the others. An explicit top 3 or top 5 is
kept, and a query without GROUP BY keeps its LIMIT 1.

The SQL that runs is the one sqlglot writes back from the checked tree, never
the model's own text, so what runs is exactly what was checked.

A refused query raises SqlValidationError. Its message is written for the
model, so it can correct the query and try again.

This is one of three locks. The query also runs as readonly_app, which can only
read v_sales_scoped (migration 0007), inside a read-only transaction limited
to the user's region and brand (app/db/scoped.py).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError, TokenError

# sqlglot warns when it meets a statement it can only pass through (SET ROLE,
# DO, CALL...). Those are refused anyway, so the warning is only noise.
logging.getLogger("sqlglot").setLevel(logging.ERROR)

ALLOWED_RELATIONS = frozenset({"v_sales_scoped"})
MAX_ROWS = 200
MAX_SQL_LENGTH = 4000

# Functions the model may use, by sqlglot's name for them. sqlglot turns a
# function it knows into its own type (to_char -> TimeToStr); one it does not
# know stays an Anonymous function and is refused, like pg_sleep.
ALLOWED_FUNCTIONS = frozenset(
    {
        # totals and counts
        "Sum",
        "Count",
        "Avg",
        "Min",
        "Max",
        # numbers
        "Round",
        "Abs",
        "Floor",
        "Ceil",
        "Greatest",
        "Least",
        # conditions and types
        "Coalesce",
        "Nullif",
        "Case",
        "If",
        "Cast",
        # dates
        "Extract",
        "TimeToStr",  # to_char(invoice_date, 'YYYY-MM')
        "DateTrunc",
        "TimestampTrunc",  # date_trunc('month', invoice_date)
        "CurrentDate",
        # text
        "Lower",
        "Upper",
        "Trim",
        "Concat",
        # ranking
        "Rank",
        "DenseRank",
        "RowNumber",
        "Lag",
        "Lead",
    }
)

# Anything that writes, locks or changes a setting, wherever it appears.
FORBIDDEN_NODES: tuple[type[exp.Expression], ...] = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Merge,
    exp.Into,  # SELECT ... INTO new_table
    exp.Lock,  # SELECT ... FOR UPDATE / FOR SHARE
    exp.Create,
    exp.Drop,
    exp.Alter,
    exp.TruncateTable,
    exp.Command,  # statements sqlglot only passes through (GRANT, VACUUM...)
    exp.Set,
    exp.Copy,
)
# How to name a forbidden node in the message to the model.
NODE_NAMES = {"into": "SELECT INTO", "lock": "FOR UPDATE / FOR SHARE"}


class SqlValidationError(ValueError):
    """The query was refused. str(error) tells the model what to change."""


@dataclass(frozen=True)
class ValidatedSql:
    sql: str  # the SQL to run, with the LIMIT applied
    limit_added: bool  # True if the LIMIT was added or lowered to MAX_ROWS


def _function_name(node: exp.Func) -> str:
    if isinstance(node, exp.Anonymous):
        return node.name
    return node.sql_name().lower()


def _parse_one_select(sql: str) -> exp.Query:
    text = sql.strip()
    if not text:
        raise SqlValidationError("The query is empty. Write one SELECT statement.")
    if len(text) > MAX_SQL_LENGTH:
        raise SqlValidationError(
            f"The query is longer than {MAX_SQL_LENGTH} characters. Make it shorter."
        )
    try:
        statements = [s for s in sqlglot.parse(text, read="postgres") if s is not None]
    except ParseError as error:
        near = error.errors[0].get("highlight") if error.errors else None
        where = f" near '{near}'" if near else ""
        raise SqlValidationError(
            f"The SQL could not be read: there is a syntax error{where}."
        ) from None
    except TokenError:
        # Raised before parsing, e.g. for a quote that is never closed.
        raise SqlValidationError(
            "The SQL could not be read: a quoted value is not closed. Close every "
            "text or date value with a single quote, such as '2026-04-01'."
        ) from None
    if len(statements) != 1:
        raise SqlValidationError(
            f"Send exactly one SQL statement; this has {len(statements)}."
        )
    tree = statements[0]
    if not isinstance(tree, exp.Select | exp.SetOperation):
        raise SqlValidationError(
            "Only SELECT queries are allowed. You cannot change data or settings."
        )
    return tree


def _check_nothing_writes(tree: exp.Query) -> None:
    for node in tree.walk():
        if isinstance(node, FORBIDDEN_NODES):
            name = NODE_NAMES.get(node.key, node.key.upper().replace("_", " "))
            raise SqlValidationError(
                f"Only SELECT queries are allowed. Remove {name}: you cannot "
                "change data, lock rows or change settings."
            )


def _check_relations(tree: exp.Query) -> None:
    own_names = {cte.alias_or_name.lower() for cte in tree.find_all(exp.CTE)}
    for table in tree.find_all(exp.Table):
        name = table.name.lower()
        schema = table.db.lower()
        if not name:  # a function used as a table: checked with the functions
            continue
        if schema and schema != "public" or table.catalog:
            raise SqlValidationError(
                f"You cannot read {table.sql(dialect='postgres')}. "
                "Read only from v_sales_scoped."
            )
        if name not in ALLOWED_RELATIONS and name not in own_names:
            raise SqlValidationError(
                f"You cannot read {table.name}. Read only from v_sales_scoped; it "
                "already has every column, so no JOIN to another table is needed."
            )


def _check_functions(tree: exp.Query) -> None:
    for node in tree.find_all(exp.Func):
        # sqlglot also counts operators such as AND, = and - as functions.
        if isinstance(node, exp.Binary | exp.Unary):
            continue
        if type(node).__name__ not in ALLOWED_FUNCTIONS:
            raise SqlValidationError(
                f"The function {_function_name(node)} is not allowed. Use only "
                "SUM, COUNT, AVG, MIN, MAX, ROUND, ABS, COALESCE, NULLIF, CASE, "
                "CAST, EXTRACT, to_char, date_trunc, LOWER, UPPER and RANK."
            )


def _check_reads_the_view(tree: exp.Query) -> None:
    """The query must read v_sales_scoped; SELECT 1 for a greeting shows no data."""
    if not any(t.name.lower() in ALLOWED_RELATIONS for t in tree.find_all(exp.Table)):
        raise SqlValidationError(
            "The query must read from v_sales_scoped. If the user is not asking "
            "about sales data, answer them without running a query."
        )


def _apply_limit(tree: exp.Query) -> tuple[exp.Query, bool]:
    """LIMIT 200 if there is none, or if the LIMIT is not a number up to 200."""
    limit = tree.args.get("limit")
    if limit is not None:
        value = limit.expression
        if isinstance(value, exp.Literal) and value.is_int:
            if int(value.name) <= MAX_ROWS:
                return tree, False
    return tree.limit(MAX_ROWS, copy=False), True


def _keep_every_group(tree: exp.Query) -> exp.Query:
    """ORDER BY ... LIMIT 1 over groups -> every group, in the same order."""
    limit = tree.args.get("limit")
    one_row = (
        limit is not None
        and isinstance(limit.expression, exp.Literal)
        and limit.expression.name == "1"
    )
    if one_row and tree.args.get("order") and tree.find(exp.Group):
        tree.set("limit", None)
    return tree


def _round_to_paise(tree: exp.Query) -> exp.Query:
    """ROUND(x) -> ROUND(x, 2): two decimals, like every amount in the app."""
    for node in tree.find_all(exp.Round):
        if node.args.get("decimals") is None:
            node.set("decimals", exp.Literal.number(2))
    return tree


def validate_sql(sql: str) -> ValidatedSql:
    """The query to run, or SqlValidationError saying what is wrong."""
    tree = _parse_one_select(sql)
    _check_nothing_writes(tree)
    _check_relations(tree)
    _check_functions(tree)
    _check_reads_the_view(tree)
    tree = _round_to_paise(tree)
    tree = _keep_every_group(tree)
    tree, limit_added = _apply_limit(tree)
    return ValidatedSql(sql=tree.sql(dialect="postgres"), limit_added=limit_added)
