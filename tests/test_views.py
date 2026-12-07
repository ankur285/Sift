"""Tests for sift/views.py: the shapes the web front end shows."""

import pandas as pd
import pytest

from sift.views import ask_payload, date_range_label, overview, theme_detail


def make_units(rows):
    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"])
    return df


UNITS = make_units(
    [
        {"unit_id": "a#0", "review_id": "a", "theme_id": 0, "sentiment": "negative", "rating": 1, "date": "2026-11-01", "quote": "slow", "type": "complaint"},
        {"unit_id": "a#1", "review_id": "a", "theme_id": 1, "sentiment": "positive", "rating": 1, "date": "2026-11-01", "quote": "nice ui", "type": "praise"},
        {"unit_id": "b#0", "review_id": "b", "theme_id": 0, "sentiment": "negative", "rating": 2, "date": "2026-11-03", "quote": "crashes", "type": "complaint"},
        {"unit_id": "c#0", "review_id": "c", "theme_id": 0, "sentiment": "neutral", "rating": None, "date": "2026-11-05", "quote": "ok", "type": "question"},
    ]
)
THEMES = pd.DataFrame(
    [
        {"theme_id": 0, "name": "Performance", "parent": "App", "description": "Speed issues"},
        {"theme_id": 1, "name": "Design", "parent": "App", "description": "Looks"},
        {"theme_id": 2, "name": "Empty", "parent": "App", "description": "No units"},
    ]
)


def test_overview_ranks_themes_and_skips_empty_ones():
    data = overview(UNITS, THEMES)
    assert [t["name"] for t in data["themes"]] == ["Performance", "Design"]
    perf = data["themes"][0]
    assert perf["mentions"] == 3
    assert perf["sentiment"] == {"negative": 2, "neutral": 1, "positive": 0}
    assert perf["pct_negative"] == 67
    assert perf["avg_rating"] == 1.5  # missing rating ignored
    assert data["kpis"] == {"reviews": 3, "units": 4, "themes": 2, "date_range": "01–05 Nov 2026", "pct_negative": 50}


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        ("2026-05-25", "2026-11-22", "May – Nov 2026"),
        ("2026-11-01", "2026-11-05", "01–05 Nov 2026"),
        ("2025-12-01", "2026-02-01", "Dec 2025 – Feb 2026"),
    ],
)
def test_date_range_label_is_short(start, end, expected):
    assert date_range_label(pd.Series(pd.to_datetime([start, end]))) == expected


def test_theme_detail_has_newest_quotes_first_and_daily_trend():
    detail = theme_detail(UNITS, THEMES, 0)
    assert [q["quote"] for q in detail["quotes"]] == ["ok", "crashes", "slow"]
    assert detail["quotes"][0]["rating"] is None
    assert [p["count"] for p in detail["trend"]] == [1, 0, 1, 0, 1]  # empty days count as 0


def test_theme_detail_unknown_theme_raises():
    with pytest.raises(KeyError):
        theme_detail(UNITS, THEMES, 99)


def test_ask_payload_turns_citations_into_objects():
    unit = {"quote": "slow", "date": "2026-11-01", "rating": 1, "type": "complaint"}
    payload = ask_payload("Why?", {"answer": "Slow [1].", "citations": [(1, unit)]})
    assert payload == {
        "question": "Why?",
        "answer": "Slow [1].",
        "citations": [{"n": 1, "quote": "slow", "date": "2026-11-01", "rating": 1.0, "type": "complaint"}],
    }
