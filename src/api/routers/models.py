from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.api.deps import get_db
from src.api.schemas import ModelInfo, ModelMetrics, ModelsResponse
from src.db.models import ModelVersion

router = APIRouter(tags=["models"])


@router.get(
    "/models",
    response_model=ModelsResponse,
    summary="Версии моделей и их метрики",
)
def models(db: Annotated[Session, Depends(get_db)]) -> ModelsResponse:
    rows = list(
        db.scalars(
            select(ModelVersion).order_by(ModelVersion.created_at.desc(), ModelVersion.id.desc())
        )
    )
    return ModelsResponse(
        models=[
            ModelInfo(
                version=row.version,
                name=row.name,
                metrics=ModelMetrics(**row.metrics),
                features=list(row.features),
                is_active=row.is_active,
                created_at=row.created_at,
            )
            for row in rows
        ]
    )
