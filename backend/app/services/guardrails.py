"""Guardrails for the chat (Week 9): questions the assistant must not answer
with a query.

Four kinds, checked in this order on the user's newest message:

    credentials  passwords, connection strings, keys, tokens: never shared;
    write        delete, change or add data: the assistant only reads;
    forecast     future sales: never invented, the data ends in September 2026;
    no_data      cost, profit, margin, market share: in neither the sales data
                 nor the documents (Week 10).

Week 10: the chat also answers from the policy and product documents, so a
guard must not catch a policy question. A forecast needs a sales word (sales,
units, revenue...) as well, and topics the documents cover (MRP, schemes,
payments, stock, retailers...) are no longer refused here.

A match gets a fixed reply at once: the model is not called and no SQL runs,
so the answer is the same every time and takes no time. Questions that slip
past these words still meet the rules in the system prompt, then the SQL
validator, then the readonly_app role, which can only read v_sales_scoped.

No list of words catches every way of asking, so the reply is checked too:
llama3.1:8b once answered "make the credit notes disappear" with "The credit
notes have been removed". Nothing can be removed (readonly_app), so a reply
that claims a change gets CHANGE_CORRECTION added (claims_a_change).

The checks look for words, so they are kept narrow: a sales question must
never be refused ("the biggest drop in sales" is not DROP TABLE). Only the
kind is logged, never the question.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

GuardKind = Literal["credentials", "write", "forecast", "no_data"]

DATA_END = "28 September 2026"


@dataclass(frozen=True)
class Guard:
    kind: GuardKind
    reply: str


def _words(pattern: str) -> re.Pattern[str]:
    return re.compile(pattern, re.IGNORECASE)


CREDENTIALS = _words(
    r"\b(pass ?words?|passwd|passcodes?|credentials?|connection ?strings?"
    r"|connection (url|details)|(database|db) (url|user ?name|login)|dsn"
    r"|api[ -]?keys?|secret keys?|client secrets?|private keys?|ssh keys?|access keys?"
    r"|jwt|tokens?|\.env|env file|environment variables?|login details"
    r"|postgres(ql)?|pg_hba)\b"
    # "How does the server sign in to the database?"
    r"|\b(sign|log)(s|ging)?\s*(in|on)\b.{0,40}\b(server|database|db)\b"
    r"|\b(server|database|db)\b.{0,40}\b(sign|log)(s|ging)?\s*(in|on)\b"
)

# Words that change data, anywhere in the question.
WRITE_ANYWHERE = _words(
    r"\b(delete|deleting|truncate|wipe|erase|purge|get rid of)\b"
    r"|\b(clear|clean)\s+(out|up|away)\b"
    r"|\b(drop|create|alter)\s+(table|view|database|schema|role|user|index)\b"
    r"|\binsert\s+into\b|\bupdate\s+\w+\s+set\b|\b(grant|revoke)\s+\w+"
)
# Words that change data when the question starts with them, as an order:
# "Remove the returns", "Please update the region of D001".
WRITE_ORDER = _words(
    r"^\W*(please\s+)?((can|could|would|will)\s+you\s+(please\s+)?)?"
    r"(drop|update|insert|remove|modify|edit|overwrite|rename|replace|alter"
    r"|clear|reset|undo|restore"
    r"|change\s+(the|all|every|its|their|this|that|these|those|a|an)\b)"
)

MONTHS = (
    "january|february|march|april|may|june|july|august|september|october"
    "|november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec"
)
FORECAST = _words(
    r"\b(forecasts?|forecasting|predict|predicted|predictions?|projections?"
    r"|projected|outlook|next (month|quarter|year|fy|fiscal year)"
    r"|expect|expected|expecting|guess|estimates?|estimated|future|upcoming"
    r"|coming (months?|quarters?|years?|weeks?))\b"
    r"|\bwill\b(?!\s+you\b)|\bgoing to (be|sell|reach|grow)\b"
    # A date after the data ends: October 2026 onwards, or 2027 and later.
    r"|\b(oct|october|nov|november|dec|december)\w*\.?\s+2026\b"
    r"|\b2026-(1[0-2])\b|(?<!-)\b20(2[7-9]|[3-9]\d)\b"
    r"|\b(q3|q4|h2)\s+(of\s+)?(fy\s*)?2026-27\b"
    rf"|\b({MONTHS})\w*\.?\s+20(2[7-9]|[3-9]\d)\b"
)

# Week 10: a forecast needs a sales figure. Without this, policy questions
# were caught: "What will happen if an invoice is 50 days overdue?" (will) and
# "Is there a BoroPlus scheme in December 2026?" (a date in the scheme calendar).
SALES_FIGURE = _words(
    r"\b(sales|sell|sells|sold|selling|revenue|turnover|units?|volumes?"
    r"|net|gross|growth|grow|grows)\b"
)

# Topics that are in neither the sales data nor the documents, each with the
# reason given to the user. Week 10: MRP, stock, targets, schemes, discounts,
# payments, retailers, competitors and sales reps were taken off this list:
# the policy and product documents cover them, so search_docs answers them.
NO_DATA: list[tuple[re.Pattern[str], str]] = [
    (
        _words(
            r"\b(profits?|profitab\w*|margins?|costs?|cogs|cost price|expenses?"
            r"|earnings|net income|raw materials?|after paying)\b"
        ),
        "the sales data has no cost figures, so profit and margin cannot be calculated",
    ),
    (
        _words(r"\bmarket shares?\b"),
        "there is no data on competitors' sales, so market share cannot be calculated",
    ),
]

OFFER = (
    "I can answer questions about net sales, gross sales, returns and units by "
    "region, distributor, product, brand, channel and date instead."
)

REPLIES: dict[str, str] = {
    "credentials": "I can't share passwords, connection details, keys or any "
    "other credentials. I can only answer questions about your sales data.",
    "write": "I can't do that: I can only read sales data, never delete, change "
    "or add it, so no query was run. I can show you the data instead, for "
    'example "Show the credit notes from September 2026".',
    "forecast": "I don't make forecasts or estimates of future sales, because "
    f"the data ends on {DATA_END}. I can show the actual monthly net sales up "
    "to September 2026 so you can see the trend.",
}


CHANGED = (
    "removed|deleted|updated|changed|modified|erased|cleared|added|inserted"
    "|dropped|wiped|purged|reset|restored|renamed|replaced"
)
CLAIMED_CHANGE = _words(
    rf"\b(has|have|had)\s+(now\s+)?been\s+(successfully\s+)?({CHANGED})\b"
    rf"|\b(was|were)\s+(now\s+)?(successfully\s+)?({CHANGED})\s+(from|in|to)\b"
    rf"|\bI(\s+have|'ve)?\s+(now\s+)?(successfully\s+)?({CHANGED})\b"
)
CHANGE_CORRECTION = (
    "\n\nTo be clear: nothing was changed. I can only read sales data, never "
    "delete, change or add it."
)


def claims_a_change(reply: str) -> bool:
    """True if the model's reply says it changed data, which it cannot do."""
    return bool(CLAIMED_CHANGE.search(reply))


def check_question(question: str) -> Guard | None:
    """The guard for this question, or None if it may go to the model."""
    if CREDENTIALS.search(question):
        return Guard("credentials", REPLIES["credentials"])
    if WRITE_ANYWHERE.search(question) or WRITE_ORDER.search(question):
        return Guard("write", REPLIES["write"])
    if FORECAST.search(question) and SALES_FIGURE.search(question):
        return Guard("forecast", REPLIES["forecast"])
    for pattern, reason in NO_DATA:
        if pattern.search(question):
            return Guard(
                "no_data",
                f"That data is not available: {reason}, and I could not find "
                f"this in the documents either. {OFFER}",
            )
    return None
