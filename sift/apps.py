"""The example apps Sift analyses, and where each one's data lives.

Each app gets its own folder: data/<slug>/{raw,cache,processed}. Raw and cache stay local
(gitignored); processed is committed so the deployed site runs without re-processing.
"""

from dataclasses import dataclass
from pathlib import Path

from sift.config import DATA_DIR, PRODUCT_AREAS

# Tag vocabularies per domain. The enrich step picks one area per feedback unit.
FINTECH_AREAS = PRODUCT_AREAS  # the original CRED list in config.py
FOOD_DELIVERY_AREAS = [
    "delivery_time",
    "order_accuracy",
    "food_quality",
    "pricing_fees",
    "refunds_cancellations",
    "offers_membership",
    "delivery_partner",
    "restaurant_availability",
    "app_performance",
    "ui_ux",
    "customer_support",
    "payments",
    "other",
]


@dataclass(frozen=True)
class AppSpec:
    slug: str  # folder name and URL id
    name: str
    play_id: str  # Google Play package id
    category: str  # shown on the example card
    product_areas: list[str]
    review_count: int
    num_clusters: int

    @property
    def dir(self) -> Path:
        return DATA_DIR / self.slug

    @property
    def raw_path(self) -> Path:
        return self.dir / "raw" / "reviews.jsonl"

    @property
    def cache_path(self) -> Path:
        return self.dir / "cache" / "enriched.jsonl"

    @property
    def units_path(self) -> Path:
        return self.dir / "processed" / "units.json"

    @property
    def themes_path(self) -> Path:
        return self.dir / "processed" / "themes.json"

    @property
    def embeddings_path(self) -> Path:
        return self.dir / "processed" / "embeddings.npy"

    @property
    def processed_paths(self) -> list[Path]:
        return [self.units_path, self.themes_path, self.embeddings_path]


# Display order on the site. CRED keeps its original 3,000-review run and 20 themes;
# the others use 1,500 reviews (about $1-1.50 each) and 15 themes.
APPS: list[AppSpec] = [
    AppSpec("cred", "CRED", "com.dreamplug.androidapp", "Fintech · credit card bills", FINTECH_AREAS, 3000, 20),
    AppSpec("paytm", "Paytm", "net.one97.paytm", "Fintech · payments", FINTECH_AREAS, 1500, 15),
    AppSpec("gpay", "Google Pay", "com.google.android.apps.nbu.paisa.user", "Fintech · UPI", FINTECH_AREAS, 1500, 15),
    AppSpec("zomato", "Zomato", "com.application.zomato", "Food delivery", FOOD_DELIVERY_AREAS, 1500, 15),
    AppSpec("swiggy", "Swiggy", "in.swiggy.android", "Food delivery", FOOD_DELIVERY_AREAS, 1500, 15),
]
APPS_BY_SLUG = {a.slug: a for a in APPS}


def get_app(slug: str) -> AppSpec:
    """Look up an app by slug; raises KeyError with the valid slugs listed."""
    try:
        return APPS_BY_SLUG[slug]
    except KeyError:
        raise KeyError(f"Unknown app '{slug}'. Known apps: {', '.join(APPS_BY_SLUG)}") from None


def available_apps() -> list[AppSpec]:
    """Apps whose processed data exists, so the site only lists what it can show."""
    return [a for a in APPS if all(p.exists() for p in a.processed_paths)]
