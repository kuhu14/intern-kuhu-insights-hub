"""The tools the /chat model may call, run with the logged-in user's scope.

There is one tool, get_total_sales. It goes through SalesService.summarize,
the same code as GET /sales/summary, so the scope checks are the same: a
regional manager asking for another region gets an error back, never data.

A tool never raises: problems go back to the model as {"error": "..."}, so it
can tell the user what went wrong.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError

from app.errors import AuthError, NotFoundError
from app.llm.client import ToolCall
from app.schemas.enums import Region
from app.schemas.sales import SalesSummaryParams
from app.services.sales_service import SalesService

logger = logging.getLogger(__name__)

TOTAL_SALES_FILTERS = ("region", "brand", "date_from", "date_to")
EMPTY_VALUES = {"", "null", "none", "all", "any"}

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
CHAT_TOOLS = [GET_TOTAL_SALES_TOOL]


@dataclass(frozen=True)
class ToolOutcome:
    label: str  # shown to the user, e.g. get_total_sales(region=West)
    arguments: dict[str, str]  # the cleaned arguments that were used
    result: dict[str, Any]  # sent back to the model
    ok: bool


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


class ChatTools:
    def __init__(
        self, sales: SalesService, scope_region: str | None, scope_brand: str | None
    ) -> None:
        self._sales = sales
        self._scope_region = scope_region
        self._scope_brand = scope_brand

    def run(self, call: ToolCall) -> ToolOutcome:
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
        result = self._total_sales(arguments)
        ok = "error" not in result
        logger.info("chat_tool tool=%s status=%s", call.name, "ok" if ok else "error")
        return ToolOutcome(
            label=tool_label(call.name, arguments),
            arguments=arguments,
            result=result,
            ok=ok,
        )

    def _match_brand(self, brand: str) -> str | None:
        """The brand as the data spells it (navratna -> Navratna), or None."""
        for known in self._sales.brands():
            if known.lower() == brand.lower():
                return known
        return None

    def _total_sales(self, arguments: dict[str, str]) -> dict[str, Any]:
        filters = dict(arguments)
        brand = filters.get("brand")
        if brand and self._scope_brand is None and brand not in self._sales.brands():
            known = ", ".join(self._sales.brands())
            return {"error": f"Unknown brand {brand}. Brands: {known}."}
        # A scoped user naming another brand: summarize() refuses it below.
        try:
            params = SalesSummaryParams(**filters)
            totals = self._sales.summarize(params)
        except ValidationError as exc:
            problems = "; ".join(
                e["msg"].removeprefix("Value error, ") for e in exc.errors()
            )
            return {"error": f"Invalid filters: {problems}"}
        except (AuthError, NotFoundError) as exc:
            return {"error": exc.message}

        # What the figure covers: the user's scope always applies.
        return {
            "net_value": totals["net_value"],
            "net_value_text": format_inr(totals["net_value"]),
            "currency": "INR",
            "quantity": totals["quantity"],
            "invoice_lines": totals["row_count"],
            "region": filters.get("region") or self._scope_region or "all regions",
            "brand": filters.get("brand") or self._scope_brand or "all brands",
            "date_from": filters.get("date_from", "2025-04-01 (start of data)"),
            "date_to": filters.get("date_to", "2026-09-28 (end of data)"),
        }
