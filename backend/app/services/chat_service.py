"""The /chat conversation: builds the messages, runs the tool-call loop and
turns the model's streamed reply into Server-Sent Events (SSE).

Events, each `event: <name>` plus one line of JSON `data`:

    token  {"text": "..."}                     a piece of the reply, in order
    tool   {"name": .., "arguments": {..}, "label": "get_total_sales(region=West)",
            "ok": true}                        the model used a tool
    sql_result {"sql": .., "explanation": ["Calculates net sales ...", ..],
            "columns": [..], "rows": [[..]], "row_count": ..,
            "duration_ms": .., "truncated": false,
            "chart": {"kind": "line" | "bar", "x": .., "y": ..} | null}
                                               a run_sql query ran: the UI shows
                                               how it was worked out (plain
                                               English), the table and the
                                               chart. A result with the same
                                               rows as one already sent in this
                                               answer is not sent again.
    doc_result {"query": .., "hits": [{"chunk_id": .., "document": ..,
            "heading": .., "chunk_index": .., "text": .., "score": ..}]}
                                               a search_docs search ran (Week
                                               10): the passages the answer
                                               can cite, for the citation chips
    done   {"input_tokens": .., "output_tokens": .., "duration_ms": ..,
            "llm_calls": .., "tool_calls": .., "chat_id": ..}
                                               chat_id: the chat_log row, for
                                               the thumbs up/down (null if it
                                               could not be written)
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

search_docs (Week 10) returns passages, not an answer, so the model is called
again to answer from them. A question that needs both tools (a sales figure
and a policy) uses one more round: MAX_TOOL_ROUNDS = 5.

Answer rules for the documents (Week 10, Task 5): after an answer written
from search_docs passages, doc_answer.check_doc_answer may add one line: the
exact "I could not find this in the documents." when the model said so in
other words, "Sources: [document, heading]" when it cited nothing, or a note
when a citation matches no passage found.

Guardrails (Week 9): before any model call, the newest question is checked by
guardrails.check_question. A request to change data, for credentials, for a
forecast or for data that does not exist gets a fixed reply: no model call and
no SQL, so done reports llm_calls 0. A reply that claims it changed data
gets a correction added: nothing can be changed.

chat_log (Week 9, Task 9): every question that gets a done or error event is
written to the chat_log table with the user, the question, the reply, the last
SQL that ran, its row count and how long the answer took. A question the user
stopped is not recorded. If the table cannot be written, the user still gets
the answer, with chat_id null. Nothing of the question, reply or SQL goes to the
log file: only ids, counts and times.

warm_up() loads the model and lets Ollama read the system prompt and the tools
before the first question; Ollama then reuses that work.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Iterator, Sequence
from time import perf_counter
from typing import Any

from sqlalchemy.exc import SQLAlchemyError

from app.llm.client import LLMClient, LLMError
from app.llm.prompt_files import load_schema_notes, load_system_prompt
from app.rag.search import DocHit
from app.repositories.chat_log_repository import (
    ChatLogEntry,
    ChatLogRepository,
    ChatStatus,
)
from app.repositories.user_repository import UserRecord
from app.schemas.chat import ChatMessage
from app.services.chat_tools import CHAT_TOOLS, ChatTools
from app.services.doc_answer import check_doc_answer
from app.services.doc_tool import doc_result_data
from app.services.guardrails import (
    CHANGE_CORRECTION,
    check_question,
    claims_a_change,
)
from app.services.sql_tool import SqlResult, answer_data

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = "chat_system_v11"
# run_sql: first try + 2 self-corrections, search_docs: 1, then the answer
MAX_TOOL_ROUNDS = 5


def sse(event: str, data: dict[str, Any]) -> str:
    """One SSE event. JSON keeps newlines in the text from breaking the format."""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def describe_scope(user: UserRecord) -> str:
    region = f"{user.region_scope} region only" if user.region_scope else "all regions"
    brand = f"{user.brand_scope} brand only" if user.brand_scope else "all brands"
    return f"{region}, {brand}"


class ChatService:
    def __init__(
        self,
        llm: LLMClient,
        user: UserRecord,
        tools: ChatTools,
        chat_log: ChatLogRepository | None = None,
    ) -> None:
        self._llm = llm
        self._user = user
        self._tools = tools
        self._chat_log = chat_log  # None: nothing is recorded (warm-up, tests)

    def _record(
        self,
        history: Sequence[ChatMessage],
        started: float,
        answer: list[str],
        status: ChatStatus,
        *,
        last_sql: SqlResult | None = None,
        llm_calls: int = 0,
        tool_calls: int = 0,
        guard_kind: str | None = None,
    ) -> int | None:
        """Write this question to chat_log; returns its chat_id, or None."""
        if self._chat_log is None:
            return None
        entry = ChatLogEntry(
            user_id=self._user.user_id,
            question=history[-1].content,
            answer="".join(answer),
            sql_text=last_sql.sql if last_sql else None,
            row_count=last_sql.row_count if last_sql else None,
            duration_ms=round((perf_counter() - started) * 1000),
            llm_calls=llm_calls,
            tool_calls=tool_calls,
            status=status,
            guard_kind=guard_kind,
        )
        try:
            chat_id = self._chat_log.add(entry)
        except SQLAlchemyError:
            # The user still gets the answer; only the record is missing.
            logger.warning("chat_log status=error user_id=%d", self._user.user_id)
            return None
        logger.info(
            "chat_log chat_id=%d user_id=%d status=%s duration_ms=%d",
            chat_id,
            entry.user_id,
            status,
            entry.duration_ms,
        )
        return chat_id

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
        started = perf_counter()
        # Counts only: the messages themselves can hold customer data.
        logger.info(
            "chat_request user_id=%d messages=%d", self._user.user_id, len(history)
        )
        guard = check_question(history[-1].content)
        if guard is not None:
            # The kind only: the question itself can hold customer data.
            logger.info("chat_guard user_id=%d kind=%s", self._user.user_id, guard.kind)
            yield sse("token", {"text": guard.reply})
            chat_id = self._record(
                history, started, [guard.reply], "guardrail", guard_kind=guard.kind
            )
            yield sse(
                "done",
                {
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "duration_ms": 0,
                    "llm_calls": 0,
                    "tool_calls": 0,
                    "chat_id": chat_id,
                },
            )
            return
        messages = self.build_messages(history)
        totals = {"input_tokens": 0, "output_tokens": 0, "duration_ms": 0.0}
        tool_calls = 0
        written: list[str] = []  # the model's reply so far
        answer: list[str] = []  # everything the user was sent, for chat_log
        last_sql: SqlResult | None = None  # the last query that ran
        shown_tables: set[str] = set()  # results already sent, to send each once
        doc_hits: list[DocHit] = []  # every passage search_docs found
        searched = False  # search_docs ran this turn
        fixed_reply = False  # the app wrote the answer, not the model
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
                        answer.append(chunk.text)
                        yield sse("token", {"text": chunk.text})
                    if chunk.done:
                        result = chunk.result
            except LLMError:
                self._record(
                    history,
                    started,
                    answer,
                    "error",
                    last_sql=last_sql,
                    llm_calls=round_no,
                    tool_calls=tool_calls,
                )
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
                outcome = self._tools.run(call, question=history[-1].content)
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
                    last_sql = outcome.sql_result
                    # The model sometimes runs the same query again (or one
                    # with the same rows): the user sees that table once.
                    table = json.dumps(
                        [last_sql.columns, last_sql.rows], default=str, sort_keys=True
                    )
                    if table not in shown_tables:
                        shown_tables.add(table)
                        yield sse("sql_result", answer_data(outcome.sql_result))
                if outcome.doc_hits is not None:
                    searched = True
                    doc_hits.extend(outcome.doc_hits)
                    yield sse(
                        "doc_result",
                        doc_result_data(outcome.doc_query or "", outcome.doc_hits),
                    )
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
                text = f"\n{text}" if result.content else text
                answer.append(text)
                yield sse("token", {"text": text})
                fixed_reply = True
                break

        if searched and not fixed_reply:
            # The answer rules for the documents (Task 5): add the exact
            # "could not find" sentence, the sources, or a note on a citation
            # that matches no passage.
            extra = check_doc_answer("".join(written), doc_hits)
            if extra:
                logger.info("chat_doc_check user_id=%d added", self._user.user_id)
                answer.append(extra)
                yield sse("token", {"text": extra})

        if claims_a_change("".join(written)):
            logger.info("chat_guard user_id=%d kind=claimed_change", self._user.user_id)
            answer.append(CHANGE_CORRECTION)
            yield sse("token", {"text": CHANGE_CORRECTION})
        chat_id = self._record(
            history,
            started,
            answer,
            "ok",
            last_sql=last_sql,
            llm_calls=round_no,
            tool_calls=tool_calls,
        )
        yield sse(
            "done",
            {
                "input_tokens": totals["input_tokens"],
                "output_tokens": totals["output_tokens"],
                "duration_ms": round(totals["duration_ms"]),
                "llm_calls": round_no,
                "tool_calls": tool_calls,
                "chat_id": chat_id,
            },
        )
