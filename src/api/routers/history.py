from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import AwareDatetime
from sqlalchemy.orm import Session

from src.api.deps import get_db, require_admin
from src.api.schemas import DeleteHistoryResponse, HistoryResponse, PredictionOut
from src.db.models import User
from src.services.history import delete_predictions, list_predictions

router = APIRouter(tags=["history"])


@router.get(
    "/history",
    response_model=HistoryResponse,
    summary="История предсказаний с фильтрацией и пагинацией",
)
def history(
    db: Annotated[Session, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    model_version: str | None = None,
    start: AwareDatetime | None = None,
    end: AwareDatetime | None = None,
) -> HistoryResponse:
    rows, total = list_predictions(
        db,
        limit=limit,
        offset=offset,
        model_version=model_version,
        start=start,
        end=end,
    )
    return HistoryResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[PredictionOut.model_validate(row) for row in rows],
    )


@router.delete(
    "/history",
    response_model=DeleteHistoryResponse,
    summary="Удалить всю историю предсказаний (только admin)",
    responses={
        401: {"description": "Нет/невалидный JWT"},
        403: {"description": "Недостаточно прав"},
    },
)
def clear_history(
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> DeleteHistoryResponse:
    return DeleteHistoryResponse(deleted=delete_predictions(db))
