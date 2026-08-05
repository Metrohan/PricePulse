from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: Literal["development", "test", "production"] = "development"

    # PostgreSQL — individual components, URL built as property
    postgres_db: str = "telegram_tracker"
    postgres_user: str = "tracker_user"
    postgres_password: str = "changeme"
    postgres_host: str = "db"
    postgres_port: int = 5432

    @property
    def database_url(self) -> str:
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    # JWT
    secret_key: str = "changeme"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 30

    # Telegram Bot
    telegram_bot_token: str = ""
    bot_username: str = ""
    bot_internal_secret: str = "changeme"

    # Listener
    rule_refresh_interval_seconds: int = 300

    # CORS
    frontend_origin: str = "http://localhost"

    @model_validator(mode="after")
    def reject_production_placeholders(self) -> "Settings":
        if self.app_env != "production":
            return self
        for field_name in (
            "postgres_password",
            "secret_key",
            "bot_internal_secret",
        ):
            value = getattr(self, field_name).strip().lower()
            if not value or value.startswith("changeme"):
                raise ValueError(
                    f"{field_name} must be configured securely in production"
                )
        return self


settings = Settings()
