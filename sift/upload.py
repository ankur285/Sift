"""Try your data: run the Sift pipeline live on a visitor's CSV, in memory, with cost caps.

Kept apart from app.py so the parsing, sizing and quota rules can be unit-tested without Streamlit.
"""

import io
import threading
from collections.abc import Callable
from datetime import date

import anthropic
import numpy as np
import pandas as pd

from sift import config
from sift.embed import embed_passages
from sift.enrich import enrich_all
from sift.llm import LLMError
from sift.themes import cluster_units, name_clusters

# Accept the column names people actually use, not only "text".
TEXT_COLUMNS = ["text", "feedback", "review", "comment", "content", "message", "body"]


class UploadError(Exception):
    """A problem the visitor can fix or should know about. The message is shown as-is."""


def _find_column(columns: list[str], wanted: list[str]) -> str | None:
    by_lower = {c.strip().lower(): c for c in columns}
    return next((by_lower[w] for w in wanted if w in by_lower), None)


def _read_csv(data: bytes) -> pd.DataFrame:
    for encoding in ("utf-8-sig", "latin-1"):  # utf-8-sig also strips Excel's BOM
        try:
            return pd.read_csv(io.BytesIO(data), encoding=encoding, dtype=str, keep_default_na=False)
        except UnicodeDecodeError:
            continue
        except (pd.errors.ParserError, pd.errors.EmptyDataError) as e:
            raise UploadError(f"Couldn't read that file as a CSV: {e}") from e
    raise UploadError("Couldn't read the file's text encoding. Save it as UTF-8 CSV and try again.")


def _parse_rating(value: str) -> float | None:
    try:
        rating = float(value)
    except (TypeError, ValueError):
        return None
    return rating if 1 <= rating <= 5 else None


def _parse_date(value: str, fallback: str) -> str:
    parsed = pd.to_datetime(value, errors="coerce")
    return fallback if pd.isna(parsed) else parsed.date().isoformat()


def parse_feedback_csv(
    data: bytes,
    *,
    max_rows: int,
    min_rows: int,
    max_bytes: int,
    min_words: int,
    today: date | None = None,
) -> tuple[list[dict], list[str]]:
    """Turn an uploaded CSV into Sift review records. Returns (reviews, notes for the visitor).

    Needs a text column; `date` and `rating` (1-5) are optional. Keeps the first `max_rows` usable rows.
    """
    if len(data) > max_bytes:
        raise UploadError(f"File is too large ({len(data) / 1e6:.1f} MB). The limit is {max_bytes / 1e6:.0f} MB.")
    df = _read_csv(data)
    columns = list(df.columns)
    text_col = _find_column(columns, TEXT_COLUMNS)
    if text_col is None:
        raise UploadError(f"No text column found. Name the feedback column `text`. Columns seen: {columns}")
    date_col = _find_column(columns, ["date", "created_at", "created"])
    rating_col = _find_column(columns, ["rating", "score", "stars"])
    fallback_date = (today or date.today()).isoformat()

    reviews, too_short = [], 0
    for i, row in df.iterrows():
        text = str(row[text_col]).strip()
        if len(text.split()) < min_words:
            too_short += 1
            continue
        reviews.append(
            {
                "review_id": f"row{i + 2}",  # matches the spreadsheet row number (row 1 is the header)
                "source": "csv_upload",
                "text": text,
                "rating": _parse_rating(row[rating_col]) if rating_col else None,
                "date": _parse_date(row[date_col], fallback_date) if date_col else fallback_date,
            }
        )

    notes = []
    if too_short:
        notes.append(f"Skipped {too_short} rows with fewer than {min_words} words.")
    if len(reviews) > max_rows:
        notes.append(f"Used the first {max_rows} of {len(reviews)} usable rows (demo limit).")
        reviews = reviews[:max_rows]
    if len(reviews) < min_rows:
        raise UploadError(f"Found {len(reviews)} usable rows. Sift needs at least {min_rows} to find themes.")
    if date_col is None:
        notes.append("No `date` column, so every row is dated today.")
    return reviews, notes


def num_themes_for(num_units: int, *, units_per_theme: int, min_themes: int, max_themes: int) -> int:
    """Scale the theme count to the data: ~1 theme per `units_per_theme` units, within bounds."""
    return max(min_themes, min(max_themes, round(num_units / units_per_theme)))


class DailyQuota:
    """Counts uploads per day across all visitors of this server process.

    In memory only, so it resets when the app restarts or sleeps: a speed bump, not a guarantee.
    The monthly spend limit on the API key is the real backstop.
    """

    def __init__(self, limit: int):
        self.limit = limit
        self._day: date | None = None
        self._used = 0
        self._lock = threading.Lock()

    def remaining(self, today: date) -> int | None:
        """None means no cap."""
        if self.limit <= 0:
            return None
        with self._lock:
            used = self._used if self._day == today else 0
        return max(self.limit - used, 0)

    def try_take(self, today: date) -> bool:
        """Reserve one upload for today. False when today's quota is used up."""
        if self.limit <= 0:
            return True
        with self._lock:
            if self._day != today:
                self._day, self._used = today, 0
            if self._used >= self.limit:
                return False
            self._used += 1
            return True


def run_upload_pipeline(
    client: anthropic.Anthropic,
    reviews: list[dict],
    on_progress: Callable[[str, float], None] = lambda step, fraction: None,
) -> tuple[list[dict], list[dict], np.ndarray]:
    """Enrich -> embed -> cluster -> name, all in memory. Returns (units, themes, embeddings)."""
    on_progress("Splitting and tagging feedback", 0.0)
    try:
        units = enrich_all(
            client,
            reviews,
            model=config.ENRICH_MODEL,
            product_areas=config.UPLOAD_PRODUCT_AREAS,
            cache_path=None,
            workers=config.ENRICH_WORKERS,
            on_progress=lambda done, total: on_progress("Splitting and tagging feedback", 0.8 * done / total),
        )
    except SystemExit as e:  # enrich_all exits on a bad API key, which suits the CLI but not the app
        raise UploadError(str(e)) from e
    if len(units) < config.UPLOAD_MIN_ROWS:
        raise UploadError(f"Only {len(units)} feedback points came out of this file, too few to find themes.")

    on_progress("Grouping into themes", 0.85)
    embeddings = embed_passages([u["summary"] for u in units], config.EMBED_MODEL)
    k = num_themes_for(
        len(units),
        units_per_theme=config.UPLOAD_UNITS_PER_THEME,
        min_themes=config.UPLOAD_MIN_THEMES,
        max_themes=config.UPLOAD_MAX_THEMES,
    )
    labels = cluster_units(embeddings, k)

    on_progress("Naming themes", 0.9)
    try:
        themes = name_clusters(
            client, units, labels, model=config.THEME_MODEL, samples_per_cluster=config.SAMPLES_PER_CLUSTER
        )
    except (LLMError, anthropic.APIError) as e:
        raise UploadError(f"Couldn't name the themes right now: {e}") from e
    for unit, label in zip(units, labels):
        unit["theme_id"] = int(label)
    on_progress("Done", 1.0)
    return units, themes, embeddings
