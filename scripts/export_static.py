"""Export every example app's dashboard as static JSON for the front end (web/public/data/).

Run after the pipeline changes any data:  python -m scripts.export_static
The files are produced by the same API functions as the live endpoints, so both always agree.
The static site serves them directly; only Ask and uploads need the API server.
"""

import json
import shutil

from sift import config
from sift.apps import available_apps

import api.main as api

OUT_DIR = config.ROOT_DIR / "web" / "public" / "data"


def write(path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def main() -> None:
    shutil.rmtree(OUT_DIR, ignore_errors=True)  # drop files for themes/apps that no longer exist
    write(OUT_DIR / "apps.json", api.list_apps())
    for spec in available_apps():
        overview = api.app_overview(spec.slug)
        write(OUT_DIR / spec.slug / "overview.json", overview)
        for theme in overview["themes"]:
            write(OUT_DIR / spec.slug / "themes" / f"{theme['id']}.json", api.app_theme(spec.slug, theme["id"]))
        print(f"{spec.name}: overview + {len(overview['themes'])} themes")
    print(f"Wrote {OUT_DIR}")


if __name__ == "__main__":
    main()
