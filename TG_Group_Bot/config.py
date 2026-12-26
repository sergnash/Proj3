"""Загрузка настроек из окружения и расположенного рядом файла .env."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from urllib.parse import urlsplit

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Config:
    """Настройки запуска: токен, Telegram ID владельца и путь к SQLite."""

    bot_token: str
    admin_id: int
    database_path: Path
    proxy_url: Optional[str] = None


def validate_proxy_url(value: str) -> Optional[str]:
    """Проверить URL прокси; пустая строка означает прямое подключение."""
    value = value.strip()
    if not value:
        return None
    try:
        parsed = urlsplit(value)
        if (
            parsed.scheme not in {"http", "socks4", "socks5"}
            or not parsed.hostname
            or parsed.port is None
            or parsed.port == 0
            or parsed.path not in {"", "/"}
            or parsed.query
            or parsed.fragment
            or any(character.isspace() for character in value)
        ):
            raise ValueError
    except ValueError:
        # Не включаем исходный URL: он может содержать пароль.
        raise ValueError(
            "PROXY_URL должен иметь формат http://host:port или socks5://user:password@host:port."
        ) from None
    return value


def load_config() -> Config:
    """Прочитать .env и проверить настройки; пример: config = load_config()."""
    load_dotenv(BASE_DIR / ".env", override=False)
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token or token == "your_bot_token_here":
        raise ValueError("Укажите настоящий BOT_TOKEN в файле .env.")
    try:
        admin_id = int(os.getenv("ADMIN_ID", ""))
    except ValueError as error:
        raise ValueError("ADMIN_ID в .env должен быть целым положительным числом.") from error
    if admin_id <= 0:
        raise ValueError("ADMIN_ID должен быть положительным Telegram ID пользователя.")
    database_path = Path(os.getenv("DATABASE_PATH", "notes.db"))
    if not database_path.is_absolute():
        database_path = BASE_DIR / database_path
    return Config(token, admin_id, database_path, validate_proxy_url(os.getenv("PROXY_URL", "")))
