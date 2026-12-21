"""Обучение и сохранение модели Huber для сервиса."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import HuberRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.ml.features import FEATURES, TARGET

ROOT = Path(__file__).resolve().parents[1]
SEED_PATH = ROOT / "data" / "seed" / "afrr_prices.csv.gz"
ARTIFACTS_DIR = ROOT / "artifacts"
VERSION = "huber_v1"


def load_features() -> pd.DataFrame:
    frame = pd.read_csv(SEED_PATH, parse_dates=["datetime"], index_col="datetime")
    frame.index = pd.to_datetime(frame.index, utc=True)
    frame = frame.drop(columns=["carbon_intensity_production"], errors="ignore")
    first_nonzero = frame.index[frame[TARGET] > 0][0]
    frame = frame.loc[first_nonzero:].copy()

    local = frame.index.tz_convert("Europe/Budapest")
    frame["hour"] = local.hour
    frame["dow"] = local.dayofweek
    frame["month"] = local.month
    frame["is_weekend"] = (local.dayofweek >= 5).astype(int)
    frame["residual_load"] = (
        frame["consumption"] - frame["wind"] - frame["solar"] - frame["nuclear"]
    )
    frame["lag_24"] = frame[TARGET].shift(24)
    frame["lag_168"] = frame[TARGET].shift(168)
    return frame.dropna(subset=list(FEATURES) + [TARGET])


def main() -> None:
    frame = load_features()
    train = frame[frame.index < "2025-01-01"]
    test = frame[frame.index >= "2025-01-01"]

    model = make_pipeline(
        StandardScaler(),
        HuberRegressor(alpha=1.0, epsilon=1.35, max_iter=10_000),
    )
    model.fit(train[list(FEATURES)], train[TARGET])
    predictions = np.clip(model.predict(test[list(FEATURES)]), 0, None)
    truth = test[TARGET].to_numpy()
    mae = float(mean_absolute_error(truth, predictions))
    rmse = float(mean_squared_error(truth, predictions) ** 0.5)
    wape = float(np.abs(predictions - truth).sum() / np.abs(truth).sum() * 100)

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    model_path = ARTIFACTS_DIR / f"{VERSION}.joblib"
    metadata_path = ARTIFACTS_DIR / f"{VERSION}.json"
    joblib.dump(model, model_path)

    metadata = {
        "version": VERSION,
        "name": "HuberRegressor",
        "target": TARGET,
        "features": list(FEATURES),
        "metrics": {"mae": mae, "rmse": rmse, "wape": wape},
        "params": {"alpha": 1.0, "epsilon": 1.35, "max_iter": 10_000},
        "train": {
            "rows": int(len(train)),
            "start": train.index.min().isoformat(),
            "end": train.index.max().isoformat(),
        },
        "test": {
            "rows": int(len(test)),
            "start": test.index.min().isoformat(),
            "end": test.index.max().isoformat(),
        },
        "data_source": "data/seed/afrr_prices.csv.gz",
        "trained_at": datetime.now(UTC).isoformat(),
    }
    metadata_path.write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Saved {model_path} and {metadata_path}")
    print(f"Test MAE={mae:.3f}, RMSE={rmse:.3f}, WAPE={wape:.2f}%")


if __name__ == "__main__":
    main()
