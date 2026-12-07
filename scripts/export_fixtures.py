"""Export the processed CRED data as JSON fixtures for the web front end's design phase.

Run: python -m scripts.export_fixtures   (writes web/src/fixtures/)
Temporary: once the API exists, the front end fetches the same shapes from it.
"""

import json

import pandas as pd

from sift import config
from sift.io import read_json
from sift.views import overview, theme_detail

OUT_DIR = config.ROOT_DIR / "web" / "src" / "fixtures"


def main() -> None:
    units = pd.DataFrame(read_json(config.UNITS_PATH))
    units["date"] = pd.to_datetime(units["date"])
    themes = pd.DataFrame(read_json(config.THEMES_PATH))

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    data = overview(units, themes)
    details = {t["id"]: theme_detail(units, themes, t["id"]) for t in data["themes"]}
    (OUT_DIR / "overview.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT_DIR / "themes.json").write_text(json.dumps(details, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Wrote overview + {len(details)} theme details to {OUT_DIR}")


if __name__ == "__main__":
    main()
