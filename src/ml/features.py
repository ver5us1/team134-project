from collections.abc import Mapping
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

TARGET = "target_vwap_up"

FEATURES: tuple[str, ...] = (
    "lag_24",
    "lag_168",
    "hour",
    "dow",
    "month",
    "is_weekend",
    "consumption",
    "wind",
    "solar",
    "nuclear",
    "temperature",
    "exchange_net_export",
    "residual_load",
)

_BUDAPEST = ZoneInfo("Europe/Budapest")


def calendar_features(timestamp: datetime) -> dict[str, float]:
    local = timestamp.astimezone(_BUDAPEST)
    return {
        "hour": float(local.hour),
        "dow": float(local.weekday()),
        "month": float(local.month),
        "is_weekend": float(local.weekday() >= 5),
    }


def build_features(
    timestamp: datetime,
    *,
    consumption: float,
    wind: float,
    solar: float,
    nuclear: float,
    temperature: float,
    exchange_net_export: float,
    lag_24: float,
    lag_168: float,
) -> dict[str, float]:
    """Собирает вектор признаков ровно в том же порядке/составе, что и обучение."""
    values: dict[str, float] = {
        "lag_24": float(lag_24),
        "lag_168": float(lag_168),
        "consumption": float(consumption),
        "wind": float(wind),
        "solar": float(solar),
        "nuclear": float(nuclear),
        "temperature": float(temperature),
        "exchange_net_export": float(exchange_net_export),
        "residual_load": float(consumption - wind - solar - nuclear),
    }
    values.update(calendar_features(timestamp))
    return {name: values[name] for name in FEATURES}


def db_timestamp_key(timestamp: datetime) -> str:
    """Формат строки datetime, в котором цены хранятся в БД."""
    return timestamp.astimezone(UTC).strftime("%Y-%m-%d %H:%M:%S+00:00")


def feature_matrix_row(features: Mapping[str, float]) -> list[float]:
    return [float(features[name]) for name in FEATURES]
