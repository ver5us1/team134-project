import logging
import time
from typing import Any

from starlette.concurrency import run_in_threadpool
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from src.db.models import ApiCall

logger = logging.getLogger(__name__)


def _write_call(
    session_factory: Any,
    method: str,
    path: str,
    status_code: int,
    duration_ms: float,
) -> None:
    try:
        with session_factory() as session:
            session.add(
                ApiCall(
                    method=method,
                    path=path,
                    status_code=status_code,
                    duration_ms=duration_ms,
                )
            )
            session.commit()
    except Exception:  # noqa: BLE001 - stats must not break API responses
        logger.warning("Could not store API call stats", exc_info=True)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Any) -> Response:
        started = time.perf_counter()
        try:
            response: Response = await call_next(request)
        except Exception:
            duration_ms = (time.perf_counter() - started) * 1000
            await run_in_threadpool(
                _write_call,
                request.app.state.session_factory,
                request.method,
                request.url.path,
                500,
                duration_ms,
            )
            raise

        duration_ms = (time.perf_counter() - started) * 1000
        await run_in_threadpool(
            _write_call,
            request.app.state.session_factory,
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
        return response
