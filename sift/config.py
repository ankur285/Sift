"""All tunable settings in one place. Override any of them with env vars (see .env.example)."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"

# Raw + cache stay local (gitignored); processed files are committed so the
# deployed app runs without re-processing.
RAW_REVIEWS_PATH = DATA_DIR / "raw" / "reviews.jsonl"
ENRICH_CACHE_PATH = DATA_DIR / "cache" / "enriched.jsonl"
UNITS_PATH = DATA_DIR / "processed" / "units.json"
THEMES_PATH = DATA_DIR / "processed" / "themes.json"
EMBEDDINGS_PATH = DATA_DIR / "processed" / "embeddings.npy"

# Source: public Google Play reviews.
APP_ID = os.getenv("SIFT_APP_ID", "com.dreamplug.androidapp")  # CRED
APP_NAME = os.getenv("SIFT_APP_NAME", "CRED")
REVIEW_COUNT = int(os.getenv("SIFT_REVIEW_COUNT", "3000"))
REVIEW_LANG = os.getenv("SIFT_REVIEW_LANG", "en")
REVIEW_COUNTRY = os.getenv("SIFT_REVIEW_COUNTRY", "in")
MIN_REVIEW_WORDS = int(os.getenv("SIFT_MIN_REVIEW_WORDS", "4"))

# Models.
ENRICH_MODEL = os.getenv("SIFT_ENRICH_MODEL", "claude-haiku-5-5")  # high volume, cheap
THEME_MODEL = os.getenv("SIFT_THEME_MODEL", "claude-opus-5-5")  # one call, quality matters
ASK_MODEL = os.getenv("SIFT_ASK_MODEL", "claude-opus-5-5")
EMBED_MODEL = os.getenv("SIFT_EMBED_MODEL", "BAAI/bge-small-en-v1.5")

# Pipeline knobs.
ENRICH_WORKERS = int(os.getenv("SIFT_ENRICH_WORKERS", "8"))
NUM_CLUSTERS = int(os.getenv("SIFT_NUM_CLUSTERS", "20"))
SAMPLES_PER_CLUSTER = int(os.getenv("SIFT_SAMPLES_PER_CLUSTER", "12"))
ASK_TOP_K = int(os.getenv("SIFT_ASK_TOP_K", "25"))
# Ask spends the owner's API credits on a public demo: cap questions per browser session. 0 = no cap.
ASK_SESSION_LIMIT = int(os.getenv("SIFT_ASK_SESSION_LIMIT", "5"))

# Product areas the tagger may choose from. Tuned for a fintech app; edit for another app.
PRODUCT_AREAS = [
    "payments",
    "credit_card_bill",
    "upi",
    "rewards_cashback",
    "loans_credit",
    "account_kyc",
    "app_performance",
    "ui_ux",
    "customer_support",
    "security_fraud",
    "other",
]
