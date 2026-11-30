from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Arabic Games Platform"
    app_env: str = "development"
    database_url: str | None = None
    redis_url: str = "redis://localhost:6379/0"
    telegram_bot_token: str | None = None
    web_app_url: str = "https://organic-space-spork-r7vr4g6rp677hxvjx-8000.app.github.dev/"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
