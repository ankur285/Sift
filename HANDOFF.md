# HANDOFF: Sift

Read this first if you are a fresh session with no chat history. Also read `README.md` (user-facing overview) and `DECISIONS.md` (why things are the way they are).

_Last updated: 2026-11-30._

## What it is

Sift turns public Google Play reviews of **CRED** (an Indian fintech app) into ranked, cited product themes. It's a portfolio project for a product consultant moving into PM, so the goal is a working demo they can explain in interviews, not clever code. Keep the MVP thin.

- Repo: https://github.com/ankur285/Sift (public)
- Live app: https://siftt-ai.streamlit.app/ (Streamlit Community Cloud, deploys from `main`)

## Stack

- Python 3.14 (developed on Windows), pinned deps in `requirements.txt`
- Claude API via `anthropic` SDK: Haiku 5.5 for bulk split/tag, Opus 5.5 for theme naming and Ask
- `fastembed` (local embeddings, `BAAI/bge-small-en-v1.5`), `scikit-learn` k-means
- `google-play-scraper` for ingest
- Streamlit dashboard (`app.py`), pytest

## How it works

Offline pipeline (run once, outputs committed) → static dashboard + one live LLM feature.

1. `fetch`: scrape reviews → `data/raw/reviews.jsonl` (gitignored)
2. `enrich`: Claude splits each review into single-issue units and tags them. Cached per review in `data/cache/` (gitignored) → `data/processed/units.json`
3. `themes`: embed + k-means + Claude names clusters → `data/processed/themes.json`, `embeddings.npy`
4. `app.py`: reads `data/processed/`; the **Ask** tab retrieves units and calls Claude live with enforced citations

Code map: `sift/fetch.py`, `enrich.py`, `embed.py`, `themes.py`, `ask.py`, `llm.py` (single Claude helper), `config.py` (all settings/env vars), `pipeline.py` (CLI), `io.py`.

## Install and run

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # locally; in the cloud set env vars instead

pytest                           # 26 tests, no API calls, no key needed
streamlit run app.py             # dashboard works without a key; Ask needs ANTHROPIC_API_KEY

# Pipeline (costs money, needs network to Play Store + Anthropic):
python -m sift.pipeline all --limit 50   # trial
python -m sift.pipeline all              # full run, ~$2-3
```

Cloud-session notes:
- `data/raw/` and `data/cache/` are **not in the repo**. Re-running `enrich` from scratch means a fresh `fetch` plus a paid enrich run. Don't do a full paid run without asking the user first.
- First use of embeddings downloads the fastembed model from Hugging Face (needs network).
- Streamlit Cloud pushes its own commits (e.g. `.devcontainer/`). Run `git pull --rebase` before pushing.

## Done

- Full pipeline built and run on 2,979 CRED reviews → 6,056 feedback units, 20 themes (committed in `data/processed/`)
- Dashboard: KPIs, themes table, trend, drill-down to quotes, filters
- Ask: cited answers; "no citation, no answer" enforced in code
- Deployed and verified in the browser (both tabs work, Ask returns cited answers)
- README with live link + screenshots (`docs/`); DECISIONS.md incl. known limitations

## In progress

Nothing half-done. The working tree was clean at handoff.

## Next tasks (priority order)

1. **Rate-limit Ask per session.** The demo is public and Ask spends the owner's API credits. Add a simple per-session cap in `app.py` (e.g. N questions per session via `st.session_state`, threshold in `config.py`), with a friendly message when hit. Add a test for the limit logic.
2. **Clean the committed data (owner, on the laptop).** The verbatim-quote check is built: `enrich` drops units whose quote isn't in the source review, cached units included. Run `python -m sift.pipeline enrich` and then `python -m sift.pipeline themes` on the laptop (it has `data/raw/` and the cache), then commit `data/processed/`. Enrich makes no new calls for cached reviews. `themes` re-runs embeddings and one theme-naming call.
3. **CSV upload source.** Let a visitor upload a CSV of feedback and run a small capped pipeline on it, so interviewers can try their own data. Watch cost: cap rows and reuse the rate limit.
4. **New-theme detection (v2).** Flag units far from any centroid and propose new themes for approval. See the K-means vs HDBSCAN note in DECISIONS.md.

Owner action (not code): set a monthly spend limit on the Anthropic key (console → Settings → Limits). DECISIONS.md already names this as the mitigation for public Ask.

## Known issues

- 18 of 6,056 committed quotes (0.3%) are not verbatim. The check that drops them exists, but `data/processed/` hasn't been regenerated yet (task 2).
- Ask has no rate limit or auth (task 1).
- Date-range KPI text truncates on narrow screens ("25 May – 22 N…"). Cosmetic.
- K-means forces every unit into a theme, so there is no "other/noise" bucket.

## Environment variables (names only)

Required:
- `ANTHROPIC_API_KEY`: pipeline steps `enrich`/`themes` and the Ask tab. On Streamlit Cloud it must be a top-level secret, because the app reads it with `os.getenv`.

Optional (defaults in `sift/config.py`):
- `SIFT_APP_ID`, `SIFT_APP_NAME`
- `SIFT_REVIEW_COUNT`, `SIFT_REVIEW_LANG`, `SIFT_REVIEW_COUNTRY`, `SIFT_MIN_REVIEW_WORDS`
- `SIFT_ENRICH_MODEL`, `SIFT_THEME_MODEL`, `SIFT_ASK_MODEL`, `SIFT_EMBED_MODEL`
- `SIFT_ENRICH_WORKERS`, `SIFT_NUM_CLUSTERS`, `SIFT_SAMPLES_PER_CLUSTER`, `SIFT_ASK_TOP_K`

## Working agreements (from the owner)

- Short plan (3–7 bullets) before anything non-trivial; work on a branch for non-trivial changes.
- Small commits like `feat: ...`; don't force-push or rewrite history.
- Never commit secrets; config goes in env vars / `config.py`.
- Run `pytest` after changes and report results honestly.
- Log notable decisions in DECISIONS.md.
