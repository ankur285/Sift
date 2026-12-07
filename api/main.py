"""Sift web API. Run locally: uvicorn api.main:app --reload --port 8000

Serves the example apps' dashboards, cited Ask answers and live CSV uploads, plus the built
front end (web/dist) so the whole site runs as one process in one container.
"""

import logging
import os
from datetime import date

import anthropic
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from sift import config
from sift.apps import AppSpec, available_apps, get_app
from sift.ask import answer_question, retrieve
from sift.embed import embed_query
from sift.llm import LLMError, get_client
from sift.upload import UploadError, parse_feedback_csv, run_upload_pipeline
from sift.views import ask_payload, theme_detail

from api.jobs import JobStore
from api.limits import ClientQuota
from api.store import Store

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("sift.api")

app = FastAPI(title="Sift API")
if config.CORS_ORIGINS or config.CORS_ORIGIN_REGEX:  # the static front end lives on another domain in production
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.CORS_ORIGINS,
        allow_origin_regex=config.CORS_ORIGIN_REGEX,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )
store = Store()
jobs = JobStore(keep=config.UPLOAD_JOBS_KEPT)
ask_quota = ClientQuota(per_client=config.ASK_SESSION_LIMIT, total=config.ASK_DAILY_LIMIT)
upload_quota = ClientQuota(per_client=config.UPLOAD_CLIENT_DAILY_LIMIT, total=config.UPLOAD_DAILY_LIMIT)


def client_id(request: Request) -> str:
    """Visitor's IP. Hosts like Hugging Face sit behind a proxy that puts it in X-Forwarded-For."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def app_or_404(slug: str) -> AppSpec:
    try:
        spec = get_app(slug)
    except KeyError as e:
        raise HTTPException(404, str(e)) from None
    if spec not in available_apps():
        raise HTTPException(404, f"No processed data for '{slug}' yet.")
    return spec


def require_api_key() -> None:
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise HTTPException(503, "This server has no ANTHROPIC_API_KEY, so Ask and uploads are off.")


@app.get("/api/health")
def health() -> dict:
    """Cheap ping. The front end calls it on page load so a sleeping free-tier server starts waking early."""
    return {"ok": True}


# ---- Example apps -------------------------------------------------------------------------------


@app.get("/api/apps")
def list_apps() -> list[dict]:
    """One card per example app: enough for the picker without loading every dashboard."""
    cards = []
    for spec in available_apps():
        ov = store.get(spec).overview
        top = next((s for s in ov["signals"] if s["kind"] == "biggest"), None)
        top_name = next((t["name"] for t in ov["themes"] if top and t["id"] == top["theme_id"]), None)
        cards.append(
            {"slug": spec.slug, "name": spec.name, "category": spec.category, "kpis": ov["kpis"], "top_complaint": top_name}
        )
    return cards


@app.get("/api/apps/{slug}/overview")
def app_overview(slug: str) -> dict:
    spec = app_or_404(slug)
    return {"slug": spec.slug, "name": spec.name, "category": spec.category, **store.get(spec).overview}


@app.get("/api/apps/{slug}/themes/{theme_id}")
def app_theme(slug: str, theme_id: int) -> dict:
    data = store.get(app_or_404(slug))
    try:
        return theme_detail(data.units, data.themes, theme_id)
    except KeyError:
        raise HTTPException(404, f"No theme {theme_id} in {slug}.") from None


# ---- Ask ----------------------------------------------------------------------------------------


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=300)


@app.get("/api/ask/limit")
def ask_limit(request: Request) -> dict:
    return {"left": ask_quota.remaining(client_id(request), date.today()), "limit": config.ASK_SESSION_LIMIT}


@app.post("/api/apps/{slug}/ask")
def ask(slug: str, body: AskRequest, request: Request) -> dict:
    spec = app_or_404(slug)
    require_api_key()
    client, today = client_id(request), date.today()
    if not ask_quota.try_take(client, today):
        raise HTTPException(429, "You've used today's questions. Thanks for trying Sift! The dashboards are still open.")
    data = store.get(spec)
    question = body.question.strip()
    excerpts = retrieve(embed_query(question, config.EMBED_MODEL), data.embeddings, data.records, config.ASK_TOP_K)
    try:
        result = answer_question(get_client(), question, excerpts, model=config.ASK_MODEL)
    except (LLMError, anthropic.APIError) as e:
        log.warning("ask failed for %s: %s", slug, e)
        raise HTTPException(502, "Couldn't get an answer right now. Please try again in a minute.") from None
    return {**ask_payload(question, result), "left": ask_quota.remaining(client, today)}


# ---- Try your data ------------------------------------------------------------------------------


@app.get("/api/upload/limit")
def upload_limit(request: Request) -> dict:
    return {"left": upload_quota.remaining(client_id(request), date.today()), "max_rows": config.UPLOAD_MAX_ROWS}


@app.post("/api/upload", status_code=202)
async def upload(request: Request, file: UploadFile = File(...)) -> dict:
    """Validate the CSV for free, then start the paid pipeline. Poll GET /api/upload/{id} for progress."""
    require_api_key()
    raw = await file.read(config.UPLOAD_MAX_BYTES + 1)  # read one byte past the cap so oversize is detected
    try:
        reviews, notes = parse_feedback_csv(
            raw,
            max_rows=config.UPLOAD_MAX_ROWS,
            min_rows=config.UPLOAD_MIN_ROWS,
            max_bytes=config.UPLOAD_MAX_BYTES,
            min_words=config.MIN_REVIEW_WORDS,
        )
    except UploadError as e:  # a bad file doesn't use up the upload
        raise HTTPException(400, str(e)) from None
    if not upload_quota.try_take(client_id(request), date.today()):
        raise HTTPException(429, "You've used today's upload, or today's demo uploads are all used up. Please come back tomorrow.")
    job = jobs.start(lambda on_progress: run_upload_pipeline(get_client(), reviews, on_progress=on_progress))
    return {"id": job.id, "rows": len(reviews), "notes": notes}


@app.get("/api/upload/{job_id}")
def upload_status(job_id: str) -> dict:
    job = jobs.get(job_id)
    if job is None:
        raise HTTPException(404, "Upload not found. It may have expired; results are kept only briefly.")
    return job.public()


# ---- Front end ----------------------------------------------------------------------------------
# Mounted last so /api routes win. Only present after `npm run build` in web/.

if config.WEB_DIST_DIR.exists():
    app.mount("/assets", StaticFiles(directory=config.WEB_DIST_DIR / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def front_end(path: str) -> FileResponse:
        file = (config.WEB_DIST_DIR / path).resolve()
        if path and file.is_file() and config.WEB_DIST_DIR.resolve() in file.parents:
            return FileResponse(file)  # e.g. sample_feedback.csv, favicon
        return FileResponse(config.WEB_DIST_DIR / "index.html")
