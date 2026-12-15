from datetime import datetime
from typing import Any, cast

from sqlalchemy import delete, func, select
from sqlalchemy.engine import CursorResult
from sqlalchemy.orm import Session

from src.db.models import Prediction


def list_predictions(
    session: Session,
    *,
    limit: int,
    offset: int,
    model_version: str | None = None,
    start: datetime | None = None,
    end: datetime | None = None,
) -> tuple[list[Prediction], int]:
    conditions = []
    if model_version is not None:
        conditions.append(Prediction.model_version == model_version)
    if start is not None:
        conditions.append(Prediction.requested_at >= start)
    if end is not None:
        conditions.append(Prediction.requested_at <= end)

    total = session.scalar(
        select(func.count()).select_from(Prediction).where(*conditions)
    ) or 0
    rows = list(
        session.scalars(
            select(Prediction)
            .where(*conditions)
            .order_by(Prediction.id.desc())
            .limit(limit)
            .offset(offset)
        )
    )
    return rows, total


def delete_predictions(session: Session) -> int:
    result = cast(CursorResult[Any], session.execute(delete(Prediction)))
    session.commit()
    return int(result.rowcount or 0)
