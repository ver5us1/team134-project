from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from src.api.deps import get_db, get_model_service, get_source_db
from src.api.schemas import ForwardRequest, ForwardResponse
from src.ml.model import ModelService
from src.services.prediction import (
    PriceHistoryNotFoundError,
    predict_and_store,
)

router = APIRouter(tags=["predictions"])


@router.post(
    "/forward",
    response_model=ForwardResponse,
    summary="Прогноз цены на час",
    responses={
        404: {"description": "Нет истории цены для лагов 24/168 часов"},
        503: {"description": "Источник данных или модель недоступны"},
    },
)
def forward(
    request: ForwardRequest,
    db: Annotated[Session, Depends(get_db)],
    source_db: Annotated[Session, Depends(get_source_db)],
    model_service: Annotated[ModelService, Depends(get_model_service)],
) -> ForwardResponse:
    try:
        result = predict_and_store(
            source_db=source_db,
            service_db=db,
            request=request,
            model_service=model_service,
        )
    except PriceHistoryNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Price source database is not available",
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Model is not ready: {exc}",
        ) from exc

    return ForwardResponse(
        predicted_price=result.prediction.prediction,
        model_version=result.model_version,
        timestamp=result.requested_at,
        latency_ms=result.prediction.latency_ms or 0.0,
    )
