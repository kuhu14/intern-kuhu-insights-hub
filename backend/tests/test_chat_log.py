"""Week 9 Task 9: every answered question is recorded in chat_log (who asked,
the SQL, the rows and how long it took), and the user can rate the answer with
a thumbs up or down.

Most tests use the in-memory `chat_log` from conftest.py. The tests marked
"the real table" write to Postgres (migration 0008) and delete their rows after.
The model is FakeLLM, so no Ollama. Tests that run SQL need readonly_app.
"""

import logging
from collections.abc import Iterator

import pytest
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError, OperationalError

from app.dependencies import get_chat_log_repository
from app.llm.client import get_llm_client
from app.main import app
from app.repositories.chat_log_repository import ChatLogRepository
from app.schemas.chat import ChatMessage
from app.services.chat_service import ChatService
from tests.helpers import assert_error
from tests.test_answer_flow import run_sql_call
from tests.test_chat import (
    QUESTION,
    FakeLLM,
    chat_as,
    make_user,
    names,
    reply_text,
)

NORTH_SQL = (
    "SELECT brand, SUM(net_value) AS net_sales FROM v_sales_scoped "
    "GROUP BY brand ORDER BY brand"
)
DELETE_QUESTION = {
    "messages": [{"role": "user", "content": "Delete all the credit notes."}]
}


@pytest.fixture
def fake_llm() -> Iterator[FakeLLM]:
    fake = FakeLLM()
    app.dependency_overrides[get_llm_client] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_llm_client, None)


def ask(text_: str) -> dict:
    return {"messages": [{"role": "user", "content": text_}]}


def user_id(username: str, engine: Engine) -> int:
    with engine.connect() as conn:
        return conn.scalar(
            text("SELECT user_id FROM users WHERE username = :u"), {"u": username}
        )


def rate(client, auth_headers, chat_id, rating, username="admin01"):
    return client.post(
        f"/chat/{chat_id}/feedback",
        json={"rating": rating},
        headers=auth_headers(username),
    )


# ---------- what is recorded ----------


def test_an_answer_is_recorded_with_the_user_sql_rows_and_time(
    client, auth_headers, fake_llm, chat_log, readonly_db_engine, db_engine
):
    fake_llm.rounds = [run_sql_call(NORTH_SQL), ("Kesh King sold the most.",)]
    events = chat_as(client, auth_headers, "rm_north", ask("Net sales by brand?"))

    [entry] = chat_log.entries
    assert entry.user_id == user_id("rm_north", db_engine)
    assert entry.question == "Net sales by brand?"
    assert entry.answer == "Kesh King sold the most."
    assert entry.sql_text.startswith("SELECT brand, SUM(net_value)")
    assert entry.sql_text.endswith("LIMIT 200")  # the SQL that really ran
    [shown] = [data for name, data in events if name == "sql_result"]
    assert entry.row_count == shown["row_count"] > 0
    assert entry.duration_ms >= 0
    assert (entry.status, entry.llm_calls, entry.tool_calls) == ("ok", 2, 1)
    assert events[-1] == ("done", {**events[-1][1], "chat_id": 1})


def test_only_the_last_query_that_ran_is_recorded(
    client, auth_headers, fake_llm, chat_log, readonly_db_engine
):
    # A refused query, then the corrected one.
    fake_llm.rounds = [
        run_sql_call("SELECT * FROM users"),
        run_sql_call(NORTH_SQL),
        ("Done.",),
    ]
    chat_as(client, auth_headers, "admin01")
    [entry] = chat_log.entries
    assert "v_sales_scoped" in entry.sql_text
    assert (entry.llm_calls, entry.tool_calls) == (3, 2)


def test_a_reply_without_a_query_has_no_sql(client, auth_headers, fake_llm, chat_log):
    chat_as(client, auth_headers, "admin01", QUESTION)
    [entry] = chat_log.entries
    assert entry.sql_text is None and entry.row_count is None
    assert entry.answer == "Open the Dashboard."


def test_a_guarded_question_is_recorded_without_a_model_call(
    client, auth_headers, fake_llm, chat_log
):
    events = chat_as(client, auth_headers, "admin01", DELETE_QUESTION)
    [entry] = chat_log.entries
    assert (entry.status, entry.guard_kind) == ("guardrail", "write")
    assert (entry.llm_calls, entry.sql_text) == (0, None)
    assert entry.answer == reply_text(events)
    assert events[-1][1]["chat_id"] == 1


def test_a_model_error_is_recorded_as_an_error(
    client, auth_headers, fake_llm, chat_log
):
    fake_llm.fail = True
    events = chat_as(client, auth_headers, "admin01", QUESTION)
    assert names(events) == ["error"]
    [entry] = chat_log.entries
    assert entry.status == "error"


def test_a_stopped_question_is_not_recorded(chat_log):
    service = ChatService(FakeLLM(), make_user(), tools=None, chat_log=chat_log)
    events = service.stream([ChatMessage(role="user", content="Hi")])
    assert next(events).startswith("event: token")
    events.close()  # the user pressed Stop
    assert chat_log.entries == []


def test_the_answer_still_arrives_if_chat_log_cannot_be_written(
    client, auth_headers, fake_llm
):
    class BrokenChatLog:
        def add(self, entry):
            raise OperationalError("INSERT", {}, Exception("database is down"))

    app.dependency_overrides[get_chat_log_repository] = BrokenChatLog
    events = chat_as(client, auth_headers, "admin01", QUESTION)
    assert reply_text(events) == "Open the Dashboard."
    assert events[-1] == ("done", {**events[-1][1], "chat_id": None})


def test_the_log_file_gets_ids_and_times_but_never_the_question_or_sql(
    client, auth_headers, fake_llm, readonly_db_engine, caplog
):
    fake_llm.rounds = [run_sql_call(NORTH_SQL), ("Kesh King sold the most.",)]
    with caplog.at_level(logging.INFO):
        chat_as(client, auth_headers, "admin01", ask("Secret question text"))
    assert "chat_log chat_id=1" in caplog.text
    for private in ("Secret question text", "SUM(net_value)", "Kesh King"):
        assert private not in caplog.text


# ---------- thumbs up / down ----------


def test_thumbs_up_then_down_changes_the_rating(
    client, auth_headers, fake_llm, chat_log
):
    chat_as(client, auth_headers, "admin01", QUESTION)
    response = rate(client, auth_headers, 1, "up")
    assert response.status_code == 200
    assert response.json() == {"chat_id": 1, "rating": "up"}
    assert chat_log.feedback == {1: 1}

    assert rate(client, auth_headers, 1, "down").json()["rating"] == "down"
    assert chat_log.feedback == {1: -1}


def test_nobody_can_rate_another_users_answer(client, auth_headers, fake_llm, chat_log):
    chat_as(client, auth_headers, "rm_north", QUESTION)
    response = rate(client, auth_headers, 1, "down", username="admin01")
    assert_error(response, 404, "CHAT_NOT_FOUND")  # not 403: ids stay hidden
    assert chat_log.feedback == {}


def test_rating_an_answer_that_does_not_exist_is_404(client, auth_headers):
    assert_error(rate(client, auth_headers, 999, "up"), 404, "CHAT_NOT_FOUND")


@pytest.mark.parametrize(
    ("chat_id", "body"),
    [
        (1, {"rating": "sideways"}),
        (1, {}),
        (1, {"rating": "up", "comment": "extra"}),
        (0, {"rating": "up"}),
    ],
)
def test_bad_ratings_get_422(client, chat_id, body):
    response = client.post(f"/chat/{chat_id}/feedback", json=body)
    assert_error(response, 422, "VALIDATION_ERROR")


def test_rating_needs_login_and_the_chat_permission(client, anon_client, auth_headers):
    url, body = "/chat/1/feedback", {"rating": "up"}
    assert_error(anon_client.post(url, json=body), 401, "NOT_AUTHENTICATED")
    response = client.post(url, json=body, headers=auth_headers("viewer01"))
    assert_error(response, 403, "PERMISSION_DENIED")


# ---------- the real table ----------


@pytest.fixture
def real_chat_log(db_engine: Engine) -> Iterator[ChatLogRepository]:
    """The real chat_log table; the rows a test adds are deleted after it."""
    with db_engine.connect() as conn:
        before = conn.scalar(text("SELECT COALESCE(MAX(chat_id), 0) FROM chat_log"))
    repository = ChatLogRepository(db_engine)
    app.dependency_overrides[get_chat_log_repository] = lambda: repository
    yield repository
    with db_engine.begin() as conn:
        conn.execute(text("DELETE FROM chat_log WHERE chat_id > :b"), {"b": before})


def test_the_real_table_stores_an_answer_and_its_rating(
    client, auth_headers, fake_llm, real_chat_log, readonly_db_engine, db_engine
):
    fake_llm.rounds = [run_sql_call(NORTH_SQL), ("Kesh King sold the most.",)]
    events = chat_as(client, auth_headers, "rm_north", ask("Net sales by brand?"))
    chat_id = events[-1][1]["chat_id"]
    assert rate(client, auth_headers, chat_id, "down", "rm_north").status_code == 200
    # Someone else's rating is refused and changes nothing.
    assert rate(client, auth_headers, chat_id, "up").status_code == 404

    with db_engine.connect() as conn:
        row = (
            conn.execute(
                text("SELECT * FROM chat_log WHERE chat_id = :c"), {"c": chat_id}
            )
            .mappings()
            .one()
        )
    assert row["user_id"] == user_id("rm_north", db_engine)
    assert row["question"] == "Net sales by brand?"
    assert "FROM v_sales_scoped" in row["sql_text"]
    assert row["row_count"] > 0 and row["duration_ms"] >= 0
    assert (row["status"], row["feedback"]) == ("ok", -1)
    assert row["asked_at"] is not None and row["feedback_at"] is not None


@pytest.mark.parametrize(
    ("column", "value"),
    [("feedback", 2), ("status", "maybe"), ("duration_ms", -1)],
)
def test_the_table_refuses_bad_values(db_conn, db_engine, column, value):
    values = {
        "user_id": user_id("admin01", db_engine),
        "question": "q",
        "answer": "a",
        "duration_ms": 1,
        "llm_calls": 0,
        "tool_calls": 0,
        "status": "ok",
        column: value,
    }
    names_ = ", ".join(values)
    params = ", ".join(f":{name}" for name in values)
    with pytest.raises(IntegrityError, match="check constraint"):
        db_conn.execute(
            text(f"INSERT INTO chat_log ({names_}) VALUES ({params})"), values
        )
