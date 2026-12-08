# Sift

Sift turns messy app reviews into ranked, cited product themes. The demo analyzes public Google Play reviews of five Indian consumer apps: **CRED**, **Paytm** and **Google Pay** (fintech), and **Zomato** and **Swiggy** (food delivery).

**Live demo:** https://sift-web-1cqw.onrender.com/

_Ask and uploads run on a free server that sleeps when idle, so the first question after a quiet spell can take about a minute. The original Streamlit version (CRED only) is still at https://siftt-ai.streamlit.app/._

![Example dashboard: Zomato KPIs, categories and signals](docs/dashboard.jpg)

![Themes ranked by volume, with trend and quotes](docs/themes.jpg)

![Ask with citations](docs/ask.jpg)

![Try your own data: CSV upload](docs/upload.jpg)

## What it does

1. **Fetches** public Play Store reviews and normalizes them to one schema. Reviewer names and photos are dropped.
2. **Splits and tags** each review into single-issue *feedback units*. One review often holds several issues. Each unit gets a type (complaint, request, praise or question), a sentiment, a product area, a one-line summary and a verbatim quote. This uses Claude Haiku with structured JSON output.
3. **Builds themes**: it embeds unit summaries, clusters them with k-means, and has Claude name each cluster inside a 2-level taxonomy (category → theme).
4. **Dashboard** (React web app, `web/`): pick an example app, then see headline signals (biggest complaint, rising complaint, top praise), themes ranked by volume, % negative, a trend over time, and a drill-down to raw quotes.
5. **Ask**: answers questions in plain English using only retrieved feedback, with numbered citations. The rule is enforced in code: if an answer has no valid citation, Sift shows no answer.
6. **Try your data**: upload a CSV (a `text` column, optional `date` and `rating`) and the same pipeline runs live on it, in memory: themes and cited Ask for your own feedback in 1-2 minutes. A sample CSV is offered for anyone without one. It's capped at 200 rows, one upload per visitor per day and 10 uploads a day overall, because it runs on the owner's API key.

## Why it exists

Product teams drown in unstructured feedback. Tools like Enterpret raised big rounds to solve this for enterprises. Sift is a small, explainable version of that pipeline, built as a portfolio project. See [DECISIONS.md](DECISIONS.md) for the trade-offs.

## How to run

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env          # then add your ANTHROPIC_API_KEY

# Offline pipeline, per app (results are saved to data/<app>/processed/; apps are listed in sift/apps.py)
python -m sift.pipeline all --app paytm --limit 50   # cheap trial run first
python -m sift.pipeline all --app paytm              # full run (1,500 reviews, about $1-1.50)

# Web app: API + front end in two terminals
uvicorn api.main:app --reload --port 8000
cd web && npm install && npm run dev                # http://localhost:5173 (proxies /api to :8000)

# Or the production setup in one process: build the front end, and the API serves it
cd web && npm run build && cd .. && uvicorn api.main:app --port 8000   # http://localhost:8000

# Original Streamlit dashboard (CRED only)
streamlit run app.py

# Tests (no API calls)
pytest
```

Pipeline steps can also run one at a time: `fetch`, `enrich`, `themes`. Enrichment is cached per review, so an interrupted run resumes without paying twice.

**Deploy (Render, free):** `render.yaml` defines two services: a static site (`web/`, with every dashboard baked in as JSON by `python -m scripts.export_static`) and a small API (`api/`) used only by Ask and uploads. The API's `ANTHROPIC_API_KEY` is set in the Render dashboard. Pushes to `main` deploy automatically. The free API sleeps after 15 idle minutes; the page pings it on load so it's usually awake by the time someone asks a question.

**Docker** (optional, one container with both): `docker build -t sift .` then `docker run -p 7860:7860 -e ANTHROPIC_API_KEY=... sift`.

## Environment variables

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | Yes (pipeline + Ask) | — | Claude API access |
| `SIFT_APP_NAME` | No | `CRED` | Display name in the Streamlit app |
| `SIFT_ENRICH_MODEL` / `SIFT_THEME_MODEL` / `SIFT_ASK_MODEL` | No | Haiku 5.5 / Opus 5.5 / Opus 5.5 | Model per step |
| `SIFT_ASK_SESSION_LIMIT` | No | `5` | Ask questions per visitor (Streamlit: per session; web app: per IP per day). 0 = no cap |
| `SIFT_ASK_DAILY_LIMIT` | No | `60` | Ask questions per day across all visitors (web app) |
| `SIFT_UPLOAD_MAX_ROWS` | No | `200` | Rows analyzed per uploaded CSV |
| `SIFT_UPLOAD_DAILY_LIMIT` | No | `10` | Uploads per day across all visitors (0 = no cap) |
| `SIFT_UPLOAD_CLIENT_DAILY_LIMIT` | No | `1` | Uploads per visitor IP per day (web app) |
| `SIFT_CORS_ORIGINS` / `SIFT_CORS_ORIGIN_REGEX` | No | — | Front-end origins allowed to call the API from another domain |
| `VITE_API_URL` | No (front-end build) | same origin | API address when it's on another domain |

All settings are in `sift/config.py`; which apps are analysed, and how many reviews each, is in `sift/apps.py`.

On Streamlit Community Cloud, put `ANTHROPIC_API_KEY = "sk-ant-..."` at the top level of the app's Secrets (no `[section]` header) so it is exposed as an environment variable.

## Project layout

```
sift/
  apps.py      # the example apps, their Play Store ids and data folders
  views.py     # shapes data for the dashboard (KPIs, signals, theme detail)
  fetch.py     # Play Store scrape + normalize
  enrich.py    # split + tag (Claude Haiku)
  embed.py     # local embeddings (fastembed)
  themes.py    # k-means + theme naming (Claude Opus)
  ask.py       # retrieval + cited answers
  upload.py    # "Try your data": CSV parsing, caps, in-memory pipeline
  llm.py       # one helper for all Claude calls
  pipeline.py  # CLI entry point
api/           # FastAPI backend: dashboards, Ask, uploads with progress, usage caps
web/           # React + Vite + Tailwind front end
data/<app>/    # per-app data; processed/ is committed
app.py         # original Streamlit dashboard (CRED)
Dockerfile     # one container: built front end + API
tests/         # pure-logic and API tests (front end: cd web && npm test)
render.yaml    # Render deploy: static site + API
```

## Roadmap (v2)

- More sources: Zendesk tickets, App Store
- Taxonomy editor: rename, merge and move themes in the UI
- New-theme detection: re-cluster poorly fitting units and propose new themes for approval
- Account context: join plan/ARR from a CRM export, and rank themes by revenue at risk
- Weekly Slack digest of top movers
