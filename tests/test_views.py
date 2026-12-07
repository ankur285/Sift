"""Tests for sift/views.py: the shapes the web front end shows."""

import pandas as pd
import pytest

from sift.views import ask_payload, date_range_label, overview, recent_change, signals, theme_detail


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
    assert data["categories"] == ["App"]
    # 5 days of data: the window is 2 days; 1 mention on 05 Nov vs 1 on 03 Nov -> no change
    assert data["change_window_days"] == 2
    assert perf["change_pct"] == 0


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


def test_recent_change_compares_last_four_weeks_with_the_four_before():
    members = make_units([{"unit_id": str(i), "date": d} for i, d in enumerate(
        ["2026-09-20", "2026-09-25", "2026-10-20", "2026-10-25", "2026-11-01", "2026-11-10"])])
    # recent (after 13 Oct): 4 units; prior (16 Sep - 13 Oct): 2 units -> +100%
    assert recent_change(members, pd.Timestamp("2026-11-10")) == 100


def row(id_, mentions, neg, pos, change=None):
    return {"id": id_, "mentions": mentions, "pct_negative": round(100 * neg / mentions),
            "sentiment": {"negative": neg, "neutral": mentions - neg - pos, "positive": pos}, "change_pct": change}


def test_signals_pick_each_headline_and_ignore_tiny_themes():
    rows = [
        row(1, 500, 450, 20, change=-10),   # biggest complaint
        row(2, 300, 297, 0, change=5),      # most negative
        row(3, 200, 120, 10, change=60),    # rising fastest
        row(4, 400, 0, 399, change=0),      # top praise
        row(5, 10, 10, 0, change=900),      # too small: ignored for every signal
    ]
    picks = {s["kind"]: s["theme_id"] for s in signals(rows, total_units=1410)}
    assert picks == {"biggest": 1, "most_negative": 2, "rising": 3, "top_praise": 4}


def test_signals_left_out_when_nothing_qualifies():
    rows = [row(1, 100, 80, 5, change=-20), row(2, 60, 57, 0, change=-5)]
    kinds = [s["kind"] for s in signals(rows, total_units=160)]
    assert kinds == ["biggest", "most_negative"]  # nothing rising, no praise theme


def test_signals_show_each_theme_once():
    rows = [row(1, 500, 450, 20, change=50)]  # biggest, most negative and rising all at once
    assert [s["kind"] for s in signals(rows, total_units=500)] == ["biggest"]


def test_change_window_is_four_weeks_for_long_ranges_and_half_the_range_for_short_ones():
    from sift.views import change_window_days

    long = pd.Series(pd.to_datetime(["2026-05-01", "2026-11-30"]))
    short = pd.Series(pd.to_datetime(["2026-11-27", "2026-12-06"]))  # 10 days
    one_day = pd.Series(pd.to_datetime(["2026-12-06", "2026-12-06"]))
    assert change_window_days(long) == 28
    assert change_window_days(short) == 5
    assert change_window_days(one_day) == 1
