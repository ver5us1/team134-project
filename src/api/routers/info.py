from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from src.api.deps import get_db, get_model_service, get_settings, get_source_db
from src.api.schemas import HealthResponse, InfoResponse, ModelMetrics
from src.core.config import Settings
from src.ml.model import ModelService

router = APIRouter(tags=["meta"])

_DESCRIPTION = (
    "Сервис прогнозирует цену aFRR capacity Day-Ahead (UP) на час вперёд "
    "по часовым данным. Для прогноза нужны дата/час и шесть экзогенных прогнозов; "
    "лаги цены за 24 и 168 часов сервис читает из базы."
)


@router.get("/info", response_model=InfoResponse, summary="Описание сервиса и модели")
def info(
    settings: Annotated[Settings, Depends(get_settings)],
    model_service: Annotated[ModelService, Depends(get_model_service)],
) -> InfoResponse:
    return InfoResponse(
        app_name=settings.app_name,
        description=_DESCRIPTION,
        app_version=settings.app_version,
        model_version=model_service.version,
        model_name=model_service.name,
        metrics=ModelMetrics(**model_service.metrics),
        endpoints=[
            "GET /info",
            "GET /health",
            "POST /auth/token",
            "POST /forward",
            "GET /history",
            "DELETE /history (admin JWT)",
            "GET /models",
            "GET /stats",
        ],
        auth="JWT Bearer (OAuth2 password flow); admin нужен для DELETE /history",
    )


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Проверка готовности сервиса и БД",
    responses={503: {"description": "База недоступна"}},
)
def health(
    db: Annotated[Session, Depends(get_db)],
    source_db: Annotated[Session, Depends(get_source_db)],
    model_service: Annotated[ModelService, Depends(get_model_service)],
) -> HealthResponse:
    try:
        db.execute(text("SELECT 1"))
        source_db.execute(text("SELECT 1"))
        source_db.scalar(
            text("SELECT COUNT(*) FROM afrr_prices")
        )
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is not available",
        ) from exc

    return HealthResponse(
        status="ok",
        database="ok",
        source_database="ok",
        model_version=model_service.version,
    )
