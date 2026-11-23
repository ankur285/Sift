"""Step 1: pull public Play Store reviews and normalize them to one schema."""

from google_play_scraper import Sort, reviews

PAGE_SIZE = 200  # max the scraper returns per request


def normalize_review(raw: dict, min_words: int) -> dict | None:
    """Map a scraped review to Sift's schema. Drops reviewer name/photo on purpose (no PII).

    Returns None for reviews too short to carry a usable issue (e.g. "good app").
    """
    text = (raw.get("content") or "").strip()
    if len(text.split()) < min_words:
        return None
    return {
        "review_id": raw["reviewId"],
        "source": "play_store",
        "text": text,
        "rating": raw["score"],
        "date": raw["at"].date().isoformat(),
        "app_version": raw.get("appVersion"),
    }


def fetch_reviews(app_id: str, count: int, lang: str, country: str, min_words: int) -> list[dict]:
    """Fetch up to `count` usable reviews, newest first."""
    usable: list[dict] = []
    token = None
    while len(usable) < count:
        batch, token = reviews(
            app_id,
            lang=lang,
            country=country,
            sort=Sort.NEWEST,
            count=PAGE_SIZE,
            continuation_token=token,
        )
        if not batch:
            break
        usable.extend(r for r in (normalize_review(raw, min_words) for raw in batch) if r)
        print(f"  fetched {len(usable)} usable reviews so far")
        if token is None:
            break
    return usable[:count]
