"""The /chat conversation: builds the messages, runs the tool-call loop and
turns the model's streamed reply into Server-Sent Events (SSE).

Events, each `event: <name>` plus one line of JSON `data`:

    token  {"text": "..."}                     a piece of the reply, in order
    tool   {"name": .., "arguments": {..}, "label": "get_total_sales(region=West)",
            "ok": true}                        the model used a tool
    sql_result {"sql": .., "columns": [..], "rows": [[..]], "row_count": ..,
            "duration_ms": .., "truncated": false,
            "chart": {"kind": "line" | "bar", "x": .., "y": ..} | null}
                                               a run_sql query ran: the UI shows
                                               the SQL, the table and the chart
    done   {"input_tokens": .., "output_tokens": .., "duration_ms": ..,
            "llm_calls": .., "tool_calls": ..}
    error  {"code": "LLM_UNAVAILABLE", "message": "..."}

Every stream ends with exactly one done or error event, unless the user stops it.

The tool loop: the model is called with the tools. If it asks for a tool, the
tool runs (with the user's scope). A tool that worked, or refused the user, comes
with a finished answer, which is sent as it is: no second model call, so the
user waits half as long. Otherwise (the model got the arguments wrong) the result
is added to the conversation and the model is called again, at most
MAX_TOOL_ROUNDS times; the last call is made without tools so it must answer.

run_sql (Week 9) returns rows, not an answer, so the model is called again to
explain them. A query that was refused or failed goes back to the model with
the error, so it can correct it: the first try and 2 corrections, then one
call to answer, is MAX_TOOL_ROUNDS = 4. SqlTool gives up with an apology after
the third failed try.

Guardrails (Week 9): before any model call, the newest question is checked by
guardrails.check_question. A request to change data, for credentials, for a
forecast or for data that does not exist gets a fixed reply: no model call and
no SQL, so done reports llm_calls 0. A reply that claims it changed data
gets a correction added: nothing can be changed.

warm_up() loads the model and lets Ollama read the system prompt and the tools
before the first question; Ollama then reuses that work.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Iterator, Sequence
from typing import Any

from app.llm.client import LLMClient, LLMError
from app.llm.prompt_files import load_schema_notes, load_system_prompt
from app.repositories.user_repository import UserRecord
from app.schemas.chat import ChatMessage
from app.services.chat_tools import CHAT_TOOLS, ChatTools
from app.services.guardrails import (
    CHANGE_CORRECTION,
    check_question,
    claims_a_change,
)
from app.services.sql_tool import answer_data

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = "chat_system_v5"
MAX_TOOL_ROUNDS = 4  # run_sql: first try + 2 self-corrections + the answer


def sse(event: str, data: dict[str, Any]) -> str:
    """One SSE event. JSON keeps newlines in the text from breaking the format."""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def describe_scope(user: UserRecord) -> str:
    region = f"{user.region_scope} region only" if user.region_scope else "all regions"
    brand = f"{user.brand_scope} brand only" if user.brand_scope else "all brands"
    return f"{region}, {brand}"


class ChatService:
    def __init__(self, llm: LLMClient, user: UserRecord, tools: ChatTools) -> None:
        self._llm = llm
        self._user = user
        self._tools = tools

    def build_messages(self, history: Sequence[ChatMessage]) -> list[dict[str, Any]]:
        system = load_system_prompt(
            SYSTEM_PROMPT,
            schema=load_schema_notes(),
            full_name=self._user.full_name,
            role=self._user.role,
            scope=describe_scope(self._user),
        )
        return [
            {"role": "system", "content": system},
            *({"role": m.role, "content": m.content} for m in history),
        ]

    def warm_up(self) -> None:
        """Get Ollama ready for this user's first question. Never raises: if the
        model is down, the question itself reports it."""
        messages = [
            *self.build_messages([]),
            {"role": "user", "content": "Hi"},
        ]
        try:
            # One token is enough: only the loading and reading matter.
            self._llm.chat(
                messages, purpose="chat", tools=CHAT_TOOLS, options={"num_predict": 1}
            )
        except LLMError:
            logger.warning("chat_warm_up status=error")

    def stream(self, history: Sequence[ChatMessage]) -> Iterator[str]:
        """Yield SSE events for the reply. Closing this generator (the user
        pressed Stop) closes the model stream too, so the model stops writing."""
        # Counts only: the messages themselves can hold customer data.
        logger.info(
            "chat_request user_id=%d messages=%d", self._user.user_id, len(history)
        )
        guard = check_question(history[-1].content)
        if guard is not None:
            # The kind only: the question itself can hold customer data.
            logger.info("chat_guard user_id=%d kind=%s", self._user.user_id, guard.kind)
            yield sse("token", {"text": guard.reply})
            yield sse(
                "done",
                {
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "duration_ms": 0,
                    "llm_calls": 0,
                    "tool_calls": 0,
                },
            )
            return
        messages = self.build_messages(history)
        totals = {"input_tokens": 0, "output_tokens": 0, "duration_ms": 0.0}
        tool_calls = 0
        written: list[str] = []  # the reply so far
        for round_no in range(1, MAX_TOOL_ROUNDS + 1):
            last_round = round_no == MAX_TOOL_ROUNDS
            chunks = self._llm.stream_chat(
                messages, purpose="chat", tools=None if last_round else CHAT_TOOLS
            )
            result = None
            try:
                for chunk in chunks:
                    if chunk.text:
                        written.append(chunk.text)
                        yield sse("token", {"text": chunk.text})
                    if chunk.done:
                        result = chunk.result
            except LLMError:
                yield sse(
                    "error",
                    {
                        "code": "LLM_UNAVAILABLE",
                        "message": "The assistant is not available right now. "
                        "Please try again in a minute.",
                    },
                )
                return
            finally:
                chunks.close()
            if result is None:  # pragma: no cover - the client always ends with done
                return

            totals["input_tokens"] += result.input_tokens
            totals["output_tokens"] += result.output_tokens
            totals["duration_ms"] += result.duration_ms
            # The last call is made without tools; ignore any it asks for anyway.
            if not result.tool_calls or last_round:
                break

            # The model asked for tools: run them and give it the results.
            messages.append(
                {
                    "role": "assistant",
                    "content": result.content,
                    "tool_calls": [
                        {"function": {"name": c.name, "arguments": c.arguments}}
                        for c in result.tool_calls
                    ],
                }
            )
            replies: list[str | None] = []
            for call in result.tool_calls:
                tool_calls += 1
                outcome = self._tools.run(call)
                replies.append(outcome.reply)
                yield sse(
                    "tool",
                    {
                        "name": call.name,
                        "arguments": outcome.arguments,
                        "label": outcome.label,
                        "ok": outcome.ok,
                    },
                )
                if outcome.sql_result is not None:
                    yield sse("sql_result", answer_data(outcome.sql_result))
                messages.append(
                    {
                        "role": "tool",
                        "tool_name": call.name,
                        "content": json.dumps(outcome.result, ensure_ascii=False),
                    }
                )
            if all(replies):
                # dict.fromkeys: the same answer twice is written once.
                text = "\n".join(dict.fromkeys(r for r in replies if r))
                yield sse("token", {"text": f"\n{text}" if result.content else text})
                break

        if claims_a_change("".join(written)):
            logger.info("chat_guard user_id=%d kind=claimed_change", self._user.user_id)
            yield sse("token", {"text": CHANGE_CORRECTION})
        yield sse(
            "done",
            {
                "input_tokens": totals["input_tokens"],
                "output_tokens": totals["output_tokens"],
                "duration_ms": round(totals["duration_ms"]),
                "llm_calls": round_no,
                "tool_calls": tool_calls,
            },
        )
