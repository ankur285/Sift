"""Shape processed units + themes into what the web front end shows.

Pure functions over pandas frames, shared by the fixture export (design phase) and the API,
so both serve exactly the same numbers.
"""

import pandas as pd

SENTIMENTS = ["negative", "neutral", "positive"]


def _rating(value) -> float | None:
    return None if value is None or pd.isna(value) else round(float(value), 1)


def date_range_label(dates: pd.Series) -> str:
    """Short and never truncated: '25 May – 22 Nov 2026', or 'May – Nov 2026' style if long."""
    start, end = dates.min(), dates.max()
    if start.year != end.year:
        return f"{start:%b %Y} – {end:%b %Y}"
    if start.month == end.month:
        return f"{start:%d}–{end:%d %b %Y}"
    return f"{start:%b} – {end:%b %Y}"


def sentiment_counts(units: pd.DataFrame) -> dict[str, int]:
    counts = units["sentiment"].value_counts()
    return {s: int(counts.get(s, 0)) for s in SENTIMENTS}


def recent_change(members: pd.DataFrame, anchor: pd.Timestamp, window_days: int = 28) -> int | None:
    """% change in mentions: the last `window_days` up to `anchor` vs the window before. None if no baseline."""
    window = pd.Timedelta(days=window_days)
    recent = members[members["date"] > anchor - window]
    prior = members[(members["date"] <= anchor - window) & (members["date"] > anchor - 2 * window)]
    if prior.empty:
        return None
    return round(100 * (len(recent) - len(prior)) / len(prior))


def signals(rows: list[dict], total_units: int) -> list[dict]:
    """The headline cards: biggest complaint, most negative, rising complaint, top praise.

    Small themes are ignored (under 3% of all units), so one angry review can't top a list.
    A signal is left out when nothing qualifies (e.g. no theme is rising).
    """
    floor = max(3, round(0.03 * total_units))
    eligible = [r for r in rows if r["mentions"] >= floor]

    def positive_share(r: dict) -> float:
        return r["sentiment"]["positive"] / r["mentions"]

    picks = [
        ("biggest", max((r for r in eligible if r["pct_negative"] >= 50), key=lambda r: r["mentions"], default=None)),
        ("most_negative", max(eligible, key=lambda r: (r["pct_negative"], r["mentions"]), default=None)),
        # Rising *complaints*: a growing negative theme is what a product team needs to catch early.
        ("rising", max((r for r in eligible if r["pct_negative"] >= 50 and (r["change_pct"] or 0) > 0),
                       key=lambda r: r["change_pct"], default=None)),
        ("top_praise", max((r for r in eligible if positive_share(r) >= 0.5), key=lambda r: r["mentions"], default=None)),
    ]
    result, seen = [], set()
    for kind, r in picks:
        if r is not None and r["id"] not in seen:  # one card per theme
            result.append({"kind": kind, "theme_id": r["id"]})
            seen.add(r["id"])
    return result


def change_window_days(dates: pd.Series, max_days: int = 28) -> int:
    """Window for "recent change": 4 weeks, or half the date range when the data covers less than 8 weeks."""
    span = (dates.max() - dates.min()).days + 1
    return max(1, min(max_days, span // 2))


def overview(units: pd.DataFrame, themes: pd.DataFrame) -> dict:
    """KPIs, one row per theme (ranked by volume), headline signals and categories by volume."""
    anchor = units["date"].max()
    window = change_window_days(units["date"])
    rows = []
    for _, theme in themes.iterrows():
        members = units[units["theme_id"] == theme["theme_id"]]
        if members.empty:
            continue
        counts = sentiment_counts(members)
        rows.append(
            {
                "id": int(theme["theme_id"]),
                "name": theme["name"],
                "parent": theme["parent"],
                "description": theme["description"],
                "mentions": len(members),
                "pct_negative": round(100 * counts["negative"] / len(members)),
                "avg_rating": _rating(members["rating"].mean()),
                "sentiment": counts,
                "change_pct": recent_change(members, anchor, window),
            }
        )
    rows.sort(key=lambda r: r["mentions"], reverse=True)
    volume_by_parent: dict[str, int] = {}
    for r in rows:
        volume_by_parent[r["parent"]] = volume_by_parent.get(r["parent"], 0) + r["mentions"]
    return {
        "kpis": {
            "reviews": int(units["review_id"].nunique()),
            "units": len(units),
            "themes": len(rows),
            "date_range": date_range_label(units["date"]),
            "pct_negative": round(100 * (units["sentiment"] == "negative").mean()),
        },
        "change_window_days": window,  # change_pct compares the last N days with the N before
        "themes": rows,
        "signals": signals(rows, len(units)),
        # Fixed order (largest first) so each category keeps the same color across views.
        "categories": sorted(volume_by_parent, key=volume_by_parent.get, reverse=True),
    }


def trend(units: pd.DataFrame) -> list[dict]:
    """Daily counts for short ranges, weekly for longer ones. Empty periods count as 0."""
    span_days = (units["date"].max() - units["date"].min()).days
    freq = "D" if span_days <= 60 else "W"
    series = units.set_index("date").resample(freq)["unit_id"].count()
    return [{"date": d.date().isoformat(), "count": int(c)} for d, c in series.items()]


def theme_detail(units: pd.DataFrame, themes: pd.DataFrame, theme_id: int, quote_limit: int = 15) -> dict:
    """Everything the drill-down panel shows for one theme. Raises KeyError for an unknown theme."""
    match = themes[themes["theme_id"] == theme_id]
    if match.empty:
        raise KeyError(f"no theme {theme_id}")
    theme = match.iloc[0]
    members = units[units["theme_id"] == theme_id]
    quotes = members.sort_values("date", ascending=False).head(quote_limit)
    return {
        "id": int(theme_id),
        "name": theme["name"],
        "parent": theme["parent"],
        "description": theme["description"],
        "mentions": len(members),
        "sentiment": sentiment_counts(members),
        "trend": trend(members) if not members.empty else [],
        "quotes": [
            {
                "quote": q["quote"],
                "date": q["date"].date().isoformat(),
                "rating": _rating(q["rating"]),
                "type": q["type"],
                "sentiment": q["sentiment"],
            }
            for _, q in quotes.iterrows()
        ],
    }


def ask_payload(question: str, result: dict) -> dict:
    """Ask result as JSON: citations become objects the front end can show next to the answer."""
    return {
        "question": question,
        "answer": result["answer"],
        "citations": [
            {
                "n": n,
                "quote": u["quote"],
                "date": str(u["date"])[:10],
                "rating": _rating(u.get("rating")),
                "type": u["type"],
            }
            for n, u in result["citations"]
        ],
    }
