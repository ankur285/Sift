"""Small file helpers so every module reads and writes data the same way."""

import json
from pathlib import Path


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def read_json(path: Path):
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Run the pipeline step that creates it first.")
    return json.loads(path.read_text(encoding="utf-8"))


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def append_jsonl(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def data_version(paths: list[Path]) -> tuple:
    """A fingerprint of the files (modified time + size) that changes whenever any of them changes.

    The dashboard passes this to its cached loader, so a deploy that only changes data files
    still shows the new data instead of the copy cached before the deploy.
    A missing file gives None, so the loader still runs and raises its usual helpful error.
    """
    return tuple((p.stat().st_mtime_ns, p.stat().st_size) if p.exists() else None for p in paths)
