"""Week 9 Task 5: the answer flow. Question, then SQL, then the rows, then a
short explanation; the UI gets the SQL, the table and (for two columns over
time or categories) a chart in a sql_result event.

The model is FakeLLM, so no Ollama. Tests that run SQL need readonly_app.
"""

from collections.abc import Iterator

import pytest

from app.llm.client import ToolCall, get_llm_client
from app.llm.prompt_files import load_schema_notes
from app.main import app
from app.services.sql_tool import (
    SqlResult,
    SqlTool,
    chart_for,
    highest_and_lowest,
    text_for_model,
)
from tests.test_chat import FakeLLM, chat_as, names, tool_results

Q06 = (
    "SELECT to_char(invoice_date, 'YYYY-MM') AS month, SUM(net_value) AS net_sales "
    "FROM v_sales_scoped WHERE brand = 'Kesh King' AND invoice_date >= '2026-04-01' "
    "GROUP BY 1 ORDER BY 1"
)


def result(columns, rows) -> SqlResult:
    return SqlResult(
        sql="SELECT ...", columns=columns, rows=rows, duration_ms=1, limit_added=False
    )


@pytest.fixture
def fake_llm() -> Iterator[FakeLLM]:
    fake = FakeLLM()
    app.dependency_overrides[get_llm_client] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_llm_client, None)


# ---------- the prompt ----------


def test_schema_notes_send_only_part_1():
    notes = load_schema_notes()
    assert notes.startswith("Database: PostgreSQL.")
    assert "### Columns of v_sales_scoped" in notes
    assert "Part 2" not in notes and "distributor_id" not in notes


def test_system_prompt_has_the_schema_first_and_the_user_last(
    client, auth_headers, fake_llm
):
    chat_as(client, auth_headers, "rm_north")
    system = fake_llm.calls[0][0]["content"]
    # Same for everyone first (Ollama reuses it), the user's own line last.
    assert system.index("### Columns of v_sales_scoped") < system.index(
        "You are talking to"
    )
    assert system.rstrip().endswith("Their data access: North region only, all brands.")
    # Week 10: and search_docs, for the policy and product documents.
    names = [t["function"]["name"] for t in fake_llm.tools_sent[0]]
    assert names == ["run_sql", "search_docs"]


# ---------- the chart ----------


@pytest.mark.parametrize(
    ("columns", "rows", "kind"),
    [
        (["month", "net_sales"], [["2026-04", 1.5], ["2026-05", 2.5]], "line"),
        (["period", "net_sales"], [["Apr 2026", 1.5], ["May 2026", 2.5]], "line"),
        (["fy_year", "units"], [[2025, 10], [2026, 12]], "line"),
        (["region", "net_sales"], [["West", 3.0], ["North", 2.0]], "bar"),
        (["brand", "returns_pct"], [["Zandu", -1.2], ["He", 0.4]], "bar"),
    ],
)
def test_two_columns_over_time_or_categories_get_a_chart(columns, rows, kind):
    assert chart_for(result(columns, rows)) == {
        "kind": kind,
        "x": columns[0],
        "y": columns[1],
    }


@pytest.mark.parametrize(
    ("columns", "rows"),
    [
        (["net_sales"], [[1.0], [2.0]]),  # one column
        (["region", "net", "units"], [["W", 1.0, 2], ["N", 2.0, 3]]),  # three
        (["region", "net_sales"], [["West", 3.0]]),  # one row: say it, no chart
        (["region", "top_brand"], [["West", "Zandu"], ["North", "He"]]),  # no numbers
        (["region", "net_sales"], [["West", 3.0], [None, 2.0]]),  # missing label
        (["sku_name", "net"], [[f"SKU {i}", float(i)] for i in range(30)]),  # too many
        (["region", "net_sales"], []),  # no rows
    ],
)
def test_other_results_get_no_chart(columns, rows):
    assert chart_for(result(columns, rows)) is None


@pytest.mark.parametrize(
    ("value", "text"),
    [
        (464383.64, "4,64,383.64"),
        (476806.5, "4,76,806.50"),
        (12445272.73, "1,24,45,272.73"),
        (-188502.86, "-1,88,502.86"),
        (12.5, "12.50"),
        (12345, "12,345"),
        (999, "999"),
        (-1500, "-1,500"),
        (True, True),
        ("West", "West"),
    ],
)
def test_numbers_are_given_to_the_model_as_text_to_copy(value, text):
    # Indian digit grouping, like the dashboard and the result table.
    assert text_for_model(value) == text


# ---------- the stream ----------


def run_sql_call(sql: str) -> list[ToolCall]:
    return [ToolCall(name="run_sql", arguments={"sql": sql})]


def test_answer_streams_sql_then_rows_then_the_explanation(
    client, auth_headers, fake_llm, readonly_db_engine
):
    fake_llm.rounds = [run_sql_call(Q06), ("Sales peaked in June 2026.",)]
    events = chat_as(client, auth_headers, "admin01")

    assert names(events) == ["tool", "sql_result", "token", "done"]
    data = events[1][1]
    assert data["sql"].startswith("SELECT TO_CHAR(invoice_date, 'YYYY-MM') AS month")
    assert data["columns"] == ["month", "net_sales"]
    assert data["row_count"] == 6 and len(data["rows"]) == 6
    assert data["rows"][0] == ["2026-04", 464383.64]  # numbers for the table
    assert data["chart"] == {"kind": "line", "x": "month", "y": "net_sales"}
    assert data["truncated"] is False

    [given] = tool_results(fake_llm.calls[1])
    assert given["rows"][0] == ["2026-04", "4,64,383.64"]  # text for the model


def test_the_result_says_in_plain_english_how_it_was_worked_out(
    client, auth_headers, fake_llm, readonly_db_engine
):
    fake_llm.rounds = [run_sql_call(Q06), ("Sales peaked in June 2026.",)]
    events = chat_as(client, auth_headers, "admin01")
    [data] = [data for name, data in events if name == "sql_result"]
    assert data["explanation"][:3] == [
        "Calculates net sales for each month.",
        "Only counts sales where the brand is Kesh King and the invoice date is "
        "on or after 1 April 2026.",
        "Sorted in date order.",
    ]


def test_the_same_table_is_shown_once_when_the_query_runs_twice(
    client, auth_headers, fake_llm, readonly_db_engine
):
    # The model runs Q06, then runs it again (in two tool calls of one turn
    # and in a later round): the user sees one table, not three.
    fake_llm.rounds = [
        [*run_sql_call(Q06), *run_sql_call(Q06)],
        run_sql_call(Q06),
        ("Sales peaked in June 2026.",),
    ]
    events = chat_as(client, auth_headers, "admin01")
    assert names(events).count("tool") == 3
    assert names(events).count("sql_result") == 1


def test_different_tables_in_one_answer_are_all_shown(
    client, auth_headers, fake_llm, readonly_db_engine
):
    total = "SELECT ROUND(SUM(net_value), 2) AS net_sales FROM v_sales_scoped"
    fake_llm.rounds = [
        [*run_sql_call(Q06), *run_sql_call(total)],
        ("Done.",),
    ]
    events = chat_as(client, auth_headers, "admin01")
    assert names(events).count("sql_result") == 2


def test_a_failed_query_shows_no_table(
    client, auth_headers, fake_llm, readonly_db_engine
):
    fake_llm.rounds = [run_sql_call("SELECT * FROM users"), ("Sorry.",)]
    events = chat_as(client, auth_headers, "admin01")
    assert "sql_result" not in names(events)


def test_an_empty_result_is_shown_as_an_empty_table(
    client, auth_headers, fake_llm, readonly_db_engine
):
    empty = "SELECT distributor_name FROM v_sales_scoped WHERE qty = 0"
    fake_llm.rounds = [run_sql_call(empty), ("None.",)]
    events = chat_as(client, auth_headers, "admin01")
    [data] = [data for name, data in events if name == "sql_result"]
    assert data["row_count"] == 0 and data["chart"] is None


# ---------- highest and lowest, worked out by the app ----------

KESH_KING_MONTHS = [
    ["2026-04", 464383.64],
    ["2026-05", 539280.42],
    ["2026-06", 671004.15],
    ["2026-07", 485473.08],
    ["2026-08", 454757.04],
    ["2026-09", 476806.5],
]


def test_the_app_names_the_highest_and_lowest_row():
    # llama3.1:8b, asked to explain these six months, called July the lowest.
    assert highest_and_lowest(result(["month", "net_sales"], KESH_KING_MONTHS)) == {
        "highest": "2026-06: 6,71,004.15",
        "lowest": "2026-08: 4,54,757.04",
    }


@pytest.mark.parametrize(
    ("columns", "rows"),
    [
        (["region", "net_sales"], [["West", 3.0], ["North", 2.0]]),  # 2 rows
        (["net_sales"], [[1.0], [2.0], [3.0]]),  # one column
        (["region", "brand", "net_sales"], [["W", "Z", 1.0]] * 3),  # three
        (["fy", "units"], [[2024, 1], [2025, 2], [2026, 3]]),  # number labels
    ],
)
def test_no_highest_and_lowest_where_it_would_not_help(columns, rows):
    assert highest_and_lowest(result(columns, rows)) is None


def test_the_model_gets_the_highest_and_lowest_with_the_rows():
    for_model = SqlTool._for_model(result(["month", "net_sales"], KESH_KING_MONTHS))
    assert for_model["lowest"] == "2026-08: 4,54,757.04"
    assert for_model["highest"] == "2026-06: 6,71,004.15"
