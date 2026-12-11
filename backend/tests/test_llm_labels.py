"""Week 8 Task 9: structured output for the notes, with a fake model, no network.

label_note() asks for JSON of the NoteLabels shape, validates the reply with
Pydantic and gives the model one retry (prompts/retry_v1.md) when it is wrong.
The fake model plays back the replies each test gives it.
"""

import json

import pytest

from app.llm.client import LLMError, LLMResult
from llm_lab.notes import Note
from llm_lab.prompt_files import load_prompt
from llm_lab.run_labels import check_reply, label_note, summarise
from llm_lab.schema import LABEL_SCHEMA

NOTE = Note(
    note_id="N001",
    source="field_visit",
    region="North",
    note_text="Navratna Oil 100ml out of stock at 3 outlets in Lucknow.",
)
GOOD = {
    "note_id": "N001",
    "category": "stock_out",
    "sentiment": "negative",
    "urgency": "high",
    "sku_codes": ["EM-1001"],
}


def as_json(**changes) -> str:
    return json.dumps({**GOOD, **changes})


class FakeModel:
    """Stands in for LLMClient.chat: returns `replies` in order, or raises one
    that is an exception. Records the messages and format of every call."""

    def __init__(self, *replies) -> None:
        self.replies = list(replies)
        self.calls: list[dict] = []

    def chat(self, messages, *, purpose="chat", format=None, **kwargs):
        self.calls.append({"messages": list(messages), "format": format})
        answer = self.replies.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return LLMResult(
            content=answer,
            tool_calls=[],
            model="fake",
            input_tokens=300,
            output_tokens=40,
            duration_ms=1000,
            attempts=1,
        )


@pytest.fixture
def prompt():
    return load_prompt("classify_v2")


# ---------- check_reply: is one reply valid? ----------


def test_valid_json_is_accepted():
    labels, problem = check_reply(as_json(), NOTE)
    assert problem == ""
    assert labels.category == "stock_out"


def test_repeated_sku_codes_count_once():
    labels, _ = check_reply(as_json(sku_codes=["EM-1001", "EM-1001"]), NOTE)
    assert labels.sku_codes == ["EM-1001"]


@pytest.mark.parametrize(
    ("raw", "problem_part"),
    [
        ("Sure! Here are the labels: stock_out", "Invalid JSON"),
        ('{"note_id": "N001", "category": "stock_out"', "EOF"),  # cut off
        (as_json(category="shortage"), "category"),  # not an allowed value
        (as_json(urgency="HIGH"), "urgency"),
        (as_json(sku_codes=["EM-9999"]), "sku_codes.0"),  # not a real SKU
        (as_json(confidence=0.9), "confidence"),  # extra field
        (json.dumps({"note_id": "N001"}), "category"),  # fields missing
        (as_json(note_id="N002"), "expected N001"),  # labels for another note
    ],
)
def test_invalid_replies_are_rejected_with_the_reason(raw, problem_part):
    labels, problem = check_reply(raw, NOTE)
    assert labels is None
    assert problem_part in problem


# ---------- label_note: the call, the retry, the record ----------


def test_good_first_reply_needs_one_call(prompt):
    model = FakeModel(as_json())
    record = label_note(model, prompt, NOTE)

    assert record["ok"] is True
    assert record["retried"] is False
    assert record["llm_calls"] == 1
    assert record["labels"] == GOOD
    # Structured output: the JSON schema goes to the model as `format`.
    assert model.calls[0]["format"] == LABEL_SCHEMA
    assert NOTE.note_text in model.calls[0]["messages"][-1]["content"]


def test_one_retry_fixes_a_bad_reply(prompt):
    bad = as_json(category="shortage")
    model = FakeModel(bad, as_json())
    record = label_note(model, prompt, NOTE)

    assert record["ok"] is True
    assert record["retried"] is True
    assert record["llm_calls"] == 2
    assert (record["input_tokens"], record["output_tokens"]) == (600, 80)
    # The retry shows the model its own reply and what was wrong with it.
    retry_messages = model.calls[1]["messages"]
    assert retry_messages[-2] == {"role": "assistant", "content": bad}
    assert "category" in retry_messages[-1]["content"]
    assert "Reply again with only the corrected JSON" in retry_messages[-1]["content"]


def test_two_bad_replies_are_recorded_as_failed_not_raised(prompt):
    model = FakeModel("not json", as_json(urgency="urgent"))
    record = label_note(model, prompt, NOTE)

    assert record["ok"] is False
    assert record["labels"] is None
    assert record["llm_calls"] == 2  # only one retry, never a third call
    assert len(record["validation_errors"]) == 2
    assert record["error"].startswith("invalid: urgency")


def test_model_down_is_recorded_without_a_retry(prompt):
    model = FakeModel(LLMError("Ollama is not running"))
    record = label_note(model, prompt, NOTE)

    assert record["ok"] is False
    assert record["error"].startswith("llm_error:")
    assert len(model.calls) == 1


def test_summary_counts_failures_and_retries(prompt):
    records = [
        label_note(FakeModel(as_json()), prompt, NOTE),
        label_note(FakeModel("bad", as_json()), prompt, NOTE),
        label_note(FakeModel("bad", "bad"), prompt, NOTE),
    ]
    summary = summarise(records, "classify_v2", "fake", wall_seconds=5)

    assert (summary["ok"], summary["failed"]) == (2, 1)
    assert (summary["retried"], summary["fixed_by_retry"]) == (2, 1)
    assert summary["llm_calls"] == 5
    assert summary["failed_note_ids"] == ["N001"]
