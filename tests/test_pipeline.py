"""Tests for the pure logic. No network or API calls."""

from datetime import datetime

import numpy as np
import pytest
from pydantic import ValidationError

from sift.ask import NO_ANSWER, needs_new_answer, questions_left, resolve_citations, retrieve
from sift.enrich import build_schema, drop_unverified_quotes, is_verbatim, to_units
from sift.fetch import normalize_review
from sift.io import data_version
from sift.llm import LLMError
from sift.themes import build_cluster_prompt, cluster_units, validate_themes

RAW = {
    "reviewId": "r1",
    "content": "  Payment failed but money was debited  ",
    "score": 1,
    "at": datetime(2026, 11, 20, 10, 0),
    "appVersion": "5.1",
    "userName": "Some Person",
    "userImage": "https://example.com/photo.png",
}
REVIEW = {"review_id": "r1", "source": "play_store", "text": "x", "rating": 1, "date": "2026-11-20"}


def unit(summary="Payment failed", **overrides):
    base = {"type": "complaint", "sentiment": "negative", "product_area": "payments", "summary": summary, "quote": "q"}
    return {**base, **overrides}


# --- fetch ---

def test_normalize_drops_personal_data_and_trims():
    review = normalize_review(RAW, min_words=4)
    assert review == {
        "review_id": "r1",
        "source": "play_store",
        "text": "Payment failed but money was debited",
        "rating": 1,
        "date": "2026-11-20",
        "app_version": "5.1",
    }


@pytest.mark.parametrize("content", ["good app", "", None, "   "])
def test_normalize_skips_short_or_empty_reviews(content):
    assert normalize_review({**RAW, "content": content}, min_words=4) is None


# --- enrich ---

def test_to_units_assigns_ids_and_metadata():
    units = to_units(REVIEW, {"units": [unit(), unit("Slow support", product_area="customer_support")]})
    assert [u["unit_id"] for u in units] == ["r1#0", "r1#1"]
    assert units[1]["product_area"] == "customer_support"
    assert units[0]["date"] == "2026-11-20" and units[0]["rating"] == 1


def test_to_units_accepts_review_with_no_signal():
    assert to_units(REVIEW, {"units": []}) == []


def test_to_units_rejects_bad_type():
    with pytest.raises(ValidationError):
        to_units(REVIEW, {"units": [unit(type="rant")]})


def test_schema_constrains_product_area():
    schema = build_schema(["payments", "other"])
    assert schema["properties"]["units"]["items"]["properties"]["product_area"]["enum"] == ["payments", "other"]


@pytest.mark.parametrize(
    "quote",
    [
        "money was debited",  # exact substring
        "PAYMENT FAILED",  # case differs
        "failed  but\nmoney",  # whitespace differs
    ],
)
def test_is_verbatim_accepts_quotes_from_the_review(quote):
    assert is_verbatim(quote, "Payment failed but money was debited")


@pytest.mark.parametrize(
    "quote",
    [
        "payment failed money debited",  # stitched fragments
        "Payment failed but money was debited twice",  # words added
        "",  # empty quote would match anything
        "   ",
    ],
)
def test_is_verbatim_rejects_quotes_not_in_the_review(quote):
    assert not is_verbatim(quote, "Payment failed but money was debited")


def test_drop_unverified_quotes_keeps_good_units_and_reports_bad_ones():
    reviews = [{"review_id": "r1", "text": "Payment failed. Support never replied."}]
    units = [
        {"review_id": "r1", "quote": "Payment failed."},
        {"review_id": "r1", "quote": "Payment failed, support never replied"},  # stitched
        {"review_id": "r2", "quote": "anything"},  # source review missing
    ]
    kept, dropped = drop_unverified_quotes(reviews, units)
    assert kept == [units[0]]
    assert dropped == units[1:]


# --- themes ---

def test_cluster_units_caps_k_at_number_of_units():
    labels = cluster_units(np.random.default_rng(0).random((5, 8)), num_clusters=20)
    assert len(labels) == 5 and len(set(labels)) <= 5


def test_cluster_prompt_includes_every_cluster():
    units = [unit("a"), unit("b"), unit("c")]
    prompt = build_cluster_prompt(units, np.array([0, 1, 1]), samples_per_cluster=5)
    assert 'id="0" size="1"' in prompt and 'id="1" size="2"' in prompt


def test_validate_themes_raises_when_cluster_missing():
    payload = {"themes": [{"cluster_id": 0, "name": "A", "description": "d", "parent": "P"}]}
    with pytest.raises(LLMError):
        validate_themes(payload, {0, 1})


def test_validate_themes_ignores_invented_clusters():
    payload = {"themes": [
        {"cluster_id": 0, "name": "A", "description": "d", "parent": "P"},
        {"cluster_id": 99, "name": "Made up", "description": "d", "parent": "P"},
    ]}
    assert set(validate_themes(payload, {0})) == {0}


# --- ask ---

EXCERPTS = [{"quote": "q1"}, {"quote": "q2"}, {"quote": "q3"}]


def test_resolve_citations_keeps_valid_ones():
    result = resolve_citations({"answerable": True, "answer": "Debits fail [1][3]."}, EXCERPTS)
    assert [n for n, _ in result["citations"]] == [1, 3]


def test_resolve_citations_drops_out_of_range_numbers():
    result = resolve_citations({"answerable": True, "answer": "Claim [2] and [9]."}, EXCERPTS)
    assert [n for n, _ in result["citations"]] == [2]


def test_no_citation_means_no_answer():
    result = resolve_citations({"answerable": True, "answer": "Customers love it."}, EXCERPTS)
    assert result == {"answer": NO_ANSWER, "citations": []}


def test_unanswerable_means_no_answer():
    result = resolve_citations({"answerable": False, "answer": "Maybe [1]"}, EXCERPTS)
    assert result["answer"] == NO_ANSWER


def test_retrieve_returns_most_similar_first():
    embeddings = np.array([[1.0, 0.0], [0.0, 1.0], [0.7, 0.7]])
    units = [{"id": "a"}, {"id": "b"}, {"id": "c"}]
    top = retrieve(np.array([0.0, 1.0]), embeddings, units, top_k=2)
    assert [u["id"] for u in top] == ["b", "c"]


# --- ask rate limit ---

@pytest.mark.parametrize("asked, left", [(0, 5), (4, 1), (5, 0), (9, 0)])
def test_questions_left_counts_down_and_stops_at_zero(asked, left):
    assert questions_left(asked, limit=5) == left


@pytest.mark.parametrize("limit", [0, -1])
def test_zero_or_negative_limit_means_no_cap(limit):
    assert questions_left(100, limit) is None


def test_new_question_with_quota_calls_claude():
    assert needs_new_answer("Why do payments fail?", last_question=None, left=3)
    assert needs_new_answer("Why do payments fail?", last_question=None, left=None)


def test_same_question_on_rerun_does_not_call_claude_again():
    assert not needs_new_answer("Why do payments fail?", last_question="Why do payments fail?", left=3)


def test_no_call_when_quota_used_up_or_question_empty():
    assert not needs_new_answer("Another question", last_question="Why do payments fail?", left=0)
    assert not needs_new_answer("", last_question=None, left=3)


def test_data_version_changes_when_a_file_changes(tmp_path):
    f = tmp_path / "units.json"
    f.write_text("[1]")
    before = data_version([f])
    f.write_text("[1, 2]")  # size changes even if the clock is coarse
    assert data_version([f]) != before


def test_data_version_is_stable_when_nothing_changes(tmp_path):
    f = tmp_path / "units.json"
    f.write_text("[1]")
    assert data_version([f]) == data_version([f])


def test_data_version_handles_missing_file(tmp_path):
    assert data_version([tmp_path / "missing.json"]) == (None,)
