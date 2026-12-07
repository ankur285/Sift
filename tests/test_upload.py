"""Tests for "Try your data": CSV parsing, theme-count sizing, the daily quota, in-memory enrich."""

from datetime import date

import pytest

from sift import config, enrich
from sift.enrich import enrich_all, review_prompt
from sift.themes import system_prompt
from sift.upload import DailyQuota, UploadError, num_themes_for, parse_feedback_csv

TODAY = date(2026, 12, 7)


def parse(csv: str | bytes, **overrides):
    data = csv.encode("utf-8") if isinstance(csv, str) else csv
    kwargs = dict(max_rows=200, min_rows=2, max_bytes=1_000_000, min_words=3, today=TODAY) | overrides
    return parse_feedback_csv(data, **kwargs)


def test_parses_text_date_and_rating():
    reviews, notes = parse("text,date,rating\nThe app keeps crashing,2026-11-01,2\nLove the new design,2026-11-02,5\n")
    assert [r["text"] for r in reviews] == ["The app keeps crashing", "Love the new design"]
    assert reviews[0] == {
        "review_id": "row2",
        "source": "csv_upload",
        "text": "The app keeps crashing",
        "rating": 2.0,
        "date": "2026-11-01",
    }
    assert notes == []


def test_accepts_common_column_names_case_insensitively():
    reviews, _ = parse("Feedback\nDelivery was very late\nGreat support team overall\n")
    assert len(reviews) == 2


def test_missing_text_column_is_a_clear_error():
    with pytest.raises(UploadError, match="No text column"):
        parse("name,score\nAnn,5\nBob,4\n")


def test_skips_short_rows_and_says_so():
    reviews, notes = parse("text\nok\nThe checkout page is broken\nRefund never arrived here\n")
    assert len(reviews) == 2
    assert any("Skipped 1 rows" in n for n in notes)


def test_keeps_only_max_rows_and_says_so():
    rows = "\n".join(f"Feedback number {i} about the app" for i in range(10))
    reviews, notes = parse(f"text\n{rows}\n", max_rows=4)
    assert len(reviews) == 4
    assert any("first 4 of 10" in n for n in notes)


def test_too_few_rows_is_an_error():
    with pytest.raises(UploadError, match="at least 5"):
        parse("text\nThe app keeps crashing\n", min_rows=5)


def test_bad_rating_and_date_fall_back_instead_of_failing():
    reviews, _ = parse("text,rating,date\nThe app keeps crashing,ten,not a date\nLove the new design,9,\n")
    assert [r["rating"] for r in reviews] == [None, None]
    assert [r["date"] for r in reviews] == ["2026-12-07", "2026-12-07"]


def test_missing_date_column_uses_today_and_says_so():
    reviews, notes = parse("text\nThe app keeps crashing\nLove the new design\n")
    assert {r["date"] for r in reviews} == {"2026-12-07"}
    assert any("dated today" in n for n in notes)


def test_reads_latin1_files():
    reviews, _ = parse("text\nCafé order arrived cold today\nLove the new design\n".encode("latin-1"))
    assert reviews[0]["text"] == "Café order arrived cold today"


def test_rejects_large_files():
    with pytest.raises(UploadError, match="too large"):
        parse("text\n" + "x" * 2000, max_bytes=1000)


def test_sample_csv_parses():
    reviews, _ = parse(config.SAMPLE_CSV_PATH.read_bytes(), min_rows=config.UPLOAD_MIN_ROWS)
    assert len(reviews) >= config.UPLOAD_MIN_ROWS


@pytest.mark.parametrize(("units", "expected"), [(10, 4), (100, 4), (150, 6), (250, 10), (5000, 10)])
def test_num_themes_scales_within_bounds(units, expected):
    assert num_themes_for(units, units_per_theme=25, min_themes=4, max_themes=10) == expected


def test_daily_quota_caps_and_resets_next_day():
    quota = DailyQuota(limit=2)
    assert quota.try_take(TODAY) and quota.try_take(TODAY)
    assert not quota.try_take(TODAY)
    assert quota.remaining(TODAY) == 0
    tomorrow = date(2026, 12, 8)
    assert quota.remaining(tomorrow) == 2
    assert quota.try_take(tomorrow)


def test_daily_quota_zero_means_no_cap():
    quota = DailyQuota(limit=0)
    assert quota.remaining(TODAY) is None
    assert all(quota.try_take(TODAY) for _ in range(50))


def test_review_prompt_omits_missing_rating():
    assert "rating" not in review_prompt({"text": "Slow app", "rating": None})
    assert 'rating="4/5"' in review_prompt({"text": "Slow app", "rating": 4})


def test_theme_prompt_asks_for_fewer_parents_when_few_themes():
    assert "2-4 distinct parents" in system_prompt(6)
    assert "4-7 distinct parents" in system_prompt(20)


def test_enrich_in_memory_writes_nothing_and_reports_progress(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    reviews = [
        {"review_id": f"r{i}", "text": "The app crashes on login", "rating": None, "date": "2026-12-01", "source": "csv_upload"}
        for i in range(3)
    ]
    unit = {"type": "complaint", "sentiment": "negative", "product_area": "other",
            "summary": "App crashes on login", "quote": "app crashes on login"}
    monkeypatch.setattr(enrich, "enrich_review", lambda client, review, model, schema: enrich.to_units(review, {"units": [unit]}))
    progress = []
    units = enrich_all(
        None, reviews, model="m", product_areas=["other"], cache_path=None, workers=2,
        on_progress=lambda done, total: progress.append((done, total)),
    )
    assert len(units) == 3
    assert sorted(progress) == [(1, 3), (2, 3), (3, 3)]
    assert list(tmp_path.iterdir()) == []
