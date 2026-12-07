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


def overview(units: pd.DataFrame, themes: pd.DataFrame) -> dict:
    """KPIs plus one row per theme, ranked by volume."""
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
            }
        )
    rows.sort(key=lambda r: r["mentions"], reverse=True)
    return {
        "kpis": {
            "reviews": int(units["review_id"].nunique()),
            "units": len(units),
            "themes": len(rows),
            "date_range": date_range_label(units["date"]),
            "pct_negative": round(100 * (units["sentiment"] == "negative").mean()),
        },
        "themes": rows,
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
