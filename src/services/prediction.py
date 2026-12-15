import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.api.schemas import ForwardRequest
from src.db.models import AfirrPrice, Prediction
from src.ml.features import build_features, db_timestamp_key
from src.ml.model import ModelService


class PriceHistoryNotFoundError(Exception):
    """В источнике нет цены за нужный час (лаг 24 или 168)."""


@dataclass(frozen=True)
class PredictionResult:
    prediction: Prediction
    model_version: str
    requested_at: datetime


def _price_at(session: Session, timestamp: datetime) -> float | None:
    return session.scalar(
        select(AfirrPrice.target_vwap_up).where(
            AfirrPrice.datetime == db_timestamp_key(timestamp)
        )
    )


def predict_and_store(
    *,
    source_db: Session,
    service_db: Session,
    request: ForwardRequest,
    model_service: ModelService,
) -> PredictionResult:
    started = time.perf_counter()
    requested_at = request.timestamp.astimezone(UTC)
    lag_24_ts = requested_at - timedelta(hours=24)
    lag_168_ts = requested_at - timedelta(hours=168)

    lag_24 = _price_at(source_db, lag_24_ts)
    lag_168 = _price_at(source_db, lag_168_ts)
    if lag_24 is None or lag_168 is None:
        missing = []
        if lag_24 is None:
            missing.append(db_timestamp_key(lag_24_ts))
        if lag_168 is None:
            missing.append(db_timestamp_key(lag_168_ts))
        raise PriceHistoryNotFoundError(
            "No price history for required lags: " + ", ".join(missing)
        )

    features = build_features(
        requested_at,
        consumption=request.consumption,
        wind=request.wind,
        solar=request.solar,
        nuclear=request.nuclear,
        temperature=request.temperature,
        exchange_net_export=request.exchange_net_export,
        lag_24=float(lag_24),
        lag_168=float(lag_168),
    )
    predicted_price = model_service.predict(features)
    latency_ms = (time.perf_counter() - started) * 1000

    prediction = Prediction(
        requested_at=requested_at,
        model_version=model_service.version,
        prediction=predicted_price,
        features=features,
        latency_ms=latency_ms,
    )
    service_db.add(prediction)
    service_db.commit()
    service_db.refresh(prediction)

    return PredictionResult(
        prediction=prediction,
        model_version=model_service.version,
        requested_at=requested_at,
    )
