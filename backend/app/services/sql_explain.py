"""A run_sql query in plain English, for users who do not read SQL.

The chat shows "How this was worked out" above each table instead of the raw
SQL. explain_sql() reads the query that actually ran (parsed with sqlglot, the
same parser the validator uses) and describes it in a few short sentences:

    SELECT region, ROUND(SUM(net_value), 2) AS net_sales FROM v_sales_scoped
    WHERE invoice_date >= '2025-04-01' AND invoice_date < '2026-04-01'
    GROUP BY region ORDER BY net_sales DESC

    -> Calculates net sales for each region.
       Only counts sales where the invoice date is between 1 April 2025 and
       31 March 2026.
       Sorted from highest to lowest.
       Net sales means every sale added up, with returns (credit notes) taken off.

No model call: the description is instant and always matches the query. A part
it does not recognise is described in general words ("a calculated value"),
never guessed, and the SQL itself stays one click away in the chat.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from app.services.sql_validator import MAX_ROWS

FALLBACK = ["Looks up the answer in the sales data you are allowed to see."]
SCOPE_LINE = "Only sales you are allowed to see are included."

# What each column of v_sales_scoped means to a reader.
COLUMN_WORDS = {
    "net_value": "sales value",
    "qty": "units",
    "sku_name": "product",
    "sku_code": "product",
    "distributor_name": "distributor",
    "dist_code": "distributor",
    "region": "region",
    "state": "state",
    "city": "city",
    "brand": "brand",
    "category": "product category",
    "channel": "channel",
    "pack_size": "pack size",
    "invoice_no": "invoice",
    "invoice_date": "invoice date",
    "is_return": "return",
    "sale_id": "sales line",
}
PLURALS = {
    "category": "categories",
    "city": "cities",
    "product category": "product categories",
}
# Names the glossary explains, once each, after the description.
GLOSSARY = {
    "net sales": "Net sales means every sale added up, with returns (credit notes) taken off.",
    "gross sales": "Gross sales means sales before returns are taken off.",
    "value of returns": "Returns are credit notes: goods sent back, counted here as a positive amount.",
}
MONTHS = (
    "January February March April May June July August September October "
    "November December"
).split()


def the(phrase: str) -> str:
    """'region' -> 'the region'; 'the number of ...' stays as it is."""
    return phrase if phrase.startswith(("the ", "a ")) else f"the {phrase}"


def plural(word: str) -> str:
    return PLURALS.get(word, word if word.endswith("s") else f"{word}s")


def long_date(day: date) -> str:
    return f"{day.day} {MONTHS[day.month - 1]} {day.year}"


def parse_date(node: exp.Expression) -> date | None:
    if isinstance(node, exp.Cast):
        node = node.this
    if isinstance(node, exp.Literal) and node.is_string:
        try:
            return date.fromisoformat(node.this[:10])
        except ValueError:
            return None
    return None


def column_name(node: exp.Expression) -> str | None:
    return node.name if isinstance(node, exp.Column) else None


def unwrap(node: exp.Expression) -> exp.Expression:
    """ROUND(x, 2), CAST(x AS ...), (x) and x AS y all mean x here."""
    while isinstance(node, (exp.Alias, exp.Round, exp.Cast, exp.Paren)):
        node = node.this
    return node


def is_returns_flag(node: exp.Expression) -> bool | None:
    """True: only returns; False: returns left out; None: not about returns."""
    if column_name(node) == "is_return":
        return True
    if isinstance(node, exp.Not) and column_name(node.this) == "is_return":
        return False
    if isinstance(node, (exp.EQ, exp.NEQ)) and column_name(node.this) == "is_return":
        value = node.expression
        if isinstance(value, exp.Boolean):
            wanted = bool(value.this)
            return wanted if isinstance(node, exp.EQ) else not wanted
    return None


def time_unit(node: exp.Expression) -> str | None:
    """'month' or 'year' for a date turned into a month or a year."""
    node = unwrap(node)
    if isinstance(node, exp.TimeToStr) and column_name(node.this) == "invoice_date":
        fmt = node.args["format"].this if node.args.get("format") else ""
        if "%m" in fmt:
            return "month"
        if "%Y" in fmt:
            return "year"
    if isinstance(node, (exp.TimestampTrunc, exp.DateTrunc)):
        unit = node.args.get("unit")
        return str(unit.name if unit else "").lower() or None
    if isinstance(node, exp.Extract):
        return str(node.this.name).lower()
    return None


def flatten_and(node: exp.Expression | None) -> list[exp.Expression]:
    if node is None:
        return []
    node = node.this if isinstance(node, (exp.Where, exp.Having, exp.Paren)) else node
    if isinstance(node, exp.And):
        return flatten_and(node.this) + flatten_and(node.expression)
    return [node]


@dataclass
class Conditions:
    """The conditions on one query or FILTER, as phrases."""

    predicates: list[str] = field(default_factory=list)  # "the brand is Zandu"
    start: date | None = None  # first invoice day included
    end: date | None = None  # last invoice day included
    period: str | None = None  # "August 2026", from TO_CHAR(...) = '2026-08'

    def date_phrase(self, style: str) -> str | None:
        """'between 1 April 2025 and 31 March 2026' (where) or 'from 1 April
        2025 to 31 March 2026' (after a figure)."""
        if self.period:
            return f"in {self.period}"
        if self.start and self.end:
            if style == "where":
                return f"between {long_date(self.start)} and {long_date(self.end)}"
            return f"from {long_date(self.start)} to {long_date(self.end)}"
        if self.start:
            return f"on or after {long_date(self.start)}"
        if self.end:
            return f"on or before {long_date(self.end)}"
        return None

    def as_where(self) -> list[str]:
        phrases = list(self.predicates)
        dates = self.date_phrase("where")
        if dates:
            phrases.append(f"the invoice date is {dates}")
        return phrases


def read_conditions(node: exp.Expression | None, words: dict[str, str]) -> Conditions:
    found = Conditions()
    for cond in flatten_and(node):
        returns = is_returns_flag(cond)
        if returns is not None:
            found.predicates.append(
                "the line is a return" if returns else "the line is not a return"
            )
            continue
        if isinstance(cond, exp.Between) and column_name(cond.this) == "invoice_date":
            found.start = parse_date(cond.args["low"]) or found.start
            found.end = parse_date(cond.args["high"]) or found.end
            continue
        if isinstance(cond, (exp.GTE, exp.GT, exp.LT, exp.LTE)):
            if column_name(cond.this) == "invoice_date":
                day = parse_date(cond.expression)
                if day is not None:
                    if isinstance(cond, exp.GTE):
                        found.start = day
                    elif isinstance(cond, exp.GT):
                        found.start = day + timedelta(days=1)
                    elif isinstance(cond, exp.LT):
                        found.end = day - timedelta(days=1)
                    else:
                        found.end = day
                    continue
        if isinstance(cond, exp.EQ):
            unit = time_unit(cond.this)
            value = cond.expression
            if unit and isinstance(value, exp.Literal):
                text = str(value.this)
                if unit == "month" and len(text) >= 7:
                    year, month = int(text[:4]), int(text[5:7])
                    found.period = f"{MONTHS[month - 1]} {year}"
                    continue
                if unit == "year":
                    found.period = f"{text[:4]}"
                    continue
        found.predicates.append(describe_condition(cond, words))
    return found


def literal_text(node: exp.Expression) -> str:
    if isinstance(node, exp.Literal):
        return str(node.this)
    if isinstance(node, exp.Boolean):
        return "yes" if node.this else "no"
    return "a value"


def describe_condition(cond: exp.Expression, words: dict[str, str]) -> str:
    """One condition as a phrase, such as "the brand is Navratna"."""
    if isinstance(cond, exp.Paren):
        return describe_condition(cond.this, words)
    if isinstance(cond, exp.Or):
        return (
            f"{describe_condition(cond.this, words)} or "
            f"{describe_condition(cond.expression, words)}"
        )
    if isinstance(cond, exp.Not):
        return f"not ({describe_condition(cond.this, words)})"
    left = the(describe(cond.this, words)) if isinstance(cond, exp.Binary) else ""
    if isinstance(cond, exp.EQ):
        return f"{left} is {literal_text(cond.expression)}"
    if isinstance(cond, exp.NEQ):
        return f"{left} is not {literal_text(cond.expression)}"
    if isinstance(cond, (exp.Like, exp.ILike)):
        if column_name(cond.this) in ("sku_name", "distributor_name"):
            left += " name"
        pattern = literal_text(cond.expression)
        core = pattern.strip("%")
        if pattern.startswith("%") and pattern.endswith("%"):
            return f"{left} contains {core}"
        if pattern.endswith("%"):
            return f"{left} starts with {core}"
        if pattern.startswith("%"):
            return f"{left} ends with {core}"
        return f"{left} is {core}"
    if isinstance(cond, exp.In):
        values = join_words([literal_text(v) for v in cond.expressions], "or")
        return f"{the(describe(cond.this, words))} is {values}"
    compare = {
        exp.GT: "more than",
        exp.GTE: "at least",
        exp.LT: "less than",
        exp.LTE: "at most",
    }
    for kind, word in compare.items():
        if isinstance(cond, kind):
            return f"{left} is {word} {literal_text(cond.expression)}"
    return "a further condition (see the query)"


def describe_aggregate(
    agg: exp.Expression, cond: exp.Expression | None, words: dict[str, str]
) -> str:
    """SUM(net_value) -> 'net sales'; with FILTER (WHERE ...) the filter too."""
    returns = None
    extra = Conditions()
    if cond is not None:
        conds = flatten_and(cond)
        flags = [is_returns_flag(c) for c in conds]
        returns = next((f for f in flags if f is not None), None)
        rest = [c for c, f in zip(conds, flags, strict=True) if f is None]
        if rest:
            extra = read_conditions(exp.and_(*rest), words)

    target = column_name(unwrap(agg.this)) if agg.this is not None else None
    if isinstance(agg, exp.Sum) and target == "net_value":
        name = {None: "net sales", False: "gross sales", True: "the value of returns"}[
            returns
        ]
    elif isinstance(agg, exp.Sum) and target == "qty":
        name = {
            None: "units sold (returns taken off)",
            False: "units sold before returns",
            True: "units returned",
        }[returns]
    elif isinstance(agg, exp.Avg) and target == "net_value":
        name = "the average value per sales line"
    elif isinstance(agg, exp.Avg) and target == "qty":
        name = "the average units per sales line"
    elif isinstance(agg, exp.Count):
        inner = agg.this
        if isinstance(inner, exp.Distinct) and inner.expressions:
            what = COLUMN_WORDS.get(column_name(inner.expressions[0]) or "", "value")
            name = f"the number of different {plural(what)}"
        else:
            name = "the number of sales lines"
    elif isinstance(agg, (exp.Min, exp.Max)) and target == "invoice_date":
        name = (
            "the first invoice date"
            if isinstance(agg, exp.Min)
            else "the last invoice date"
        )
    elif isinstance(agg, (exp.Min, exp.Max, exp.Sum, exp.Avg)):
        kind = {
            exp.Min: "the lowest",
            exp.Max: "the highest",
            exp.Sum: "the total",
            exp.Avg: "the average",
        }
        name = f"{kind[type(agg)]} {COLUMN_WORDS.get(target or '', 'value')}"
    else:
        return "a calculated value"
    if returns is not None and isinstance(agg, (exp.Avg, exp.Count)):
        name += " that are returns" if returns else " that are not returns"

    if extra.predicates:
        name += " where " + " and ".join(extra.as_where())
    else:
        dates = extra.date_phrase("after")
        if dates:
            name += f" {dates}"
    return name


AGGREGATES = (exp.Sum, exp.Avg, exp.Count, exp.Min, exp.Max)


def describe(node: exp.Expression, words: dict[str, str]) -> str:
    """Any expression as a short phrase. `words` holds names for aliases."""
    node = unwrap(node)
    unit = time_unit(node)
    if unit:
        return unit
    if isinstance(node, exp.Column):
        return words.get(node.name) or COLUMN_WORDS.get(
            node.name, node.name.replace("_", " ")
        )
    if isinstance(node, exp.Filter):
        where = node.expression
        return describe_aggregate(node.this, where.this if where else None, words)
    if isinstance(node, AGGREGATES):
        return describe_aggregate(node, None, words)
    if isinstance(node, exp.Neg):
        inner = describe(node.this, words)
        return inner if "returns" in inner else f"minus {inner}"
    if isinstance(node, exp.Div):
        top, bottom = unwrap(node.this), unwrap(node.expression)
        percent = False
        if isinstance(top, exp.Mul):
            for side, other in ((top.this, top.expression), (top.expression, top.this)):
                if isinstance(side, exp.Literal) and str(side.this) == "100":
                    top, percent = unwrap(other), True
                    break
        joiner = "as a percentage of" if percent else "divided by"
        return f"{describe(top, words)} {joiner} {describe(bottom, words)}"
    if isinstance(node, exp.Mul):
        for side, other in ((node.this, node.expression), (node.expression, node.this)):
            if isinstance(side, exp.Literal) and str(side.this) == "100":
                inner = unwrap(other)
                if isinstance(inner, exp.Div):
                    return describe(
                        exp.Div(
                            this=exp.Mul(this=side, expression=inner.this),
                            expression=inner.expression,
                        ),
                        words,
                    )
        return f"{describe(node.this, words)} times {describe(node.expression, words)}"
    if isinstance(node, exp.Sub):
        return f"{describe(node.this, words)} minus {describe(node.expression, words)}"
    if isinstance(node, exp.Add):
        return f"{describe(node.this, words)} plus {describe(node.expression, words)}"
    if isinstance(node, exp.Literal):
        return str(node.this)
    return "a calculated value"


def is_measure(node: exp.Expression) -> bool:
    """True for a figure that is worked out (a sum, a count, a share...)."""
    return any(True for _ in unwrap(node).find_all(*AGGREGATES)) or isinstance(
        unwrap(node), (exp.Sub, exp.Add, exp.Div, exp.Mul, exp.Neg)
    )


def join_words(parts: list[str], last: str = "and") -> str:
    """['a', 'b', 'c'] -> 'a, b and c'."""
    if len(parts) <= 1:
        return "".join(parts)
    return ", ".join(parts[:-1]) + f" {last} " + parts[-1]


def explain_sql(sql: str) -> list[str]:
    """The query as a few plain sentences. Never raises."""
    try:
        tree = sqlglot.parse_one(sql, read="postgres")
        if not isinstance(tree, exp.Select):
            return list(FALLBACK)
        return explain_select(tree)
    except (SqlglotError, ValueError, KeyError, AttributeError, TypeError, IndexError):
        return list(FALLBACK)


def by_position(node: exp.Expression, select: exp.Select) -> exp.Expression:
    """GROUP BY 1 / ORDER BY 2 mean the first / second column of the select."""
    if isinstance(node, exp.Literal) and not node.is_string:
        index = int(node.this) - 1
        if 0 <= index < len(select.expressions):
            return select.expressions[index]
    return node


def explain_select(select: exp.Select) -> list[str]:
    words: dict[str, str] = {}
    source = select
    source_from = select.args.get("from_") or select.args.get("from")
    inner = source_from.this if source_from is not None else None
    if isinstance(inner, exp.Subquery) and isinstance(inner.this, exp.Select):
        # SELECT ... FROM (SELECT ... GROUP BY ...) AS t: the inner query holds
        # the filters and the groups; its column names stand for its figures.
        source = inner.this
        for projection in source.expressions:
            if projection.alias_or_name:
                words[projection.alias_or_name] = describe(projection, words)
    elif inner is not None and not isinstance(inner, exp.Table):
        return list(FALLBACK)

    # The select list's own names: GROUP BY month means the TO_CHAR(...) month.
    for projection in select.expressions:
        if isinstance(projection, exp.Alias) and projection.alias not in words:
            words[projection.alias] = describe(projection.this, words)

    measures = [p for p in select.expressions if is_measure(p)]
    groups = [
        describe(by_position(g, source), words)
        for g in (source.args.get("group") or exp.Group()).expressions
    ]
    dims = groups or [
        word
        for p in select.expressions
        if not is_measure(p) and (word := describe(p, words)) != "a calculated value"
    ]

    lines: list[str] = []
    each = f" for each {join_words(groups)}" if groups else ""
    if any(isinstance(p, exp.Star) for p in select.expressions):
        lines.append("Lists the matching sales lines, with every detail.")
    elif measures:
        figures = join_words([describe(m, words) for m in measures])
        comma = "," if each and len(figures) > 40 else ""
        lines.append(f"Calculates {figures}{comma}{each}.")
    elif dims:
        lines.append(f"Lists each {join_words(dims)}.")

    conditions = read_conditions(source.args.get("where"), words).as_where()
    if conditions:
        lines.append(f"Only counts sales where {join_words(conditions)}.")

    having = source.args.get("having")
    if having is not None and groups:
        kept = [describe_condition(c, words) for c in flatten_and(having)]
        lines.append(f"Keeps only the {plural(groups[0])} where {join_words(kept)}.")

    order = select.args.get("order")
    limit = select.args.get("limit")
    limit_value = None
    if limit is not None and isinstance(limit.expression, exp.Literal):
        limit_value = int(limit.expression.this)
    if order is not None and order.expressions:
        first = order.expressions[0]
        ordered = by_position(first.this, select)
        what = describe(ordered, words)
        descending = bool(first.args.get("desc"))
        if what in ("month", "year", "invoice date"):
            sort = (
                "Sorted with the latest first" if descending else "Sorted in date order"
            )
        elif is_measure(ordered) or what not in [*groups, *dims]:
            sort = (
                "Sorted from highest to lowest"
                if descending
                else "Sorted from lowest to highest"
            )
        else:
            sort = (
                "Sorted in reverse alphabetical order"
                if descending
                else "Sorted in alphabetical order"
            )
        if limit_value is not None and limit_value < MAX_ROWS:
            sort += f", keeping the first {limit_value}"
        lines.append(sort + ".")
    elif limit_value is not None and limit_value < MAX_ROWS:
        lines.append(f"Shows at most {limit_value} rows.")

    text = " ".join(lines).lower()
    for name, meaning in GLOSSARY.items():
        if name in text:
            lines.append(meaning)
    lines.append(SCOPE_LINE)
    return lines
