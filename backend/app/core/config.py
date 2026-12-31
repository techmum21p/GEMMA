"""
Application configuration — loaded from .env via pydantic-settings.

All runtime parameters (Ollama endpoint, model names, DB path, SMTP) are
read from environment variables or the .env file in the backend directory.
Defaults are set so the app runs out-of-the-box with a standard local
Ollama installation and SQLite.  Never hardcode secrets — use .env.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Centralised settings object for the GEMMA backend.

    Loaded once at import time and imported as `settings` throughout the app.
    pydantic-settings automatically reads from .env and validates types.
    """
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    OLLAMA_BASE_URL: str = "http://localhost:11434"
    GEMMA_MODEL: str = "gemma4:e4b"
    GEMMA_TEMPERATURE: float = 1.0  # Gemma 4 triage stages 1a and 2a
    MEDGEMMA_MODEL: str = "medgemma2:e4b"
    MEDGEMMA_IMAGE_MODEL: str = "medgemma:4b"  # image stage only; empty = use MEDGEMMA_MODEL
    DATABASE_URL: str = "sqlite+aiosqlite:///./gemma.db"

    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""

    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    APP_TIMEZONE: str = "Asia/Manila"  # times shown in the app and reports


settings = Settings()
