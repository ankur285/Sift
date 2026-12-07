"""Run the offline pipeline: fetch -> enrich -> themes.

Usage (--app is a slug from sift/apps.py; default cred):
    python -m sift.pipeline fetch --app paytm     # scrape reviews
    python -m sift.pipeline enrich --app paytm    # split + tag with Claude (cached, resumable)
    python -m sift.pipeline themes --app paytm    # embed, cluster, name themes
    python -m sift.pipeline all --app paytm       # everything
    python -m sift.pipeline all --app paytm --limit 50   # small trial run
"""

import argparse

import numpy as np

from sift import config
from sift.apps import APPS_BY_SLUG, AppSpec, get_app
from sift.embed import embed_passages
from sift.enrich import enrich_all
from sift.fetch import fetch_reviews
from sift.io import read_json, read_jsonl, write_json, write_jsonl
from sift.llm import get_client
from sift.themes import cluster_units, name_clusters


def step_fetch(app: AppSpec, limit: int | None) -> None:
    count = limit or app.review_count
    print(f"Fetching {count} {app.name} reviews...")
    reviews = fetch_reviews(app.play_id, count, config.REVIEW_LANG, config.REVIEW_COUNTRY, config.MIN_REVIEW_WORDS)
    write_jsonl(app.raw_path, reviews)
    print(f"Saved {len(reviews)} reviews to {app.raw_path}")


def step_enrich(app: AppSpec, limit: int | None) -> None:
    reviews = read_jsonl(app.raw_path)
    if not reviews:
        raise SystemExit(f"No reviews found. Run `python -m sift.pipeline fetch --app {app.slug}` first.")
    reviews = reviews[:limit] if limit else reviews
    print(f"Enriching {len(reviews)} reviews with {config.ENRICH_MODEL}...")
    units = enrich_all(
        get_client(),
        reviews,
        model=config.ENRICH_MODEL,
        product_areas=app.product_areas,
        cache_path=app.cache_path,
        workers=config.ENRICH_WORKERS,
    )
    write_json(app.units_path, units)
    print(f"Saved {len(units)} feedback units from {len(reviews)} reviews to {app.units_path}")


def step_themes(app: AppSpec) -> None:
    units = read_json(app.units_path)
    if not units:
        raise SystemExit("No feedback units. Run the enrich step first.")

    print(f"Embedding {len(units)} units with {config.EMBED_MODEL}...")
    embeddings = embed_passages([u["summary"] for u in units], config.EMBED_MODEL)

    print(f"Clustering into {app.num_clusters} themes and naming them with {config.THEME_MODEL}...")
    labels = cluster_units(embeddings, app.num_clusters)
    themes = name_clusters(
        get_client(), units, labels, model=config.THEME_MODEL, samples_per_cluster=config.SAMPLES_PER_CLUSTER
    )

    for unit, label in zip(units, labels):
        unit["theme_id"] = int(label)
    write_json(app.units_path, units)
    write_json(app.themes_path, themes)
    app.embeddings_path.parent.mkdir(parents=True, exist_ok=True)
    np.save(app.embeddings_path, embeddings)
    print(f"Saved {len(themes)} themes to {app.themes_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Sift offline pipeline")
    parser.add_argument("step", choices=["fetch", "enrich", "themes", "all"])
    parser.add_argument("--app", default="cred", choices=list(APPS_BY_SLUG), help="which app (see sift/apps.py)")
    parser.add_argument("--limit", type=int, help="process only N reviews (for trial runs)")
    args = parser.parse_args()
    app = get_app(args.app)

    if args.step in ("fetch", "all"):
        step_fetch(app, args.limit)
    if args.step in ("enrich", "all"):
        step_enrich(app, args.limit)
    if args.step in ("themes", "all"):
        step_themes(app)


if __name__ == "__main__":
    main()
