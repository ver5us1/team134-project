import math

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from src.api.schemas import LatencyStats, PathCallStat, StatsResponse
from src.db.models import ApiCall


def _percentile(sorted_values: list[float], quantile: float) -> float:
    if not sorted_values:
        return 0.0
    position = (len(sorted_values) - 1) * quantile
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return sorted_values[lower]
    fraction = position - lower
    return sorted_values[lower] + (sorted_values[upper] - sorted_values[lower]) * fraction


def get_stats(session: Session, path: str | None = None) -> StatsResponse:
    conditions = []
    if path is not None:
        conditions.append(ApiCall.path == path)

    total_calls = session.scalar(
        select(func.count()).select_from(ApiCall).where(*conditions)
    ) or 0
    total_errors = session.scalar(
        select(func.count())
        .select_from(ApiCall)
        .where(*conditions, ApiCall.status_code >= 400)
    ) or 0

    grouped = session.execute(
        select(
            ApiCall.path,
            func.count(),
            func.sum(case((ApiCall.status_code >= 400, 1), else_=0)),
        )
        .where(*conditions)
        .group_by(ApiCall.path)
        .order_by(func.count().desc())
    ).all()
    by_path = [
        PathCallStat(path=str(row[0]), calls=int(row[1]), errors=int(row[2] or 0))
        for row in grouped
    ]

    durations = sorted(
        float(value)
        for value in session.scalars(
            select(ApiCall.duration_ms).where(*conditions)
        )
    )
    latency = LatencyStats(
        p50_ms=_percentile(durations, 0.50),
        p95_ms=_percentile(durations, 0.95),
        p99_ms=_percentile(durations, 0.99),
        average_ms=(sum(durations) / len(durations)) if durations else 0.0,
    )
    return StatsResponse(
        total_calls=int(total_calls),
        total_errors=int(total_errors),
        by_path=by_path,
        latency=latency,
    )
