# HANDOFF: Sift

Read this first if you are a fresh session with no chat history. Also read `README.md` (user-facing overview) and `DECISIONS.md` (why things are the way they are).

_Last updated: 2026-12-07._

## What it is

Sift turns public Google Play reviews into ranked, cited product themes. Examples: CRED, Paytm, Google Pay (fintech), Zomato, Swiggy (food delivery); the app list is in `sift/apps.py`. It's a portfolio project for a product consultant moving into PM, so the goal is a working demo they can explain in interviews, not clever code. Keep the MVP thin.

- Repo: https://github.com/ankur285/Sift (public)
- Live app: https://siftt-ai.streamlit.app/ (Streamlit Community Cloud, deploys from `main`, CRED only)
- New web app (branch `feat/web-redesign`): https://sift-web-1cqw.onrender.com/ (static site) + https://sift-api-a9r1.onrender.com (API, Ask and uploads only). Both free on Render, created from `render.yaml` via the public repo URL, so there's **no auto-deploy**: after pushing, use Manual Deploy on each changed service (or Manual sync on the Blueprint).

## Stack

- Python 3.14 (developed on Windows), pinned deps in `requirements.txt`
- Claude API via `anthropic` SDK: Haiku 5.5 for bulk split/tag, Opus 5.5 for theme naming and Ask
- `fastembed` (local embeddings, `BAAI/bge-small-en-v1.5`), `scikit-learn` k-means
- `google-play-scraper` for ingest
- Streamlit dashboard (`app.py`), pytest

## How it works

Offline pipeline (run once, outputs committed) → static dashboard + one live LLM feature.

All steps take `--app <slug>` (default `cred`); each app has its own `data/<slug>/` folder.

1. `fetch`: scrape reviews → `data/<slug>/raw/reviews.jsonl` (gitignored)
2. `enrich`: Claude splits each review into single-issue units and tags them. Cached per review in `data/<slug>/cache/` (gitignored) → `data/<slug>/processed/units.json`
3. `themes`: embed + k-means + Claude names clusters → `data/<slug>/processed/themes.json`, `embeddings.npy`
4. `api/main.py` serves overviews, theme details, Ask and uploads (`sift/views.py` shapes the data); `web/` is the React front end. `app.py` (Streamlit) still reads CRED's data.

Code map: `sift/fetch.py`, `enrich.py`, `embed.py`, `themes.py`, `ask.py`, `llm.py` (single Claude helper), `config.py` (all settings/env vars), `pipeline.py` (CLI), `io.py`.

## Install and run

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # locally; in the cloud set env vars instead

pytest                           # 80 tests, no API calls, no key needed
uvicorn api.main:app --reload --port 8000   # API; then in web/: npm run dev
streamlit run app.py             # dashboard works without a key; Ask needs ANTHROPIC_API_KEY

# Pipeline (costs money, needs network to Play Store + Anthropic):
python -m sift.pipeline all --app paytm --limit 50   # trial
python -m sift.pipeline all --app paytm              # full run, ~$1-1.50 for 1,500 reviews
```

Cloud-session notes:
- `data/<slug>/raw/` and `data/<slug>/cache/` are **not in the repo**. Re-running `enrich` from scratch means a fresh `fetch` plus a paid enrich run. Don't do a full paid run without asking the user first.
- First use of embeddings downloads the fastembed model from Hugging Face (needs network).
- Streamlit Cloud pushes its own commits (e.g. `.devcontainer/`). Run `git pull --rebase` before pushing.

## Done

- Full pipeline built and run on 2,979 CRED reviews → 6,044 feedback units (12 non-verbatim quotes removed), 20 themes (committed in `data/processed/`)
- Dashboard: KPIs, themes table, trend, drill-down to quotes, filters
- Ask: cited answers; "no citation, no answer" enforced in code
- Try your data: CSV upload runs the pipeline live, in memory (`sift/upload.py`), capped at 200 rows, 1 upload/session, 10/day
- Ask capped per browser session (`SIFT_ASK_SESSION_LIMIT`, default 5); reruns reuse the stored answer instead of re-calling Claude
- Deployed and verified in the browser (both tabs work, Ask returns cited answers)
- README with live link + screenshots (`docs/`); DECISIONS.md incl. known limitations

## In progress

Web redesign on branch `feat/web-redesign` (not merged, not pushed):
- Done: React front end (design approved), FastAPI backend, 5 example apps, deployed on Render and verified live (dashboards, a real Ask, a real upload within the 512 MB free memory).
- Next: owner review of the live site, new screenshots, merge to `main`, switch the README link from Streamlit.
- After changing data: `python -m scripts.export_static` to refresh `web/public/data/`.

## Next tasks (priority order)

1. **New-theme detection (v2).** Flag units far from any centroid and propose new themes for approval. See the K-means vs HDBSCAN and re-clustering notes in DECISIONS.md: don't re-cluster from scratch, it reshuffles every theme.

Owner action (not code): set a monthly spend limit on the Anthropic key (console → Settings → Limits). DECISIONS.md already names this as the mitigation for public Ask.

## Known issues

- Upload caps (1 per session, 10/day) live in memory: a refresh or app restart resets them. The spend limit on the key is the backstop.
- Ask's per-session cap resets on a new tab or refresh, and there's no auth. The spend limit on the key is the real backstop.
- Date-range KPI text truncates on narrow screens ("25 May – 22 N…"). Cosmetic.
- K-means forces every unit into a theme, so there is no "other/noise" bucket.

## Environment variables (names only)

Required:
- `ANTHROPIC_API_KEY`: pipeline steps `enrich`/`themes` and the Ask tab. On Streamlit Cloud it must be a top-level secret, because the app reads it with `os.getenv`.

Optional (defaults in `sift/config.py`):
- `SIFT_APP_NAME` (Streamlit only)
- `SIFT_REVIEW_LANG`, `SIFT_REVIEW_COUNTRY`, `SIFT_MIN_REVIEW_WORDS`
- `SIFT_ENRICH_MODEL`, `SIFT_THEME_MODEL`, `SIFT_ASK_MODEL`, `SIFT_EMBED_MODEL`
- `SIFT_ENRICH_WORKERS`, `SIFT_NUM_CLUSTERS`, `SIFT_SAMPLES_PER_CLUSTER`, `SIFT_ASK_TOP_K`, `SIFT_ASK_SESSION_LIMIT`, `SIFT_ASK_DAILY_LIMIT`, `SIFT_UPLOAD_CLIENT_DAILY_LIMIT`

## Working agreements (from the owner)

- Short plan (3–7 bullets) before anything non-trivial; work on a branch for non-trivial changes.
- Small commits like `feat: ...`; don't force-push or rewrite history.
- Never commit secrets; config goes in env vars / `config.py`.
- Run `pytest` after changes and report results honestly.
- Log notable decisions in DECISIONS.md.
