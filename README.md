# Sift

Sift turns messy app reviews into ranked, cited product themes. The demo analyzes public Google Play reviews of **CRED**, an Indian fintech app.

**Live demo:** https://siftt-ai.streamlit.app/

![Themes dashboard](docs/dashboard.jpg)

![Ask with citations](docs/ask.jpg)

![Try your data: themes from an uploaded CSV](docs/upload.jpg)

## What it does

1. **Fetches** public Play Store reviews and normalizes them to one schema. Reviewer names and photos are dropped.
2. **Splits and tags** each review into single-issue *feedback units*. One review often holds several issues. Each unit gets a type (complaint, request, praise or question), a sentiment, a product area, a one-line summary and a verbatim quote. This uses Claude Haiku with structured JSON output.
3. **Builds themes**: it embeds unit summaries, clusters them with k-means, and has Claude name each cluster inside a 2-level taxonomy (category → theme).
4. **Dashboard** (Streamlit): themes ranked by volume, % negative, average rating, a trend over time, and a drill-down to raw quotes.
5. **Ask**: answers questions in plain English using only retrieved feedback, with numbered citations. The rule is enforced in code: if an answer has no valid citation, Sift shows no answer.
6. **Try your data**: upload a CSV (a `text` column, optional `date` and `rating`) and the same pipeline runs live on it, in memory: themes and cited Ask for your own feedback in 1-2 minutes. A sample CSV is offered for anyone without one. It's capped at 200 rows, one upload per visit and 10 uploads a day, because it runs on the owner's API key.

## Why it exists

Product teams drown in unstructured feedback. Tools like Enterpret raised big rounds to solve this for enterprises. Sift is a small, explainable version of that pipeline, built as a portfolio project. See [DECISIONS.md](DECISIONS.md) for the trade-offs.

## How to run

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env          # then add your ANTHROPIC_API_KEY

# Offline pipeline (run once; results are saved to data/processed/)
python -m sift.pipeline all --limit 50   # cheap trial run first
python -m sift.pipeline all              # full run (~3,000 reviews)

# Dashboard
streamlit run app.py

# Tests (no API calls)
pytest
```

Pipeline steps can also run one at a time: `fetch`, `enrich`, `themes`. Enrichment is cached per review, so an interrupted run resumes without paying twice.

## Environment variables

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | Yes (pipeline + Ask) | — | Claude API access |
| `SIFT_APP_ID` | No | `com.dreamplug.androidapp` | Play Store app to analyze |
| `SIFT_APP_NAME` | No | `CRED` | Display name |
| `SIFT_REVIEW_COUNT` | No | `3000` | Reviews to fetch |
| `SIFT_NUM_CLUSTERS` | No | `20` | Number of themes |
| `SIFT_ENRICH_MODEL` / `SIFT_THEME_MODEL` / `SIFT_ASK_MODEL` | No | Haiku 5.5 / Opus 5.5 / Opus 5.5 | Model per step |
| `SIFT_ASK_SESSION_LIMIT` | No | `5` | Ask questions per browser session (0 = no cap) |
| `SIFT_UPLOAD_MAX_ROWS` | No | `200` | Rows analyzed per uploaded CSV |
| `SIFT_UPLOAD_DAILY_LIMIT` | No | `10` | Uploads per day across all visitors (0 = no cap) |

All settings are in `sift/config.py`.

On Streamlit Community Cloud, put `ANTHROPIC_API_KEY = "sk-ant-..."` at the top level of the app's Secrets (no `[section]` header) so it is exposed as an environment variable.

## Project layout

```
sift/
  fetch.py     # Play Store scrape + normalize
  enrich.py    # split + tag (Claude Haiku)
  embed.py     # local embeddings (fastembed)
  themes.py    # k-means + theme naming (Claude Opus)
  ask.py       # retrieval + cited answers
  upload.py    # "Try your data": CSV parsing, caps, in-memory pipeline
  llm.py       # one helper for all Claude calls
  pipeline.py  # CLI entry point
app.py         # Streamlit dashboard
tests/         # pure-logic tests
```

## Roadmap (v2)

- More sources: Zendesk tickets, App Store, CSV upload
- Taxonomy editor: rename, merge and move themes in the UI
- New-theme detection: re-cluster poorly fitting units and propose new themes for approval
- Account context: join plan/ARR from a CRM export, and rank themes by revenue at risk
- Weekly Slack digest of top movers
