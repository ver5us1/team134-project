from datetime import UTC, datetime

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator


class ModelMetrics(BaseModel):
    mae: float
    rmse: float
    wape: float


class InfoResponse(BaseModel):
    app_name: str
    description: str
    app_version: str
    model_version: str
    model_name: str
    metrics: ModelMetrics
    endpoints: list[str]
    auth: str


class HealthResponse(BaseModel):
    status: str
    database: str
    source_database: str
    model_version: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class ForwardRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "timestamp": "2025-01-15T12:00:00Z",
                "consumption": 4800.0,
                "wind": 80.0,
                "solar": 250.0,
                "nuclear": 1900.0,
                "temperature": 3.2,
                "exchange_net_export": -1100.0,
            }
        }
    )

    timestamp: AwareDatetime = Field(
        description="Целевой час в UTC; прогноз строится на сутки вперёд."
    )
    consumption: float = Field(ge=0, description="Прогноз потребления, МВт·ч/ч")
    wind: float = Field(ge=0, description="Прогноз ветровой генерации, МВт·ч/ч")
    solar: float = Field(ge=0, description="Прогноз солнечной генерации, МВт·ч/ч")
    nuclear: float = Field(ge=0, description="Прогноз генерации АЭС, МВт·ч/ч")
    temperature: float = Field(description="Прогноз температуры, °C")
    exchange_net_export: float = Field(description="Прогноз чистого экспорта, МВт·ч/ч")

    @field_validator("timestamp")
    @classmethod
    def _on_the_hour(cls, value: datetime) -> datetime:
        normalized = value.astimezone(UTC)
        if normalized.minute or normalized.second or normalized.microsecond:
            raise ValueError("timestamp must be on the hour (minutes/seconds = 0)")
        return normalized


class ForwardResponse(BaseModel):
    predicted_price: float
    model_version: str
    timestamp: datetime
    latency_ms: float


class PredictionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    requested_at: datetime
    model_version: str
    prediction: float
    latency_ms: float | None
    created_at: datetime


class HistoryResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[PredictionOut]


class DeleteHistoryResponse(BaseModel):
    deleted: int


class ModelInfo(BaseModel):
    version: str
    name: str
    metrics: ModelMetrics
    features: list[str]
    is_active: bool
    created_at: datetime


class ModelsResponse(BaseModel):
    models: list[ModelInfo]


class PathCallStat(BaseModel):
    path: str
    calls: int
    errors: int


class LatencyStats(BaseModel):
    p50_ms: float
    p95_ms: float
    p99_ms: float
    average_ms: float


class StatsResponse(BaseModel):
    total_calls: int
    total_errors: int
    by_path: list[PathCallStat]
    latency: LatencyStats
