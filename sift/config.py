"""All tunable settings in one place. Override any of them with env vars (see .env.example)."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"

# Each example app has its own data/<slug>/ folder (see sift/apps.py). These CRED paths
# are kept for the Streamlit app, which only shows CRED.
CRED_DIR = DATA_DIR / "cred"
RAW_REVIEWS_PATH = CRED_DIR / "raw" / "reviews.jsonl"
ENRICH_CACHE_PATH = CRED_DIR / "cache" / "enriched.jsonl"
UNITS_PATH = CRED_DIR / "processed" / "units.json"
THEMES_PATH = CRED_DIR / "processed" / "themes.json"
EMBEDDINGS_PATH = CRED_DIR / "processed" / "embeddings.npy"
SAMPLE_CSV_PATH = DATA_DIR / "sample_feedback.csv"  # made-up feedback offered on the "Try your data" tab

# Source: public Google Play reviews. Which apps, and how many reviews each: sift/apps.py.
APP_NAME = os.getenv("SIFT_APP_NAME", "CRED")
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

# "Try your data": visitors upload a CSV and the pipeline runs on it live, on the owner's API key.
UPLOAD_MAX_ROWS = int(os.getenv("SIFT_UPLOAD_MAX_ROWS", "200"))  # ~$0.20-0.30 per full upload
UPLOAD_MIN_ROWS = int(os.getenv("SIFT_UPLOAD_MIN_ROWS", "10"))  # fewer can't form meaningful themes
UPLOAD_MAX_BYTES = int(os.getenv("SIFT_UPLOAD_MAX_BYTES", str(2 * 1024 * 1024)))
UPLOAD_DAILY_LIMIT = int(os.getenv("SIFT_UPLOAD_DAILY_LIMIT", "10"))  # across all visitors; 0 = no cap
UPLOAD_UNITS_PER_THEME = int(os.getenv("SIFT_UPLOAD_UNITS_PER_THEME", "25"))
UPLOAD_MIN_THEMES = int(os.getenv("SIFT_UPLOAD_MIN_THEMES", "4"))
UPLOAD_MAX_THEMES = int(os.getenv("SIFT_UPLOAD_MAX_THEMES", "10"))
# Generic areas for any product (the PRODUCT_AREAS above are tuned for fintech).
UPLOAD_PRODUCT_AREAS = [
    "pricing_billing",
    "performance_reliability",
    "ui_ux",
    "features",
    "onboarding",
    "customer_support",
    "account_security",
    "other",
]

# Web API (api/). Limits are per client IP per day, plus a global daily cap, all in memory.
ASK_DAILY_LIMIT = int(os.getenv("SIFT_ASK_DAILY_LIMIT", "60"))  # across all visitors; 0 = no cap
UPLOAD_CLIENT_DAILY_LIMIT = int(os.getenv("SIFT_UPLOAD_CLIENT_DAILY_LIMIT", "1"))
UPLOAD_JOBS_KEPT = int(os.getenv("SIFT_UPLOAD_JOBS_KEPT", "20"))  # finished uploads held in memory
WEB_DIST_DIR = ROOT_DIR / "web" / "dist"  # built front end, served by the API when present (local/Docker)
# Front-end origins allowed to call the API from another domain, comma-separated, e.g. https://sift-web.onrender.com
CORS_ORIGINS = [o.strip() for o in os.getenv("SIFT_CORS_ORIGINS", "").split(",") if o.strip()]
# Or a pattern, for hosts that add a random suffix to the site's name (see render.yaml).
CORS_ORIGIN_REGEX = os.getenv("SIFT_CORS_ORIGIN_REGEX") or None
