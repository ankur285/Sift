"""Upload jobs: the pipeline takes 1-2 minutes, so it runs in a thread and the browser polls for progress."""

import logging
import threading
import uuid
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Callable

from sift.upload import UploadError
from sift.views import theme_detail

from api.store import build

log = logging.getLogger(__name__)


@dataclass
class Job:
    id: str
    status: str = "running"  # running | done | error
    step: str = "Queued"
    fraction: float = 0.0
    error: str | None = None
    result: dict | None = field(default=None, repr=False)

    def public(self) -> dict:
        return {k: getattr(self, k) for k in ("id", "status", "step", "fraction", "error", "result")}


class JobStore:
    """Keeps the most recent `keep` jobs; older ones are dropped, oldest first."""

    def __init__(self, keep: int):
        self.keep = keep
        self._jobs: OrderedDict[str, Job] = OrderedDict()
        self._lock = threading.Lock()

    def get(self, job_id: str) -> Job | None:
        with self._lock:
            return self._jobs.get(job_id)

    def start(self, run: Callable[[Callable[[str, float], None]], tuple], *, background: bool = True) -> Job:
        """Start `run(on_progress) -> (units, themes, embeddings)`. `background=False` runs inline (tests)."""
        job = Job(id=uuid.uuid4().hex)
        with self._lock:
            self._jobs[job.id] = job
            while len(self._jobs) > self.keep:
                self._jobs.popitem(last=False)

        def work() -> None:
            def on_progress(step: str, fraction: float) -> None:
                job.step, job.fraction = step, round(fraction, 3)

            try:
                job.result = upload_result(*run(on_progress))
                job.status = "done"
            except UploadError as e:  # these messages are written for the visitor
                job.error, job.status = str(e), "error"
            except Exception:  # anything else is our bug: log it, don't show internals
                log.exception("upload job %s failed", job.id)
                job.error, job.status = "Something went wrong on our side. Please try again later.", "error"

        if background:
            threading.Thread(target=work, daemon=True).start()
        else:
            work()
        return job


def upload_result(units: list[dict], themes: list[dict], embeddings) -> dict:
    """Same shapes as the example apps: overview plus every theme's detail (uploads have at most ~10 themes)."""
    data = build(units, themes, embeddings)
    details = {t["id"]: theme_detail(data.units, data.themes, t["id"]) for t in data.overview["themes"]}
    return {"overview": data.overview, "themes": details}
