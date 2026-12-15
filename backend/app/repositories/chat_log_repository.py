"""Writes the chat_log table (migration 0008): one row per question, and the
user's thumbs up or down on it.

Like users, chat_log is always in Postgres, whichever sales repository runs.
It is written with the app's own login, never readonly_app.
"""

from dataclasses import dataclass
from typing import Literal

from sqlalchemy import Engine, func, insert, update

from app.db.models import ChatLog

ChatStatus = Literal["ok", "guardrail", "error"]


@dataclass(frozen=True)
class ChatLogEntry:
    """What is recorded about one answered question."""

    user_id: int
    question: str
    answer: str
    sql_text: str | None  # the last query that ran, or None
    row_count: int | None
    duration_ms: int
    llm_calls: int
    tool_calls: int
    status: ChatStatus
    guard_kind: str | None = None


class ChatLogRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def add(self, entry: ChatLogEntry) -> int:
        """Store one question and its answer; returns the new chat_id."""
        with self._engine.begin() as conn:
            return conn.execute(
                insert(ChatLog).values(**entry.__dict__).returning(ChatLog.chat_id)
            ).scalar_one()

    def set_feedback(self, chat_id: int, user_id: int, feedback: int) -> bool:
        """Rate one answer: 1 up, -1 down. Asking again changes the rating.

        Only the user who asked can rate it; False if there is no such answer
        for this user.
        """
        with self._engine.begin() as conn:
            result = conn.execute(
                update(ChatLog)
                .where(ChatLog.chat_id == chat_id, ChatLog.user_id == user_id)
                .values(feedback=feedback, feedback_at=func.now())
            )
        return result.rowcount == 1
