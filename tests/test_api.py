"""API tests. Claude, embeddings and the upload pipeline are faked, so nothing here costs money.

Uses the committed CRED data in data/cred/processed.
"""

import functools

import numpy as np
import pytest
from fastapi.testclient import TestClient

import api.main as main
from api.jobs import JobStore
from api.limits import ClientQuota

SAMPLE_CSV = ("text,rating\n" + "\n".join(f"the app keeps crashing when I open it {i},1" for i in range(12))).encode()


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr(main, "ask_quota", ClientQuota(per_client=2, total=0))
    monkeypatch.setattr(main, "upload_quota", ClientQuota(per_client=1, total=0))
    jobs = JobStore(keep=5)
    jobs.start = functools.partial(jobs.start, background=False)  # run uploads inline
    monkeypatch.setattr(main, "jobs", jobs)
    monkeypatch.setattr(main, "embed_query", lambda q, model: np.ones(384, dtype=np.float32))
    monkeypatch.setattr(main, "get_client", lambda: None)
    return TestClient(main.app)


def test_lists_cred_with_card_fields(client):
    cards = client.get("/api/apps").json()
    cred = next(c for c in cards if c["slug"] == "cred")
    assert cred["name"] == "CRED"
    assert cred["kpis"]["reviews"] > 0
    assert cred["top_complaint"]


def test_overview_and_theme_detail(client):
    ov = client.get("/api/apps/cred/overview").json()
    assert ov["name"] == "CRED" and ov["themes"] and ov["categories"]
    first = ov["themes"][0]["id"]
    detail = client.get(f"/api/apps/cred/themes/{first}").json()
    assert detail["id"] == first and detail["quotes"] and detail["trend"]


def test_unknown_app_and_theme_are_404(client):
    assert client.get("/api/apps/nope/overview").status_code == 404
    assert client.get("/api/apps/cred/themes/9999").status_code == 404


def test_ask_returns_citations_and_counts_down_then_stops(client, monkeypatch):
    def fake_answer(_client, question, excerpts, *, model):
        return {"answer": "People mention cashback [1].", "citations": [(1, excerpts[0])]}

    monkeypatch.setattr(main, "answer_question", fake_answer)
    first = client.post("/api/apps/cred/ask", json={"question": "Why cashback?"}).json()
    assert first["citations"][0]["n"] == 1 and first["left"] == 1
    assert client.post("/api/apps/cred/ask", json={"question": "Again?"}).status_code == 200
    assert client.post("/api/apps/cred/ask", json={"question": "Third?"}).status_code == 429


def test_ask_without_api_key_is_503_and_does_not_use_quota(client, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    assert client.post("/api/apps/cred/ask", json={"question": "Why cashback?"}).status_code == 503
    assert client.get("/api/ask/limit").json()["left"] == 2


def fake_pipeline(_client, reviews, on_progress):
    on_progress("Grouping into themes", 0.85)
    units = [
        {"unit_id": f"{r['review_id']}#0", "review_id": r["review_id"], "theme_id": i % 2, "sentiment": "negative",
         "rating": r["rating"], "date": r["date"], "quote": r["text"], "type": "complaint", "summary": r["text"]}
        for i, r in enumerate(reviews)
    ]
    themes = [
        {"theme_id": 0, "name": "Crashes", "parent": "Reliability", "description": "App crashes"},
        {"theme_id": 1, "name": "Startup", "parent": "Reliability", "description": "Slow start"},
    ]
    return units, themes, np.zeros((len(units), 384))


def test_upload_runs_and_returns_overview_and_details(client, monkeypatch):
    monkeypatch.setattr(main, "run_upload_pipeline", fake_pipeline)
    started = client.post("/api/upload", files={"file": ("f.csv", SAMPLE_CSV, "text/csv")})
    assert started.status_code == 202 and started.json()["rows"] == 12
    job = client.get(f"/api/upload/{started.json()['id']}").json()
    assert job["status"] == "done"
    assert job["result"]["overview"]["kpis"]["themes"] == 2
    assert set(job["result"]["themes"]) == {"0", "1"}  # JSON keys
    # One upload per visitor per day.
    again = client.post("/api/upload", files={"file": ("f.csv", SAMPLE_CSV, "text/csv")})
    assert again.status_code == 429


def test_bad_csv_is_400_and_does_not_use_the_upload(client):
    bad = client.post("/api/upload", files={"file": ("f.csv", b"name,age\nann,3\n", "text/csv")})
    assert bad.status_code == 400
    assert client.get("/api/upload/limit").json()["left"] == 1


def test_pipeline_bug_shows_a_generic_error(client, monkeypatch):
    def broken(*args, **kwargs):
        raise ValueError("secret internals")

    monkeypatch.setattr(main, "run_upload_pipeline", broken)
    job_id = client.post("/api/upload", files={"file": ("f.csv", SAMPLE_CSV, "text/csv")}).json()["id"]
    job = client.get(f"/api/upload/{job_id}").json()
    assert job["status"] == "error" and "secret" not in job["error"]


def test_client_quota_has_per_client_and_total_caps():
    from datetime import date

    q, today = ClientQuota(per_client=2, total=3), date(2026, 12, 7)
    assert q.try_take("a", today) and q.try_take("a", today)
    assert not q.try_take("a", today)  # per-client cap
    assert q.try_take("b", today)
    assert not q.try_take("c", today)  # total cap
    assert q.remaining("c", today) == 0
    assert q.try_take("a", date(2026, 12, 8))  # resets the next day


def test_health(client):
    assert client.get("/api/health").json() == {"ok": True}


def test_static_export_matches_the_api(tmp_path, monkeypatch, client):
    import json

    import scripts.export_static as export

    monkeypatch.setattr(export, "OUT_DIR", tmp_path)
    export.main()
    assert json.loads((tmp_path / "apps.json").read_text(encoding="utf-8")) == client.get("/api/apps").json()
    overview = json.loads((tmp_path / "cred" / "overview.json").read_text(encoding="utf-8"))
    first = overview["themes"][0]["id"]
    assert (tmp_path / "cred" / "themes" / f"{first}.json").exists()
