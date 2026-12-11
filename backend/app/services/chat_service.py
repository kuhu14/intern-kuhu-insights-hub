"""The /chat conversation: builds the messages and turns the model's streamed
reply into Server-Sent Events (SSE).

Events, each `event: <name>` plus one line of JSON `data`:

    token  {"text": "..."}                     a piece of the reply, in order
    done   {"input_tokens": .., "output_tokens": .., "duration_ms": ..}
    error  {"code": "LLM_UNAVAILABLE", "message": "..."}

Every stream ends with exactly one done or error event, unless the user stops it.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Iterator, Sequence
from typing import Any

from app.llm.client import LLMClient, LLMError
from app.llm.prompt_files import load_system_prompt
from app.repositories.user_repository import UserRecord
from app.schemas.chat import ChatMessage

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = "chat_system_v1"


def sse(event: str, data: dict[str, Any]) -> str:
    """One SSE event. JSON keeps newlines in the text from breaking the format."""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def describe_scope(user: UserRecord) -> str:
    region = f"{user.region_scope} region only" if user.region_scope else "all regions"
    brand = f"{user.brand_scope} brand only" if user.brand_scope else "all brands"
    return f"{region}, {brand}"


class ChatService:
    def __init__(self, llm: LLMClient, user: UserRecord) -> None:
        self._llm = llm
        self._user = user

    def build_messages(self, history: Sequence[ChatMessage]) -> list[dict[str, str]]:
        system = load_system_prompt(
            SYSTEM_PROMPT,
            full_name=self._user.full_name,
            role=self._user.role,
            scope=describe_scope(self._user),
        )
        return [
            {"role": "system", "content": system},
            *({"role": m.role, "content": m.content} for m in history),
        ]

    def stream(self, history: Sequence[ChatMessage]) -> Iterator[str]:
        """Yield SSE events for the reply. Closing this generator (the user
        pressed Stop) closes the model stream too, so the model stops writing."""
        # Counts only: the messages themselves can hold customer data.
        logger.info(
            "chat_request user_id=%d messages=%d", self._user.user_id, len(history)
        )
        chunks = self._llm.stream_chat(self.build_messages(history), purpose="chat")
        try:
            for chunk in chunks:
                if chunk.text:
                    yield sse("token", {"text": chunk.text})
                if chunk.done and chunk.result is not None:
                    yield sse(
                        "done",
                        {
                            "input_tokens": chunk.result.input_tokens,
                            "output_tokens": chunk.result.output_tokens,
                            "duration_ms": round(chunk.result.duration_ms),
                        },
                    )
        except LLMError:
            yield sse(
                "error",
                {
                    "code": "LLM_UNAVAILABLE",
                    "message": "The assistant is not available right now. "
                    "Please try again in a minute.",
                },
            )
        finally:
            chunks.close()
