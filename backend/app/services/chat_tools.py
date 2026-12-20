"""The tools the /chat model may call, run with the logged-in user's scope.

get_total_sales (Week 8) goes through SalesService.summarize, the same code as
GET /sales/summary, so the scope checks are the same: a regional manager asking
for another region gets an error back, never data.

run_sql (Week 9) runs one checked SELECT on v_sales_scoped as readonly_app; see
app/services/sql_tool.py.

search_docs (Week 10) finds passages in the policy and product documents; see
app/services/doc_tool.py. The model answers from them, so it has no reply.

The app writes the answer itself (ToolOutcome.reply), so the model is not called
a second time just to repeat the figure. On a laptop CPU that halves the wait,
and the figure cannot be copied wrongly.

A tool never raises: a problem the model can fix, such as a wrong date format,
goes back to it as {"error": "..."} without a reply, so it can try again.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date
from typing import Any

from pydantic import ValidationError

from app.errors import AuthError, NotFoundError
from app.llm.client import ToolCall
from app.rag.search import DocHit
from app.schemas.enums import Region
from app.schemas.sales import SalesSummaryParams
from app.services.doc_tool import SEARCH_DOCS_TOOL, DocSearcher, run_search_docs
from app.services.sales_service import SalesService
from app.services.sql_tool import RUN_SQL_TOOL, SqlResult, SqlTool

logger = logging.getLogger(__name__)

TOTAL_SALES_FILTERS = ("region", "brand", "date_from", "date_to")
EMPTY_VALUES = {"", "null", "none", "all", "any"}
DATA_START = date(2025, 4, 1)
DATA_END = date(2026, 9, 28)

# Sent to the model in Ollama's `tools` format.
GET_TOTAL_SALES_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "get_total_sales",
        "description": (
            "Total net sales value in Indian rupees, total quantity and number "
            "of invoice lines, for the user's allowed data. Every filter is "
            "optional; leave out a filter the user did not ask for."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "region": {
                    "type": "string",
                    "enum": [r.value for r in Region],
                    "description": "Sales region",
                },
                "brand": {
                    "type": "string",
                    "description": "Brand name, e.g. Navratna or Zandu",
                },
                "date_from": {
                    "type": "string",
                    "description": "First day to include, YYYY-MM-DD",
                },
                "date_to": {
                    "type": "string",
                    "description": "Last day to include, YYYY-MM-DD",
                },
            },
            "required": [],
        },
    },
}
# Week 9: the model writes SQL. get_total_sales stays for Week 8's tests and
# can be offered again by adding it here. Week 10: and searches the documents.
CHAT_TOOLS = [RUN_SQL_TOOL, SEARCH_DOCS_TOOL]


@dataclass(frozen=True)
class ToolOutcome:
    label: str  # shown to the user, e.g. get_total_sales(region=West)
    arguments: dict[str, str]  # the cleaned arguments that were used
    result: dict[str, Any]  # sent back to the model if it has to answer
    ok: bool
    reply: str | None = None  # the finished answer; None: the model must go on
    sql_result: SqlResult | None = None  # run_sql: the rows, for the user
    doc_query: str | None = None  # search_docs: what was searched
    doc_hits: list[DocHit] | None = None  # search_docs: the passages, for the user


def clean_arguments(raw: dict[str, Any]) -> dict[str, str]:
    """Keep the known filters, as text, without empty values such as "" or "all".

    Unknown keys are dropped; a region is matched without caring about case.
    """
    cleaned = {}
    for name in TOTAL_SALES_FILTERS:
        value = raw.get(name)
        if value is None or str(value).strip().lower() in EMPTY_VALUES:
            continue
        cleaned[name] = str(value).strip()
    if "region" in cleaned:
        for region in Region:
            if cleaned["region"].lower() == region.value.lower():
                cleaned["region"] = region.value
    return cleaned


def tool_label(name: str, arguments: dict[str, str]) -> str:
    inside = ", ".join(f"{key}={value}" for key, value in arguments.items())
    return f"{name}({inside})"


def format_inr(value: float) -> str:
    """18726486.86 -> "18,726,486.86" (the same digits the API returns)."""
    return f"{value:,.2f}"


def long_date(day: date) -> str:
    return f"{day.day} {day:%B %Y}"


def total_sales_reply(params: SalesSummaryParams, result: dict[str, Any]) -> str:
    """The answer to the user, saying exactly what the figure covers."""
    region, brand = result["region"], result["brand"]
    where = region if region == "all regions" else f"the {region} region"
    start = long_date(params.date_from or DATA_START)
    end = long_date(params.date_to or DATA_END)
    covers = f"in {where} for {brand}, from {start} to {end}"
    if result["invoice_lines"] == 0:
        return f"There are no sales {covers}."
    return (
        f"Total sales {covers}, are ₹{result['net_value_text']} "
        f"({result['quantity']:,.0f} units in {result['invoice_lines']:,} "
        "invoice lines)."
    )


class ChatTools:
    def __init__(
        self,
        sales: SalesService,
        scope_region: str | None,
        scope_brand: str | None,
        sql: SqlTool | None = None,
        docs: DocSearcher | None = None,
    ) -> None:
        self._sales = sales
        self._scope_region = scope_region
        self._scope_brand = scope_brand
        self._sql = sql
        self._docs = docs

    def run(self, call: ToolCall, question: str | None = None) -> ToolOutcome:
        """Run one tool call. `question` is the user's newest message, which
        search_docs also searches with."""
        if call.name == "run_sql" and self._sql is not None:
            return self._run_sql(call)
        if call.name == "search_docs" and self._docs is not None:
            return self._search_docs(call, question)
        if call.name != "get_total_sales":
            return ToolOutcome(
                label=f"{call.name}()",
                arguments={},
                result={"error": f"There is no tool called {call.name}."},
                ok=False,
            )
        arguments = clean_arguments(call.arguments)
        if "brand" in arguments:
            arguments["brand"] = (
                self._match_brand(arguments["brand"]) or arguments["brand"]
            )
        result, reply = self._total_sales(arguments)
        ok = "error" not in result
        logger.info("chat_tool tool=%s status=%s", call.name, "ok" if ok else "error")
        return ToolOutcome(
            label=tool_label(call.name, arguments),
            arguments=arguments,
            result=result,
            ok=ok,
            reply=reply,
        )

    def _run_sql(self, call: ToolCall) -> ToolOutcome:
        assert self._sql is not None
        outcome = self._sql.run(call.arguments)
        ran = outcome.result
        sql = ran.sql if ran else str(call.arguments.get("sql") or "")
        return ToolOutcome(
            label="run_sql",
            arguments={"sql": sql},
            result=outcome.for_model,
            ok=ran is not None,
            reply=outcome.reply,
            sql_result=ran,
        )

    def _search_docs(self, call: ToolCall, question: str | None) -> ToolOutcome:
        assert self._docs is not None
        outcome = run_search_docs(call.arguments, self._docs, question)
        arguments = {"query": outcome.query}
        return ToolOutcome(
            label=tool_label("search_docs", arguments),
            arguments=arguments,
            result=outcome.for_model,
            ok=outcome.ok,
            reply=outcome.reply,
            doc_query=outcome.query if outcome.ok else None,
            doc_hits=outcome.hits if outcome.ok else None,
        )

    def _match_brand(self, brand: str) -> str | None:
        """The brand as the data spells it (navratna -> Navratna), or None."""
        for known in self._sales.brands():
            if known.lower() == brand.lower():
                return known
        return None

    def _total_sales(
        self, arguments: dict[str, str]
    ) -> tuple[dict[str, Any], str | None]:
        """The result for the model, and the answer for the user if there is one."""
        filters = dict(arguments)
        brand = filters.get("brand")
        if brand and self._scope_brand is None and brand not in self._sales.brands():
            known = ", ".join(self._sales.brands())
            message = f"Unknown brand {brand}. Brands: {known}."
            return {"error": message}, message
        # A scoped user naming another brand: summarize() refuses it below.
        try:
            params = SalesSummaryParams(**filters)
            totals = self._sales.summarize(params)
        except ValidationError as exc:
            problems = "; ".join(
                e["msg"].removeprefix("Value error, ") for e in exc.errors()
            )
            return {"error": f"Invalid filters: {problems}"}, None
        except (AuthError, NotFoundError) as exc:
            return {"error": exc.message}, exc.message

        # What the figure covers: the user's scope always applies.
        result = {
            "net_value": totals["net_value"],
            "net_value_text": format_inr(totals["net_value"]),
            "currency": "INR",
            "quantity": totals["quantity"],
            "invoice_lines": totals["row_count"],
            "region": filters.get("region") or self._scope_region or "all regions",
            "brand": filters.get("brand") or self._scope_brand or "all brands",
            "date_from": filters.get("date_from", f"{DATA_START} (start of data)"),
            "date_to": filters.get("date_to", f"{DATA_END} (end of data)"),
        }
        return result, total_sales_reply(params, result)
