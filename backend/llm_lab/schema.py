"""The shape every note's labels must have, as a Pydantic model.

The same model does two jobs:
- NoteLabels.model_json_schema() is passed to Ollama's `format` parameter, so the
  model can only write JSON of this shape (structured output);
- NoteLabels.model_validate_json() checks every reply anyway, because a local
  model can still return something wrong, and we never trust it blindly.

The allowed values are written out here so the schema is fixed and readable;
check_against_sheet() makes sure they still match the practice sheet.
"""

from __future__ import annotations

from typing import Any, Literal, get_args

from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

Category = Literal[
    "stock_out",
    "delivery_logistics",
    "product_quality",
    "pricing_scheme",
    "competitor_activity",
    "demand_feedback",
    "payment_credit",
    "other",
]
Sentiment = Literal["positive", "neutral", "negative"]
Urgency = Literal["high", "medium", "low"]
SkuCode = Literal[
    "EM-1001",
    "EM-1002",
    "EM-1003",
    "EM-1004",
    "EM-1005",
    "EM-1006",
    "EM-1007",
    "EM-1008",
    "EM-1009",
    "EM-1010",
    "EM-1011",
    "EM-1012",
    "EM-1013",
    "EM-1014",
    "EM-1015",
    "EM-1016",
    "EM-1017",
    "EM-1018",
    "EM-1019",
    "EM-1020",
    "EM-1021",
    "EM-1022",
    "EM-1023",
]


class NoteLabels(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note_id: str
    category: Category
    sentiment: Sentiment
    urgency: Urgency
    sku_codes: list[SkuCode]

    @field_validator("sku_codes")
    @classmethod
    def no_repeats(cls, codes: list[str]) -> list[str]:
        # The same SKU named twice is still one SKU: keep the first of each.
        return list(dict.fromkeys(codes))


# Passed to Ollama as format=LABEL_SCHEMA.
LABEL_SCHEMA: dict[str, Any] = NoteLabels.model_json_schema()


def describe_errors(exc: ValidationError) -> str:
    """'category: Input should be ...; sku_codes.0: ...' (short, for logs/retry)."""
    return "; ".join(
        f"{'.'.join(str(p) for p in e['loc']) or 'reply'}: {e['msg']}"
        for e in exc.errors()
    )


def check_against_sheet(
    allowed: dict[str, list[str]], sku_codes: list[str]
) -> list[str]:
    """Return the differences between this schema and the sheet (empty if none)."""
    problems = []
    for field, literal in (
        ("category", Category),
        ("sentiment", Sentiment),
        ("urgency", Urgency),
    ):
        if set(get_args(literal)) != set(allowed.get(field, [])):
            problems.append(f"{field} values differ from the allowed_values sheet")
    if set(get_args(SkuCode)) != set(sku_codes):
        problems.append("sku codes differ from the skus sheet")
    return problems
