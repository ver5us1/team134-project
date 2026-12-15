from fastapi import FastAPI

from src.api.middleware import RequestLoggingMiddleware
from src.api.routers import auth, forward, history, info, models, stats
from src.core.config import Settings, get_settings
from src.db.session import create_db_engine, create_session_factory
from src.ml.model import ModelService

_DESCRIPTION = (
    "ML-сервис для прогноза цены aFRR capacity Day-Ahead (UP) на следующий час. "
    "JWT-авторизация: POST /auth/token. Защищённый маршрут: DELETE /history (admin)."
)

_OPENAPI_TAGS = [
    {"name": "meta", "description": "Описание сервиса и health-check"},
    {"name": "auth", "description": "Выдача JWT-токена"},
    {"name": "predictions", "description": "Инференс модели"},
    {"name": "history", "description": "История предсказаний"},
    {"name": "models", "description": "Реестр версий моделей"},
    {"name": "stats", "description": "Статистика вызовов и времени ответа"},
]


def create_app(settings: Settings | None = None) -> FastAPI:
    current_settings = settings or get_settings()

    engine = create_db_engine(current_settings.database_url)
    source_engine = create_db_engine(current_settings.source_url)
    session_factory = create_session_factory(engine)
    source_session_factory = create_session_factory(source_engine)
    model_service = ModelService(current_settings)

    application = FastAPI(
        title=current_settings.app_name,
        version=current_settings.app_version,
        description=_DESCRIPTION,
        openapi_tags=_OPENAPI_TAGS,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )
    application.state.settings = current_settings
    application.state.engine = engine
    application.state.source_engine = source_engine
    application.state.session_factory = session_factory
    application.state.source_session_factory = source_session_factory
    application.state.model_service = model_service

    application.add_middleware(RequestLoggingMiddleware)

    application.include_router(info.router)
    application.include_router(auth.router)
    application.include_router(forward.router)
    application.include_router(history.router)
    application.include_router(models.router)
    application.include_router(stats.router)

    return application


app = create_app()
