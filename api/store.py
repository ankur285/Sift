"""Loads each example app's processed data once and reloads it when the files change."""

import threading
from dataclasses import dataclass

import numpy as np
import pandas as pd

from sift.apps import AppSpec
from sift.io import data_version, read_json
from sift.views import overview


@dataclass
class AppData:
    units: pd.DataFrame
    themes: pd.DataFrame
    embeddings: np.ndarray
    overview: dict  # precomputed: it's the same for every request

    def records(self) -> list[dict]:
        """Units as plain dicts, the shape the Ask retriever expects."""
        return self.units.assign(date=self.units["date"].dt.date.astype(str)).to_dict("records")


def frame_units(units: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(units)
    df["date"] = pd.to_datetime(df["date"])
    return df


def build(units: list[dict], themes: list[dict], embeddings: np.ndarray) -> AppData:
    units_df, themes_df = frame_units(units), pd.DataFrame(themes)
    return AppData(units_df, themes_df, embeddings, overview(units_df, themes_df))


class Store:
    def __init__(self) -> None:
        self._cache: dict[str, tuple[tuple, AppData]] = {}
        self._lock = threading.Lock()

    def get(self, app: AppSpec) -> AppData:
        version = data_version(app.processed_paths)
        with self._lock:
            hit = self._cache.get(app.slug)
            if hit and hit[0] == version:
                return hit[1]
        data = build(read_json(app.units_path), read_json(app.themes_path), np.load(app.embeddings_path))
        with self._lock:
            self._cache[app.slug] = (version, data)
        return data
