"""The only place in the app that talks to the language model.

Everything else (the llm_lab scripts, the /chat endpoint) calls LLMClient, never
the ollama package directly, so the model can change through settings alone:

    OLLAMA_URL       where Ollama runs (default http://localhost:11434)
    LLM_MODEL_LABEL  model for bulk labelling (the 40 notes)
    LLM_MODEL_CHAT   model for /chat
    LLM_KEEP_ALIVE   how long the model stays in memory after a call

Each call logs one line with the model, input tokens, output tokens and response
time. Prompts and replies are never logged: they can hold customer data.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Literal

import httpx
import ollama

from app.config import Settings, settings

logger = logging.getLogger(__name__)

Purpose = Literal["label", "chat"]
Message = Mapping[str, Any]

# Temperature 0: the same question gets the same answer every run. For chat
# that matters since Week 9: the model writes SQL, and at 0.2 it sometimes
# dropped the GROUP BY from a query it had written right before.
# num_ctx: how many tokens the model can hold at once (Ollama's default is
# 4096). The chat sends a 3,000-token prompt, the query's rows and, since
# prompt v8, a longer explained answer; 6144 keeps all of it in view. It costs
# about 0.25 GB more memory than 4096.
CHAT_CONTEXT_TOKENS = 6144
DEFAULT_OPTIONS: dict[Purpose, dict[str, Any]] = {
    "label": {"temperature": 0},
    "chat": {"temperature": 0, "num_ctx": CHAT_CONTEXT_TOKENS},
}


class LLMError(Exception):
    """The model could not answer, after all retries."""


@dataclass(frozen=True)
class ToolCall:
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class LLMResult:
    """One finished model call, with the numbers the report needs."""

    content: str
    tool_calls: list[ToolCall]
    model: str
    input_tokens: int
    output_tokens: int
    duration_ms: float
    attempts: int


@dataclass(frozen=True)
class StreamChunk:
    """A piece of a streamed reply. The last chunk has done=True and the result."""

    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)
    done: bool = False
    result: LLMResult | None = None


def _is_retryable(exc: Exception) -> bool:
    # Retry when Ollama is not reachable, too slow, busy or failing inside.
    # Do not retry 4xx errors such as 404 "model not found": they will not fix
    # themselves.
    if isinstance(exc, ConnectionError | httpx.TransportError):
        return True
    if isinstance(exc, ollama.ResponseError):
        code = exc.status_code  # -1 means an error inside a streamed reply
        return code == -1 or code == 429 or code >= 500
    return False


def _tool_calls(message: Any) -> list[ToolCall]:
    calls = getattr(message, "tool_calls", None) or []
    return [
        ToolCall(name=c.function.name, arguments=dict(c.function.arguments or {}))
        for c in calls
    ]


class LLMClient:
    def __init__(self, cfg: Settings = settings, raw: Any | None = None) -> None:
        self._cfg = cfg
        # `raw` lets tests pass a fake in place of the real ollama.Client.
        self._raw = raw or ollama.Client(
            host=cfg.ollama_url,
            timeout=httpx.Timeout(
                cfg.llm_timeout_seconds, connect=cfg.llm_connect_timeout_seconds
            ),
        )

    def model_for(self, purpose: Purpose) -> str:
        if purpose == "label":
            return self._cfg.llm_model_label
        return self._cfg.llm_model_chat

    def _options(self, purpose: Purpose, options: Mapping[str, Any] | None) -> dict:
        return {**DEFAULT_OPTIONS[purpose], **(options or {})}

    def _wait_before_retry(self, attempt: int) -> None:
        time.sleep(self._cfg.llm_retry_backoff_seconds * 2 ** (attempt - 1))

    def _log(
        self,
        *,
        purpose: Purpose,
        model: str,
        status: str,
        attempts: int,
        started: float,
        input_tokens: int = 0,
        output_tokens: int = 0,
        error: str = "",
    ) -> float:
        duration_ms = (time.perf_counter() - started) * 1000
        logger.info(
            "llm_call purpose=%s model=%s status=%s input_tokens=%d "
            "output_tokens=%d duration_ms=%.0f attempts=%d%s",
            purpose,
            model,
            status,
            input_tokens,
            output_tokens,
            duration_ms,
            attempts,
            f" error={error}" if error else "",
        )
        return duration_ms

    def chat(
        self,
        messages: Sequence[Message],
        *,
        purpose: Purpose = "chat",
        format: Mapping[str, Any] | Literal["json"] | None = None,
        tools: Sequence[Mapping[str, Any]] | None = None,
        options: Mapping[str, Any] | None = None,
    ) -> LLMResult:
        """Send the messages and wait for the full reply.

        format: a JSON schema (dict) for structured output, or "json".
        tools:  tool definitions the model may ask to call.
        """
        model = self.model_for(purpose)
        started = time.perf_counter()
        max_attempts = self._cfg.llm_max_retries + 1
        for attempt in range(1, max_attempts + 1):
            try:
                resp = self._raw.chat(
                    model=model,
                    messages=list(messages),
                    format=format,
                    tools=list(tools) if tools else None,
                    options=self._options(purpose, options),
                    keep_alive=self._cfg.llm_keep_alive,
                )
            except Exception as exc:
                if _is_retryable(exc) and attempt < max_attempts:
                    logger.warning(
                        "llm_retry purpose=%s model=%s attempt=%d error=%s",
                        purpose,
                        model,
                        attempt,
                        type(exc).__name__,
                    )
                    self._wait_before_retry(attempt)
                    continue
                self._log(
                    purpose=purpose,
                    model=model,
                    status="error",
                    attempts=attempt,
                    started=started,
                    error=type(exc).__name__,
                )
                raise LLMError(f"{model} failed: {exc}") from exc

            input_tokens = resp.prompt_eval_count or 0
            output_tokens = resp.eval_count or 0
            duration_ms = self._log(
                purpose=purpose,
                model=model,
                status="ok",
                attempts=attempt,
                started=started,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
            )
            return LLMResult(
                content=resp.message.content or "",
                tool_calls=_tool_calls(resp.message),
                model=model,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                duration_ms=duration_ms,
                attempts=attempt,
            )
        raise AssertionError("unreachable")  # pragma: no cover

    def stream_chat(
        self,
        messages: Sequence[Message],
        *,
        purpose: Purpose = "chat",
        tools: Sequence[Mapping[str, Any]] | None = None,
        options: Mapping[str, Any] | None = None,
    ) -> Iterator[StreamChunk]:
        """Yield the reply piece by piece as the model writes it.

        A failure before the first piece is retried like chat(). After text has
        reached the caller it is not retried (the user would see it twice).
        """
        model = self.model_for(purpose)
        started = time.perf_counter()
        max_attempts = self._cfg.llm_max_retries + 1
        for attempt in range(1, max_attempts + 1):
            sent_anything = False
            parts: list[str] = []
            calls: list[ToolCall] = []
            try:
                stream = self._raw.chat(
                    model=model,
                    messages=list(messages),
                    tools=list(tools) if tools else None,
                    options=self._options(purpose, options),
                    keep_alive=self._cfg.llm_keep_alive,
                    stream=True,
                )
                for part in stream:
                    text = part.message.content or ""
                    new_calls = _tool_calls(part.message)
                    calls.extend(new_calls)
                    if part.done:
                        parts.append(text)
                        input_tokens = part.prompt_eval_count or 0
                        output_tokens = part.eval_count or 0
                        duration_ms = self._log(
                            purpose=purpose,
                            model=model,
                            status="ok",
                            attempts=attempt,
                            started=started,
                            input_tokens=input_tokens,
                            output_tokens=output_tokens,
                        )
                        yield StreamChunk(
                            text=text,
                            tool_calls=new_calls,
                            done=True,
                            result=LLMResult(
                                content="".join(parts),
                                tool_calls=calls,
                                model=model,
                                input_tokens=input_tokens,
                                output_tokens=output_tokens,
                                duration_ms=duration_ms,
                                attempts=attempt,
                            ),
                        )
                        return
                    if text or new_calls:
                        parts.append(text)
                        sent_anything = True
                        yield StreamChunk(text=text, tool_calls=new_calls)
                raise LLMError(f"{model} stream ended without a final message")
            except GeneratorExit:
                # The caller stopped reading (the user pressed Stop).
                self._log(
                    purpose=purpose,
                    model=model,
                    status="stopped",
                    attempts=attempt,
                    started=started,
                )
                raise
            except Exception as exc:
                if not sent_anything and _is_retryable(exc) and attempt < max_attempts:
                    logger.warning(
                        "llm_retry purpose=%s model=%s attempt=%d error=%s",
                        purpose,
                        model,
                        attempt,
                        type(exc).__name__,
                    )
                    self._wait_before_retry(attempt)
                    continue
                self._log(
                    purpose=purpose,
                    model=model,
                    status="error",
                    attempts=attempt,
                    started=started,
                    error=type(exc).__name__,
                )
                if isinstance(exc, LLMError):
                    raise
                raise LLMError(f"{model} failed: {exc}") from exc


@lru_cache
def get_llm_client() -> LLMClient:
    """One shared client for the app. Tests override this dependency."""
    return LLMClient()
