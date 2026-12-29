"""Week 8 Task 9: LLMClient (app/llm/client.py) with a fake Ollama, no network.

The fake stands in for ollama.Client and answers with real ollama ChatResponse
objects, so these tests check the same fields the real model fills in.
"""

import logging
from collections.abc import Iterator

import httpx
import ollama
import pytest
from ollama import ChatResponse, Message

from app.config import settings
from app.llm.client import CHAT_CONTEXT_TOKENS, LLMClient, LLMError, ToolCall

SECRET_PROMPT = "Customer Ramesh Traders owes 4,20,000"


def reply(
    content: str = "",
    tool_calls: list[tuple[str, dict]] | None = None,
    done: bool = True,
) -> ChatResponse:
    calls = [
        Message.ToolCall(function=Message.ToolCall.Function(name=n, arguments=a))
        for n, a in tool_calls or []
    ]
    return ChatResponse(
        model="fake",
        done=done,
        prompt_eval_count=50 if done else None,
        eval_count=7 if done else None,
        message=Message(role="assistant", content=content, tool_calls=calls or None),
    )


class FakeOllama:
    """Plays back `answers` in order: a ChatResponse, a list of them (a
    stream), or an exception to raise. Records every call's arguments."""

    def __init__(self, *answers) -> None:
        self.answers = list(answers)
        self.calls: list[dict] = []
        self.stream_closed = False

    def chat(self, **kwargs):
        self.calls.append(kwargs)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        if isinstance(answer, list):
            return self._stream(answer)
        return answer

    def _stream(self, parts) -> Iterator[ChatResponse]:
        try:
            for part in parts:
                if isinstance(part, Exception):
                    raise part
                yield part
        finally:
            self.stream_closed = True


def make_client(fake: FakeOllama, retries: int = 2) -> LLMClient:
    cfg = settings.model_copy(
        update={"llm_max_retries": retries, "llm_retry_backoff_seconds": 0}
    )
    return LLMClient(cfg, raw=fake)


QUESTION = [{"role": "user", "content": SECRET_PROMPT}]


# ---------- chat() ----------


def test_chat_returns_text_tokens_and_tool_calls():
    fake = FakeOllama(reply("Hi", tool_calls=[("get_total_sales", {"region": "West"})]))
    result = make_client(fake).chat(QUESTION)

    assert result.content == "Hi"
    assert result.tool_calls == [ToolCall("get_total_sales", {"region": "West"})]
    assert (result.input_tokens, result.output_tokens, result.attempts) == (50, 7, 1)


def test_labelling_uses_the_label_model_temperature_0_and_the_schema():
    fake = FakeOllama(reply("{}"))
    schema = {"type": "object"}
    make_client(fake).chat(QUESTION, purpose="label", format=schema)

    sent = fake.calls[0]
    assert sent["model"] == settings.llm_model_label
    assert sent["options"]["temperature"] == 0
    assert sent["format"] == schema


def test_chat_has_room_for_the_prompt_rows_and_an_explained_answer():
    """Week 9: the chat context is larger than Ollama's 4096; labelling keeps it."""
    fake = FakeOllama(reply("{}"), [reply("", done=True)], reply("{}"))
    client = make_client(fake)
    client.chat(QUESTION, purpose="chat")
    list(client.stream_chat(QUESTION))
    client.chat(QUESTION, purpose="label")

    chat, stream, label = (call["options"] for call in fake.calls)
    assert chat["num_ctx"] == stream["num_ctx"] == CHAT_CONTEXT_TOKENS == 6144
    assert "num_ctx" not in label


@pytest.mark.parametrize(
    "failure",
    [
        ConnectionError("Ollama is not running"),
        httpx.ReadTimeout("too slow"),
        ollama.ResponseError("busy", 503),
    ],
)
def test_chat_retries_a_passing_failure(failure):
    fake = FakeOllama(failure, reply("ok"))
    result = make_client(fake).chat(QUESTION)
    assert result.content == "ok"
    assert result.attempts == 2


def test_chat_does_not_retry_a_missing_model():
    fake = FakeOllama(ollama.ResponseError("model not found", 404), reply("never"))
    with pytest.raises(LLMError):
        make_client(fake).chat(QUESTION)
    assert len(fake.calls) == 1


def test_chat_gives_up_after_the_retries():
    fake = FakeOllama(*[ConnectionError("down")] * 3)
    with pytest.raises(LLMError):
        make_client(fake, retries=2).chat(QUESTION)
    assert len(fake.calls) == 3  # the first try plus 2 retries


def test_logs_numbers_but_never_the_prompt_or_reply(caplog):
    caplog.set_level(logging.INFO, logger="app.llm.client")
    make_client(FakeOllama(reply("Ramesh owes a lot"))).chat(QUESTION)

    logged = caplog.text
    assert "input_tokens=50" in logged
    assert "output_tokens=7" in logged
    assert "Ramesh" not in logged


def test_the_model_is_kept_in_memory():
    fake = FakeOllama(reply("Hi"), [reply("Hi")])
    client = make_client(fake)
    client.chat(QUESTION)
    list(client.stream_chat(QUESTION))
    assert [c["keep_alive"] for c in fake.calls] == [settings.llm_keep_alive] * 2


# ---------- stream_chat() ----------


def test_stream_yields_pieces_then_the_result():
    fake = FakeOllama(
        [reply("The ", done=False), reply("total", done=False), reply("", done=True)]
    )
    chunks = list(make_client(fake).stream_chat(QUESTION))

    assert [c.text for c in chunks] == ["The ", "total", ""]
    assert chunks[-1].done
    assert chunks[-1].result.content == "The total"
    assert chunks[-1].result.output_tokens == 7


def test_stream_collects_tool_calls():
    fake = FakeOllama(
        [
            reply(tool_calls=[("get_total_sales", {"region": "West"})], done=False),
            reply("", done=True),
        ]
    )
    chunks = list(make_client(fake).stream_chat(QUESTION))
    assert chunks[-1].result.tool_calls == [
        ToolCall("get_total_sales", {"region": "West"})
    ]


def test_stream_retries_before_any_text():
    fake = FakeOllama(ConnectionError("down"), [reply("Hi", done=True)])
    chunks = list(make_client(fake).stream_chat(QUESTION))
    assert chunks[-1].result.attempts == 2


def test_stream_does_not_retry_after_text_was_sent():
    """A retry would show the user the start of the reply twice."""
    fake = FakeOllama(
        [reply("The ", done=False), ollama.ResponseError("crashed", -1)],
        [reply("never sent", done=True)],
    )
    stream = make_client(fake).stream_chat(QUESTION)
    assert next(stream).text == "The "
    with pytest.raises(LLMError):
        next(stream)
    assert len(fake.calls) == 1


def test_closing_the_stream_stops_the_model(caplog):
    """The user pressed Stop: the model's stream is closed and logged as stopped."""
    caplog.set_level(logging.INFO, logger="app.llm.client")
    fake = FakeOllama([reply("The ", done=False), reply("rest", done=False)])
    stream = make_client(fake).stream_chat(QUESTION)
    next(stream)
    stream.close()

    assert fake.stream_closed
    assert "status=stopped" in caplog.text
