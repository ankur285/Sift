"""Sift dashboard: ranked themes, trends, raw quotes, and cited Q&A.

Run: streamlit run app.py
"""

import os

import anthropic
import numpy as np
import pandas as pd
import streamlit as st

from sift import config
from sift.ask import answer_question, needs_new_answer, questions_left, retrieve
from sift.embed import embed_query
from sift.io import data_version, read_json
from sift.llm import LLMError, get_client

st.set_page_config(page_title="Sift", page_icon="🔎", layout="wide")


DATA_PATHS = [config.UNITS_PATH, config.THEMES_PATH, config.EMBEDDINGS_PATH]


@st.cache_data(max_entries=1)
def load_data(version: tuple) -> tuple[pd.DataFrame, pd.DataFrame, np.ndarray]:
    """Load processed data. `version` is only a cache key: new files mean a new key, so a fresh load."""
    units = pd.DataFrame(read_json(config.UNITS_PATH))
    themes = pd.DataFrame(read_json(config.THEMES_PATH))
    embeddings = np.load(config.EMBEDDINGS_PATH)
    units["date"] = pd.to_datetime(units["date"])
    return units, themes, embeddings


def theme_table(units: pd.DataFrame, themes: pd.DataFrame) -> pd.DataFrame:
    """One row per theme: volume, share negative, average star rating."""
    stats = units.groupby("theme_id").agg(
        mentions=("unit_id", "count"),
        pct_negative=("sentiment", lambda s: round(100 * (s == "negative").mean())),
        avg_rating=("rating", lambda r: round(r.mean(), 1)),
    )
    table = themes.set_index("theme_id").join(stats, how="inner").reset_index()
    return table.sort_values("mentions", ascending=False)


def trend(units: pd.DataFrame) -> pd.Series:
    """Daily counts for short date ranges, weekly for longer ones."""
    span_days = (units["date"].max() - units["date"].min()).days
    freq = "D" if span_days <= 60 else "W"
    return units.set_index("date").resample(freq)["unit_id"].count()


def render_quotes(units: pd.DataFrame, limit: int = 15) -> None:
    for _, u in units.sort_values("date", ascending=False).head(limit).iterrows():
        st.markdown(f"> {u['quote']}  \n`{u['date']:%d %b %Y}` · {'★' * int(u['rating'])} · {u['type']}")


def themes_tab(units: pd.DataFrame, themes: pd.DataFrame) -> None:
    table = theme_table(units, themes)
    if table.empty:
        st.info("No feedback matches these filters.")
        return

    st.subheader("Themes ranked by volume")
    st.dataframe(
        table[["name", "parent", "mentions", "pct_negative", "avg_rating"]],
        hide_index=True,
        column_config={
            "name": "Theme",
            "parent": "Category",
            "mentions": st.column_config.ProgressColumn(
                "Mentions", format="%d", min_value=0, max_value=int(table["mentions"].max())
            ),
            "pct_negative": st.column_config.NumberColumn("% negative", format="%d%%"),
            "avg_rating": st.column_config.NumberColumn("Avg ★"),
        },
    )

    st.subheader("Drill down")
    options = dict(zip(table["name"], table["theme_id"]))
    selected = st.selectbox("Theme", list(options))
    theme = themes.set_index("theme_id").loc[options[selected]]
    theme_units = units[units["theme_id"] == options[selected]]

    st.caption(f"{theme['parent']} · {theme['description']}")
    left, right = st.columns([3, 2])
    with left:
        st.markdown("**Mentions over time**")
        st.line_chart(trend(theme_units))
    with right:
        st.markdown("**Sentiment**")
        st.bar_chart(theme_units["sentiment"].value_counts())
    st.markdown("**What customers said**")
    render_quotes(theme_units)


def ask_tab(units: pd.DataFrame, embeddings: np.ndarray) -> None:
    st.subheader("Ask the feedback")
    st.caption("Answers come only from the reviews, with citations. No citation, no answer.")
    if not os.getenv("ANTHROPIC_API_KEY"):
        st.warning("Set ANTHROPIC_API_KEY to enable Ask.")
        return

    # Per-session cap: the public demo spends the owner's API credits.
    state = st.session_state
    state.setdefault("ask_count", 0)
    state.setdefault("ask_last", None)  # {"question", "result", "error"}: reruns reuse it instead of re-calling Claude
    limit = config.ASK_SESSION_LIMIT
    left = questions_left(state.ask_count, limit)
    if left == 0:
        st.info(
            f"You've used all {limit} questions for this session. Thanks for trying Sift! "
            "The Themes tab is still open to explore."
        )
    elif left is not None:
        st.caption(f"{left} of {limit} questions left this session.")

    question = st.text_input(
        "Question", placeholder="Why are people unhappy with bill payments?", disabled=left == 0
    ).strip()
    last = state.ask_last
    if needs_new_answer(question, last and last["question"], left):
        state.ask_count += 1  # count before calling: a failed call may still be billed
        state.ask_last = {"question": question, "result": None, "error": None}
        records = units.assign(date=units["date"].dt.date.astype(str)).to_dict("records")
        with st.spinner("Searching reviews..."):
            query_vector = embed_query(question, config.EMBED_MODEL)
            excerpts = retrieve(query_vector, embeddings, records, config.ASK_TOP_K)
            try:
                state.ask_last["result"] = answer_question(get_client(), question, excerpts, model=config.ASK_MODEL)
            except (LLMError, anthropic.APIError) as e:
                state.ask_last["error"] = str(e)
        st.rerun()  # redraw so the "questions left" counter is current

    # Show the stored answer for the question in the box (or the final one once the cap is hit).
    if not last or (last["question"] != question and left != 0):
        return
    if last["error"]:
        st.error(f"Couldn't answer right now: {last['error']}")
        return
    render_answer(last["result"])


def render_answer(result: dict) -> None:
    st.markdown(result["answer"])
    if result["citations"]:
        with st.expander(f"Sources ({len(result['citations'])})", expanded=True):
            for n, u in result["citations"]:
                st.markdown(f"**[{n}]** \"{u['quote']}\"  \n`{u['date']}` · {'★' * int(u['rating'])}")


def main() -> None:
    try:
        units, themes, embeddings = load_data(data_version(DATA_PATHS))
    except FileNotFoundError as e:
        st.error(f"No processed data yet. Run the pipeline first.\n\n{e}")
        return

    st.title("🔎 Sift")
    st.caption(f"What {config.APP_NAME} customers are saying, from public Google Play reviews.")

    with st.sidebar:
        st.header("Filters")
        types = st.multiselect("Feedback type", sorted(units["type"].unique()), default=sorted(units["type"].unique()))
        sentiments = st.multiselect(
            "Sentiment", sorted(units["sentiment"].unique()), default=sorted(units["sentiment"].unique())
        )
    mask = units["type"].isin(types) & units["sentiment"].isin(sentiments)
    filtered = units[mask]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Reviews analyzed", units["review_id"].nunique())
    c2.metric("Feedback units", len(units))
    c3.metric("Themes", len(themes))
    c4.metric("Date range", f"{units['date'].min():%d %b} – {units['date'].max():%d %b %Y}")

    tab_themes, tab_ask = st.tabs(["Themes", "Ask"])
    with tab_themes:
        themes_tab(filtered, themes)
    with tab_ask:
        # Ask searches all feedback, not just the filtered view, so answers aren't silently narrowed.
        ask_tab(units, embeddings)


main()
