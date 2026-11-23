"""Run the offline pipeline: fetch -> enrich -> themes.

Usage:
    python -m sift.pipeline fetch      # scrape reviews
    python -m sift.pipeline enrich     # split + tag with Claude (cached, resumable)
    python -m sift.pipeline themes     # embed, cluster, name themes
    python -m sift.pipeline all        # everything
    python -m sift.pipeline all --limit 50   # small trial run
"""

import argparse

import numpy as np

from sift import config
from sift.embed import embed_passages
from sift.enrich import enrich_all
from sift.fetch import fetch_reviews
from sift.io import read_json, read_jsonl, write_json, write_jsonl
from sift.llm import get_client
from sift.themes import cluster_units, name_clusters


def step_fetch(limit: int | None) -> None:
    count = limit or config.REVIEW_COUNT
    print(f"Fetching {count} {config.APP_NAME} reviews...")
    reviews = fetch_reviews(
        config.APP_ID, count, config.REVIEW_LANG, config.REVIEW_COUNTRY, config.MIN_REVIEW_WORDS
    )
    write_jsonl(config.RAW_REVIEWS_PATH, reviews)
    print(f"Saved {len(reviews)} reviews to {config.RAW_REVIEWS_PATH}")


def step_enrich(limit: int | None) -> None:
    reviews = read_jsonl(config.RAW_REVIEWS_PATH)
    if not reviews:
        raise SystemExit("No reviews found. Run `python -m sift.pipeline fetch` first.")
    reviews = reviews[:limit] if limit else reviews
    print(f"Enriching {len(reviews)} reviews with {config.ENRICH_MODEL}...")
    units = enrich_all(
        get_client(),
        reviews,
        model=config.ENRICH_MODEL,
        product_areas=config.PRODUCT_AREAS,
        cache_path=config.ENRICH_CACHE_PATH,
        workers=config.ENRICH_WORKERS,
    )
    write_json(config.UNITS_PATH, units)
    print(f"Saved {len(units)} feedback units from {len(reviews)} reviews to {config.UNITS_PATH}")


def step_themes() -> None:
    units = read_json(config.UNITS_PATH)
    if not units:
        raise SystemExit("No feedback units. Run the enrich step first.")

    print(f"Embedding {len(units)} units with {config.EMBED_MODEL}...")
    embeddings = embed_passages([u["summary"] for u in units], config.EMBED_MODEL)

    print(f"Clustering into {config.NUM_CLUSTERS} themes and naming them with {config.THEME_MODEL}...")
    labels = cluster_units(embeddings, config.NUM_CLUSTERS)
    themes = name_clusters(
        get_client(), units, labels, model=config.THEME_MODEL, samples_per_cluster=config.SAMPLES_PER_CLUSTER
    )

    for unit, label in zip(units, labels):
        unit["theme_id"] = int(label)
    write_json(config.UNITS_PATH, units)
    write_json(config.THEMES_PATH, themes)
    config.EMBEDDINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    np.save(config.EMBEDDINGS_PATH, embeddings)
    print(f"Saved {len(themes)} themes to {config.THEMES_PATH}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Sift offline pipeline")
    parser.add_argument("step", choices=["fetch", "enrich", "themes", "all"])
    parser.add_argument("--limit", type=int, help="process only N reviews (for trial runs)")
    args = parser.parse_args()

    if args.step in ("fetch", "all"):
        step_fetch(args.limit)
    if args.step in ("enrich", "all"):
        step_enrich(args.limit)
    if args.step in ("themes", "all"):
        step_themes()


if __name__ == "__main__":
    main()
