"""Заполняет сервисную БД пользователями, версией модели и снимком цен."""

from src.core.config import get_settings
from src.services.bootstrap import bootstrap

if __name__ == "__main__":
    bootstrap(get_settings())
