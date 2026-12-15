import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from src.core.config import Settings
from src.ml.features import FEATURES


class ModelService:
    """Загружает сохранённый sklearn-пайплайн и метаданные версии модели."""

    def __init__(self, settings: Settings) -> None:
        self.path = Path(settings.model_path)
        self.metadata_path = Path(settings.model_metadata_path)
        self.model: Any = joblib.load(self.path)
        self.metadata: dict[str, Any] = json.loads(
            self.metadata_path.read_text(encoding="utf-8")
        )
        if tuple(self.metadata.get("features", [])) != FEATURES:
            raise ValueError("Model features do not match FEATURES")
        self.version = str(self.metadata.get("version", settings.model_version))
        self.name = str(self.metadata.get("name", "HuberRegressor"))
        self.metrics: dict[str, float] = {
            "mae": float(self.metadata["metrics"]["mae"]),
            "rmse": float(self.metadata["metrics"]["rmse"]),
            "wape": float(self.metadata["metrics"]["wape"]),
        }

    def predict(self, features: Mapping[str, float]) -> float:
        if any(name not in features for name in FEATURES):
            raise ValueError("Feature vector is incomplete")
        row = pd.DataFrame(
            [[float(features[name]) for name in FEATURES]],
            columns=list(FEATURES),
        )
        value = float(self.model.predict(row)[0])
        return max(value, 0.0)
