from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from src.api.deps import get_db
from src.api.schemas import StatsResponse
from src.services.stats import get_stats

router = APIRouter(tags=["stats"])


@router.get(
    "/stats",
    response_model=StatsResponse,
    summary="Статистика вызовов и квантили времени ответа",
)
def stats(
    db: Annotated[Session, Depends(get_db)],
    path: Annotated[str | None, Query(description="Фильтр по пути, например /forward")] = None,
) -> StatsResponse:
    return get_stats(db, path=path)
