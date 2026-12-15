"""Week 9: the run_sql tool runs checked SQL as readonly_app, in the user's scope,
and gives the model up to 2 chances to correct a query.

Needs Postgres with readonly_app set up; skipped if READONLY_APP_PASSWORD is not
set in .env. The chat tests use FakeLLM from test_chat.py, so no Ollama.
"""

import time
from collections.abc import Iterator

import pytest

from app.llm.client import ToolCall, get_llm_client
from app.main import app
from app.repositories.sales_repository import DataScope
from app.services.sql_tool import (
    GIVE_UP_REPLY,
    MAX_ATTEMPTS,
    ROWS_FOR_MODEL,
    SqlRunError,
    SqlTool,
    run_sql,
)
from app.services.sql_validator import MAX_ROWS
from tests.test_chat import FakeLLM, chat_as, names, reply_text, tool_results

Q03 = (
    "SELECT region, SUM(net_value) AS net FROM v_sales_scoped "
    "WHERE invoice_date >= '2025-04-01' AND invoice_date < '2026-04-01' "
    "GROUP BY region ORDER BY net DESC LIMIT 1"
)
BAD_COLUMN = "SELECT regionn FROM v_sales_scoped"


def run_sql_call(sql: str) -> list[ToolCall]:
    return [ToolCall(name="run_sql", arguments={"sql": sql})]


# ---------- running a query ----------


def test_q03_as_admin_is_west(readonly_db_engine):
    result = run_sql(Q03, DataScope(), readonly_db_engine)
    assert result.columns == ["region", "net"]
    # Task 10: LIMIT 1 over groups returns every region, the answer first.
    assert result.rows[0] == ["West", 12445272.73]
    assert [row[0] for row in result.rows] == ["West", "South", "North", "East"]
    assert result.sql == Q03.replace("LIMIT 1", "LIMIT 200")


def test_rm_north_only_gets_north(readonly_db_engine):
    north = DataScope(region="North")
    result = run_sql(
        "SELECT DISTINCT region FROM v_sales_scoped", north, readonly_db_engine
    )
    assert result.rows == [["North"]]
    asks_for_west = "SELECT COUNT(*) FROM v_sales_scoped WHERE region = 'West'"
    assert run_sql(asks_for_west, north, readonly_db_engine).rows == [[0]]


def test_q03_as_rm_north_is_only_north(readonly_db_engine):
    result = run_sql(Q03, DataScope(region="North"), readonly_db_engine)
    assert [row[0] for row in result.rows] == ["North"]


def test_limit_200_is_added_and_reported(readonly_db_engine):
    result = run_sql("SELECT * FROM v_sales_scoped", DataScope(), readonly_db_engine)
    assert result.row_count == MAX_ROWS
    assert result.truncated


def test_percent_and_colon_in_the_sql_are_kept(readonly_db_engine):
    sql = "SELECT 'a:b', COUNT(*) FROM v_sales_scoped WHERE sku_name LIKE 'Zandu Balm%'"
    [[text, count]] = run_sql(sql, DataScope(), readonly_db_engine).rows
    assert text == "a:b" and count > 0


def test_values_are_ready_for_json(readonly_db_engine):
    sql = "SELECT invoice_date, net_value, is_return FROM v_sales_scoped LIMIT 1"
    [[day, value, is_return]] = run_sql(sql, DataScope(), readonly_db_engine).rows
    assert isinstance(day, str) and isinstance(value, float)
    assert isinstance(is_return, bool)


def test_a_slow_query_is_stopped_after_about_5_seconds(readonly_db_engine):
    # Allowed by the validator, but far too slow: 5,418 cubed rows.
    sql = "SELECT COUNT(*) FROM v_sales_scoped a, v_sales_scoped b, v_sales_scoped c"
    started = time.monotonic()
    with pytest.raises(SqlRunError, match="longer than 5 seconds"):
        run_sql(sql, DataScope(), readonly_db_engine)
    assert 4.5 <= time.monotonic() - started < 7


def test_pg_sleep_is_refused_before_it_runs(readonly_db_engine):
    started = time.monotonic()
    with pytest.raises(SqlRunError, match="pg_sleep"):
        run_sql("SELECT pg_sleep(10)", DataScope(), readonly_db_engine)
    assert time.monotonic() - started < 1


def test_a_database_error_is_explained_to_the_model(readonly_db_engine):
    with pytest.raises(SqlRunError, match='column "regionn" does not exist'):
        run_sql(BAD_COLUMN, DataScope(), readonly_db_engine)


# ---------- what the model is told ----------


def test_model_gets_at_most_30_rows_but_the_full_count(readonly_db_engine):
    tool = SqlTool(DataScope(), readonly_db_engine)
    outcome = tool.run({"sql": "SELECT sale_id FROM v_sales_scoped"})
    assert len(outcome.for_model["rows"]) == ROWS_FOR_MODEL
    assert outcome.for_model["row_count"] == MAX_ROWS
    assert "LIMIT 200 was added" in outcome.for_model["note"]
    assert outcome.result.row_count == MAX_ROWS  # the user gets every row


def test_no_rows_is_an_answer_not_an_error(readonly_db_engine):
    tool = SqlTool(DataScope(), readonly_db_engine)
    outcome = tool.run({"sql": "SELECT * FROM v_sales_scoped WHERE qty = 0"})
    assert outcome.for_model["row_count"] == 0
    assert "not an error" in outcome.for_model["note"]
    assert tool.failures == 0


def test_two_corrections_then_the_tool_gives_up(readonly_db_engine):
    tool = SqlTool(DataScope(), readonly_db_engine)
    first, second, third = (tool.run({"sql": BAD_COLUMN}) for _ in range(MAX_ATTEMPTS))
    assert [first.for_model["tries_left"], second.for_model["tries_left"]] == [2, 1]
    assert first.reply is None and second.reply is None
    assert third.for_model["tries_left"] == 0
    assert third.reply == GIVE_UP_REPLY


def test_missing_sql_argument_counts_as_a_failed_try(readonly_db_engine):
    outcome = SqlTool(DataScope(), readonly_db_engine).run({})
    assert "Call run_sql with one argument" in outcome.for_model["error"]


# ---------- in the chat ----------


@pytest.fixture
def fake_llm() -> Iterator[FakeLLM]:
    """The model is FakeLLM; its rounds are set by each test."""
    fake = FakeLLM()
    app.dependency_overrides[get_llm_client] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_llm_client, None)


def test_chat_model_corrects_its_query_and_answers(
    client, auth_headers, fake_llm, readonly_db_engine
):
    fake_llm.rounds = [run_sql_call(BAD_COLUMN), run_sql_call(Q03), ("West leads.",)]
    events = chat_as(client, auth_headers, "admin01")

    first, second = tool_results(fake_llm.calls[-1])
    assert "regionn" in first["error"] and first["tries_left"] == 2
    assert second["rows"][0] == ["West", "1,24,45,272.73"]  # as text, to copy
    assert second["highest"] == "West: 1,24,45,272.73"  # worked out by the app
    assert [data["ok"] for name, data in events if name == "tool"] == [False, True]
    assert reply_text(events) == "West leads."
    assert events[-1][1]["llm_calls"] == 3


def test_chat_gives_up_after_three_failed_queries(
    client, auth_headers, fake_llm, readonly_db_engine
):
    fake_llm.rounds = [run_sql_call("SELECT * FROM users")]
    events = chat_as(client, auth_headers, "admin01")
    assert names(events).count("tool") == MAX_ATTEMPTS
    assert reply_text(events) == GIVE_UP_REPLY
    assert events[-1][1]["llm_calls"] == MAX_ATTEMPTS


def test_chat_run_sql_uses_the_users_scope(
    client, auth_headers, fake_llm, readonly_db_engine
):
    fake_llm.rounds = [run_sql_call(Q03), ("Done.",)]
    chat_as(client, auth_headers, "rm_north")
    [result] = tool_results(fake_llm.calls[-1])
    assert [row[0] for row in result["rows"]] == ["North"]
