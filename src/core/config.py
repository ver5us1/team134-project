from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Настройки сервиса. Значения по умолчанию — только для локальной разработки."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "aFRR Forecast Service"
    app_version: str = "1.0.0"
    environment: str = "local"

    database_url: str = "postgresql+psycopg://team134_service:team134_service@db:5432/team134_service"
    source_database_url: str | None = None

    jwt_secret: str = "dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    admin_username: str = "admin"
    admin_password: str = ""
    viewer_username: str = "viewer"
    viewer_password: str = ""

    model_path: str = "artifacts/huber_v1.joblib"
    model_metadata_path: str = "artifacts/huber_v1.json"
    model_version: str = "huber_v1"

    seed_source_on_start: bool = False
    seed_path: str = "data/seed/afrr_prices.csv.gz"

    @property
    def source_url(self) -> str:
        """URL для чтения исторических цен: отдельная БД или та же сервисная."""
        return self.source_database_url or self.database_url


@lru_cache
def get_settings() -> Settings:
    return Settings()
