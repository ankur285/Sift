"""Step 2: split each review into single-issue feedback units and tag them.

One LLM call per review does both splitting and tagging (cheaper and simpler than two calls).
Results are cached per review, so a crashed or interrupted run resumes without re-paying.
"""

import re
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Literal

import anthropic
from pydantic import BaseModel, ValidationError

from sift.io import append_jsonl, read_jsonl
from sift.llm import LLMError, call_json

UNIT_TYPES = ["complaint", "request", "praise", "question"]
SENTIMENTS = ["negative", "neutral", "positive"]

SYSTEM_PROMPT = """You analyze app store reviews for a product team.

Split the review into feedback units. A unit is ONE distinct issue, request, compliment or question.
A review that mentions a failed payment and slow support is two units. A review with one point is one unit.
Ignore filler with no product signal ("I've used this app for years").

For each unit:
- type: complaint, request, praise or question
- sentiment: negative, neutral or positive
- product_area: the best match from the allowed list; use "other" if none fits
- summary: a neutral, specific one-line summary under 15 words, e.g. "Bill payment debited but not reflected on card"
- quote: the exact words from the review that support this unit, copied verbatim

If the review has no product signal at all, return an empty units list."""


class FeedbackUnit(BaseModel):
    type: Literal["complaint", "request", "praise", "question"]
    sentiment: Literal["negative", "neutral", "positive"]
    product_area: str
    summary: str
    quote: str


class EnrichedReview(BaseModel):
    units: list[FeedbackUnit]


def build_schema(product_areas: list[str]) -> dict:
    """JSON schema sent to Claude. Hand-written so it stays within what structured outputs supports."""
    unit = {
        "type": "object",
        "properties": {
            "type": {"type": "string", "enum": UNIT_TYPES},
            "sentiment": {"type": "string", "enum": SENTIMENTS},
            "product_area": {"type": "string", "enum": product_areas},
            "summary": {"type": "string"},
            "quote": {"type": "string"},
        },
        "required": ["type", "sentiment", "product_area", "summary", "quote"],
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {"units": {"type": "array", "items": unit}},
        "required": ["units"],
        "additionalProperties": False,
    }


def to_units(review: dict, payload: dict) -> list[dict]:
    """Validate the model's JSON and attach review metadata. Raises ValidationError on bad shape."""
    parsed = EnrichedReview.model_validate(payload)
    return [
        {
            "unit_id": f"{review['review_id']}#{i}",
            "review_id": review["review_id"],
            "date": review["date"],
            "rating": review["rating"],
            "source": review["source"],
            **unit.model_dump(),
        }
        for i, unit in enumerate(parsed.units)
    ]


def normalize_text(text: str) -> str:
    """Lowercase and collapse runs of whitespace, so line breaks and spacing don't break a match."""
    return re.sub(r"\s+", " ", text).strip().casefold()


def is_verbatim(quote: str, review_text: str) -> bool:
    """True if the quote appears word-for-word in the review (ignoring case and whitespace)."""
    quote = normalize_text(quote)
    return bool(quote) and quote in normalize_text(review_text)


def drop_unverified_quotes(reviews: list[dict], units: list[dict]) -> tuple[list[dict], list[dict]]:
    """Split units into (kept, dropped) by whether the quote is verbatim from its source review.

    The model sometimes stitches fragments into a "quote" that the customer never wrote.
    Showing that as a customer's words would break trust, so those units are dropped.
    """
    text_by_review = {r["review_id"]: r["text"] for r in reviews}
    kept, dropped = [], []
    for u in units:
        (kept if is_verbatim(u["quote"], text_by_review.get(u["review_id"], "")) else dropped).append(u)
    return kept, dropped


def review_prompt(review: dict) -> str:
    """Uploaded feedback may have no star rating; leave the attribute out rather than invent one."""
    rating = f' rating="{review["rating"]}/5"' if review.get("rating") is not None else ""
    return f"<review{rating}>\n{review['text']}\n</review>"


def enrich_review(client: anthropic.Anthropic, review: dict, model: str, schema: dict) -> list[dict]:
    payload = call_json(
        client,
        model=model,
        system=SYSTEM_PROMPT,
        user=review_prompt(review),
        schema=schema,
        effort="low",  # simple extraction; low effort keeps it fast and cheap
        max_tokens=4000,
    )
    return to_units(review, payload)


def enrich_all(
    client: anthropic.Anthropic,
    reviews: list[dict],
    *,
    model: str,
    product_areas: list[str],
    cache_path: Path | None,
    workers: int,
    on_progress: Callable[[int, int], None] | None = None,
) -> list[dict]:
    """Enrich every review not already in the cache. Returns all units, in review order.

    cache_path=None keeps everything in memory (visitor uploads must not be written to disk).
    on_progress(done, total) is called after each review, for a progress bar.
    """
    cache = {row["review_id"]: row["units"] for row in read_jsonl(cache_path)} if cache_path else {}
    todo = [r for r in reviews if r["review_id"] not in cache]
    print(f"  {len(cache)} reviews cached, {len(todo)} to enrich")

    schema = build_schema(product_areas)
    lock = threading.Lock()
    failures = 0

    def work(review: dict) -> tuple[dict, list[dict]]:
        return review, enrich_review(client, review, model, schema)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(work, r) for r in todo]
        for done, future in enumerate(as_completed(futures), start=1):
            try:
                review, units = future.result()
            except anthropic.AuthenticationError:
                pool.shutdown(cancel_futures=True)
                raise SystemExit("Anthropic API key missing or invalid. Set ANTHROPIC_API_KEY in .env.")
            except (LLMError, ValidationError, anthropic.APIError) as e:
                failures += 1
                print(f"  skipped a review: {e}")
                continue
            finally:
                if on_progress:
                    on_progress(done, len(todo))
            with lock:
                cache[review["review_id"]] = units
                if cache_path:
                    append_jsonl(cache_path, {"review_id": review["review_id"], "units": units})
            if done % 100 == 0:
                print(f"  enriched {done}/{len(todo)}")

    if failures:
        print(f"  {failures} reviews failed; re-run the step to retry them (cached ones are skipped)")
    # Checked on every run, cached units included, so older runs get cleaned up without new API calls.
    units = [u for r in reviews for u in cache.get(r["review_id"], [])]
    kept, dropped = drop_unverified_quotes(reviews, units)
    if dropped:
        print(f"  dropped {len(dropped)} of {len(units)} units whose quote isn't verbatim from the review")
    return kept
