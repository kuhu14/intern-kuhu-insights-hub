"""Week 10, Task 5: the answer rules for the documents, checked after the answer
(app/services/doc_answer.py). Plain functions: no model, no database."""

import pytest

from app.rag.search import DocHit
from app.services.doc_answer import (
    NOT_FOUND,
    check_doc_answer,
    cited,
    supporting_hits,
)

CREDIT = DocHit(
    6,
    "distributor_trade_policy",
    "Credit terms",
    0,
    "Distributors get 30 days of credit. An account with any invoice more than "
    "45 days overdue is put on credit hold, and no new order is accepted until "
    "it is paid.",
    0.64,
)
ORDER = DocHit(
    5,
    "distributor_trade_policy",
    "Order placement",
    0,
    "Orders are placed in the DMS. The minimum order value is Rs 50,000 per order.",
    0.69,
)
SUMMER = DocHit(
    30,
    "scheme_calendar_fy2026_27",
    "Summer cooling scheme (April to June 2026)",
    0,
    "Navratna cool oil gets 5 percent extra margin from April to June 2026.",
    0.6,
)
HITS = [ORDER, CREDIT, SUMMER]


def test_an_answer_that_cites_its_passages_is_left_alone():
    answer = (
        "The account is on credit hold [distributor_trade_policy, Credit terms] "
        "and the order is below Rs 50,000 [distributor_trade_policy, Order placement]."
    )
    assert check_doc_answer(answer, HITS) is None


def test_the_exact_not_found_sentence_is_left_alone():
    assert check_doc_answer(NOT_FOUND, HITS) is None
    assert check_doc_answer("I could not find this in the documents", HITS) is None


@pytest.mark.parametrize(
    "answer",
    [
        "The documents do not mention a maternity leave policy.",
        "I couldn't find any information about the CEO.",
        "There is no information about this in the passages.",
        "The leave policy is not covered by these documents.",
    ],
)
def test_not_found_in_other_words_gets_the_exact_sentence(answer):
    assert check_doc_answer(answer, HITS) == f"\n\n{NOT_FOUND}"


def test_an_answer_with_no_passages_found_gets_the_exact_sentence():
    assert check_doc_answer("Leave is 26 weeks.", []) == f"\n\n{NOT_FOUND}"


def test_an_answer_without_a_citation_gets_the_passages_it_used():
    answer = (
        "The order was not accepted because an invoice is more than 45 days "
        "overdue, so the account is on credit hold."
    )
    assert check_doc_answer(answer, HITS) == (
        "\n\nSources: [distributor_trade_policy, Credit terms]"
    )


def test_both_passages_are_sources_when_the_answer_uses_both():
    answer = (
        "Two reasons: the invoice is more than 45 days overdue (credit hold), "
        "and Rs 40,000 is below the minimum order value of Rs 50,000."
    )
    # The one sharing most comes first; the scheme shares nothing.
    assert {h.heading for h in supporting_hits(answer, HITS)} == {
        "Order placement",
        "Credit terms",
    }


def test_no_sources_are_added_when_no_passage_shares_enough():
    assert supporting_hits("West had the highest net sales.", HITS) == []
    assert check_doc_answer("West had the highest net sales.", HITS) is None


def test_a_citation_of_no_passage_found_gets_a_note():
    answer = (
        "Credit hold applies [distributor_trade_policy, Credit terms]. Late "
        "payment costs 2% [distributor_trade_policy, Late payment interest]."
    )
    assert check_doc_answer(answer, HITS) == (
        "\n\nNote: no passage that was found matches "
        "[distributor_trade_policy, Late payment interest]."
    )


def test_citations_match_whatever_the_case_spaces_or_md_ending():
    answer = (
        "[Distributor Trade Policy, credit terms] and "
        "[scheme_calendar_fy2026_27.md, Summer cooling scheme (April to June 2026)]"
    )
    good, bad = cited(answer, HITS)
    assert len(good) == 2 and bad == []


def test_other_brackets_are_not_citations():
    answer = (
        "West [12,445,272.73] and see [1, 2] [distributor_trade_policy, Credit terms]"
    )
    assert cited(answer, HITS) == (["[distributor_trade_policy, Credit terms]"], [])


def test_indian_and_plain_digit_grouping_both_match_a_passage():
    answer = "The minimum order is Rs 50000 per order."
    assert supporting_hits(answer, HITS)[0].heading == "Order placement"


def test_a_citation_written_heading_first_still_counts():
    # llama3.1:8b wrote this in a live run.
    answer = "Credit hold applies. [Credit terms, distributor_trade_policy]"
    assert check_doc_answer(answer, HITS) is None


def test_a_citation_with_a_source_label_still_counts():
    # llama3.1:8b wrote this in eval run 1 (R15); it got a wrong "Note".
    answer = "Buy 10 get 1. [Source: distributor_trade_policy, Credit terms]"
    assert check_doc_answer(answer, HITS) is None
