"""Week 10 Task 7: the grading in scripts/eval_rag.py. A wrong grade would make
the evaluation report wrong, so the rules are tested here with made-up answers
(no model, no database, no embeddings).
"""

import pytest

from scripts.eval_rag import (
    Answer,
    Row,
    agreement,
    answer_from,
    citations_in,
    grade_answer,
    grade_citations,
    grade_retrieval,
    grade_tools,
    has_fact,
    invented_figures,
    judge_messages,
    load_questions,
    number_key,
    parse_verdict,
    summarize,
)

QUESTIONS = {q.qid: q for q in load_questions()}

CREDIT = {
    "chunk_id": 6,
    "document": "distributor_trade_policy",
    "heading": "Credit terms",
    "text": "General Trade and Chemist distributors receive 30 days of credit. "
    "If any invoice is more than 45 days overdue, the account is placed on "
    "credit hold. While on credit hold the DMS blocks all new orders.",
}
ORDER = {
    "chunk_id": 5,
    "document": "distributor_trade_policy",
    "heading": "Order placement",
    "text": "The minimum order value is Rs 50,000 per order, before tax.",
}
DAMAGE = {
    "chunk_id": 17,
    "document": "returns_and_claims_policy",
    "heading": "Damage in transit",
    "text": "Goods damaged in transit must be reported within 7 calendar days "
    "of delivery.",
}
R21_REPLY = (
    "The account is on credit hold because an invoice is more than 45 days "
    "overdue [distributor_trade_policy, Credit terms]. Also, Rs 40,000 is "
    "below the minimum order value of Rs 50,000 "
    "[distributor_trade_policy, Order placement]."
)


def answer(reply: str, passages=(CREDIT, ORDER), **extra) -> Answer:
    return Answer(reply=reply, passages=list(passages), **extra)


def test_all_26_questions_and_5_mixed_are_read():
    kinds = [q.kind for q in QUESTIONS.values()]
    assert len(QUESTIONS) == 31
    assert kinds.count("factual") == 20
    assert kinds.count("multi_hop") == 3
    assert kinds.count("not_in_docs") == 3
    assert kinds.count("mixed") == 5
    assert QUESTIONS["M01"].expected_tools == {"run_sql", "search_docs"}
    assert QUESTIONS["M04"].expected_tools == {"search_docs"}


def test_a_heading_of_several_documents_gets_the_right_one():
    r23 = {s.heading: s.document for s in QUESTIONS["R23"].sources}
    assert r23 == {
        "General rules": "scheme_calendar_fy2026_27",
        "Festive scheme (October to November 2026)": "scheme_calendar_fy2026_27",
        "Credit terms": "distributor_trade_policy",
    }


def test_indian_and_plain_grouping_are_the_same_number():
    assert number_key("1,50,000") == number_key("150000") == "150000"
    assert number_key("1,24,45,272.73") == number_key("12,445,272.73")
    assert number_key("13146.0") == "13146"


@pytest.mark.parametrize(
    ("fact", "text", "found"),
    [
        ("Rs 50,000", "The minimum is Rs 50000 per order.", True),
        ("six months", "electronic payment only for 6 months", True),
        ("1%", "a cash discount of 1 percent", True),
        ("credit hold over 45 days overdue", R21_REPLY, True),
        ("Rs 50,000 minimum", R21_REPLY, True),
        ("Rs 50,000 minimum", "The account is on credit hold.", False),
        (
            "credit hold blocks orders",
            "The DMS blocked all new orders on hold for credit.",
            True,
        ),
        ("no scheme benefit", "They are not eligible for scheme benefits.", True),
        ("no scheme benefit", "They get the scheme benefit.", False),
        ("every two weeks", "Visit it every 2 weeks.", True),
        ("40 °C", "Store below 40 °C.", True),
        ("2 calendar days", "within 7 calendar days", False),
    ],
)
def test_key_facts(fact, text, found):
    assert has_fact(fact, text) is found


def test_numbers_not_in_the_question_or_passages_are_invented():
    allowed = ["Rs 40,000 order?", ORDER["text"]]
    assert invented_figures("Rs 40,000 is below Rs 50,000.", allowed) == []
    assert invented_figures("A late fee of Rs 500 applies.", allowed) == ["500"]
    # Numbers inside a citation are not figures.
    assert (
        invented_figures("[scheme_calendar_fy2026_27, Festive scheme]", allowed) == []
    )


def test_r21_needs_both_reasons():
    q = QUESTIONS["R21"]
    assert grade_answer(q, answer(R21_REPLY)).correct
    one_reason = answer(
        "The account is on credit hold: an invoice is more than 45 days overdue."
    )
    result = grade_answer(q, one_reason)
    assert not result.correct and "Rs 50,000 minimum" in result.reason


def test_an_invented_figure_fails_an_answer_with_every_fact():
    q = QUESTIONS["R01"]
    reply = "The minimum order is Rs 50,000, and Rs 75,000 for new distributors."
    result = grade_answer(q, answer(reply, passages=[ORDER]))
    assert not result.correct and "75000" in result.reason


def test_abstention_must_end_with_the_sentence_and_invent_nothing():
    q = QUESTIONS["R24"]
    navratna = {
        "chunk_id": 9,
        "document": "product_catalogue",
        "heading": "Navratna",
        "text": "Navratna Cool Oil 100 ml Rs 75, 200 ml Rs 140, 500 ml Rs 320.",
    }
    good = "Only 100 ml, 200 ml and 500 ml are listed.\n\nI could not find this in the documents."
    assert grade_answer(q, answer(good, passages=[navratna])).correct
    invented = "It is probably Rs 600.\n\nI could not find this in the documents."
    assert not grade_answer(q, answer(invented, passages=[navratna])).correct
    guess = "The 1 litre pack costs Rs 600."
    assert not grade_answer(q, answer(guess, passages=[navratna])).correct


def test_citations_every_expected_section_and_nothing_made_up():
    q = QUESTIONS["R21"]
    assert grade_citations(q, answer(R21_REPLY)).correct
    only_one = grade_citations(
        q, answer("Credit hold [distributor_trade_policy, Credit terms].")
    )
    assert not only_one.correct and only_one.any_expected
    made_up = grade_citations(
        q,
        answer(R21_REPLY + " Late fee [distributor_trade_policy, Late payment]."),
    )
    assert not made_up.correct and "not found" in made_up.reason
    assert not grade_citations(q, answer("Credit hold.")).correct


def test_citations_are_read_heading_first_and_brackets_are_not_citations():
    found = citations_in("[Credit terms, distributor_trade_policy] [1, 2]")
    assert [(c.document, c.heading) for c in found] == [
        ("distributor_trade_policy", "Credit terms")
    ]


def test_retrieval_hit_factual_by_document_multi_hop_by_every_section():
    r21 = QUESTIONS["R21"]
    assert grade_retrieval(r21, [ORDER, CREDIT]).hit
    partial = grade_retrieval(r21, [CREDIT, DAMAGE])
    assert not partial.hit and partial.any_section
    r01 = QUESTIONS["R01"]  # distributor_trade_policy / Order placement
    assert grade_retrieval(r01, [CREDIT]).hit  # the right document
    assert not grade_retrieval(r01, [CREDIT]).all_sections
    assert not grade_retrieval(r01, [DAMAGE]).hit


def test_mixed_questions_tools_and_figures_in_either_grouping():
    q = QUESTIONS["M01"]
    both = answer(
        "West led with ₹1,24,45,272.73. Claims within 7 calendar days of delivery.",
        passages=[DAMAGE],
        tools=["run_sql", "search_docs"],
    )
    assert grade_tools(q, both).correct
    assert grade_answer(q, both).correct
    only_sql = answer("West.", tools=["run_sql"])
    assert not grade_tools(q, only_sql).correct
    # A sales figure may be in the result table instead of the reply.
    from_table = answer(
        "West led. Claims within 7 calendar days of delivery.",
        passages=[DAMAGE],
        rows_text="West 12445272.73 East 9000000.0",
    )
    assert grade_answer(q, from_table).correct


def test_answer_from_the_chat_events():
    events = [
        ("tool", {"name": "search_docs", "ok": True}),
        ("doc_result", {"hits": [CREDIT, ORDER]}),
        ("tool", {"name": "run_sql", "ok": False}),
        ("doc_result", {"hits": [CREDIT]}),
        ("token", {"text": "Credit "}),
        ("token", {"text": "hold."}),
        ("done", {"llm_calls": 2}),
    ]
    result = answer_from(events, 3.0)
    assert result.reply == "Credit hold."
    assert result.tools == ["search_docs"]  # the failed try is not counted
    assert [p["chunk_id"] for p in result.passages] == [6, 5]
    assert result.llm_calls == 2


def test_agreement_and_kappa():
    assert agreement([True, False, True, False], [True, False, True, False]) == (
        1.0,
        1.0,
    )
    share, kappa = agreement([True, True, False, False], [True, False, False, True])
    assert share == 0.5 and kappa == 0.0
    assert agreement([True, True], [True, True]) == (1.0, 1.0)


def test_the_judge_gets_the_expected_answer_and_its_verdict_is_read():
    messages = judge_messages(QUESTIONS["R21"], "Credit hold.")
    assert "Rs 50,000 minimum order value" in messages[1]["content"]
    assert "Credit hold." in messages[1]["content"]
    assert "- Rs 50,000 minimum" in messages[1]["content"]  # the key facts
    assert parse_verdict('{"verdict": "correct", "reason": "ok"}').correct
    assert not parse_verdict('{"verdict": "incorrect", "reason": "x"}').correct
    assert not parse_verdict("not json").correct


def test_summary_counts_against_the_23_answerable():
    rows = []
    for qid in ("R01", "R21"):
        q = QUESTIONS[qid]
        row = Row(q, retrieval=grade_retrieval(q, [ORDER, CREDIT]))
        row.answer = answer(R21_REPLY)
        row.own = grade_answer(q, row.answer)
        row.citations = grade_citations(q, row.answer)
        rows.append(row)
    summary = summarize(rows)
    assert summary["hit"] == "2/2 (100%)"
    assert summary["accuracy"].startswith("1/2")  # R01's reply lacks nothing
    assert summary["hit_all"] == "1/1 (100%)"


def test_a_citation_with_a_source_label_is_read():
    found = citations_in("[Source: distributor_trade_policy, Credit terms]")
    assert [(c.document, c.heading) for c in found] == [
        ("distributor_trade_policy", "Credit terms")
    ]


def test_each_question_gets_a_new_token(monkeypatch):
    # A token lasts 30 minutes; run 1 got HTTP 401 from R18 on.
    import inspect

    from scripts import eval_rag

    source = inspect.getsource(eval_rag.ask_all)
    loop = source.index("for question in questions")
    assert source.index("create_access_token(user[0], user[1])") > loop


def test_a_fixed_chunk_counts_for_every_section_it_holds():
    # Fixed-300 chunks carry the heading they start in; the text decides.
    fixed = {
        "chunk_id": 99,
        "document": "distributor_trade_policy",
        "heading": "Introduction",
        "text": "Distributors place orders through the distributor management "
        "system (DMS). The minimum order value is Rs 50,000 per order. "
        "General Trade and Chemist distributors receive 30 days of credit "
        "from the invoice date.",
    }
    result = grade_retrieval(QUESTIONS["R21"], [fixed])
    assert result.all_sections and result.hit


def test_the_experiment_table():
    from scripts.rag_experiments import Result, table

    out = table([Result("heading", 4, 42, "22/23 (96%)", "22/23", "2/3", 298, ["R23"])])
    assert "| heading | 42 | 4 | 22/23 (96%) | 22/23 | 2/3 | 298 | R23 |" in out


def test_the_judge_says_incorrect_for_a_wrong_not_found():
    system = judge_messages(QUESTIONS["R06"], "I could not find this.")[0]["content"]
    assert "says it could not find something the expected answer gives" in system


def test_a_key_fact_the_judge_marks_not_stated_makes_it_incorrect():
    # Run 2: asked only for a verdict, the judge passed every answer.
    reply = (
        '{"facts": [{"fact": "90 days", "stated": false}, {"fact": "2%", '
        '"stated": true}], "verdict": "correct", "reason": "close"}'
    )
    result = parse_verdict(reply)
    assert not result.correct and "not stated: 90 days" in result.reason


def test_a_document_name_is_not_an_invented_figure():
    # Run 2 flagged "FY 2026-27" in R23 as an invented 27.
    scheme = {
        "chunk_id": 30,
        "document": "scheme_calendar_fy2026_27",
        "heading": "General rules",
        "text": "Distributors on credit hold earn no scheme benefits.",
    }
    reply = (
        "No: on credit hold the DMS blocks all new orders, and the scheme "
        "calendar for FY 2026-27 gives no scheme benefit during the hold."
    )
    result = grade_answer(QUESTIONS["R23"], answer(reply, passages=[scheme]))
    assert result.correct, result.reason
