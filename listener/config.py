import os
from dataclasses import dataclass


@dataclass
class Config:
    postgres_db: str
    postgres_user: str
    postgres_password: str
    postgres_host: str
    postgres_port: int
    telethon_api_id: int
    telethon_api_hash: str
    telegram_bot_token: str
    bot_internal_secret: str
    bot_internal_url: str
    rule_refresh_interval_seconds: int
    session_path: str

    @property
    def database_url(self) -> str:
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


def load_config() -> Config:
    return Config(
        postgres_db=os.environ["POSTGRES_DB"],
        postgres_user=os.environ["POSTGRES_USER"],
        postgres_password=os.environ["POSTGRES_PASSWORD"],
        postgres_host=os.environ.get("POSTGRES_HOST", "db"),
        postgres_port=int(os.environ.get("POSTGRES_PORT", "5432")),
        telethon_api_id=int(os.environ.get("TELEGRAM_API_ID", "0")),
        telethon_api_hash=os.environ.get("TELEGRAM_API_HASH", ""),
        telegram_bot_token=os.environ.get("TELEGRAM_BOT_TOKEN", ""),
        bot_internal_secret=os.environ.get("BOT_INTERNAL_SECRET", "changeme"),
        bot_internal_url=os.environ.get("BOT_INTERNAL_URL", "http://api:8000"),
        rule_refresh_interval_seconds=int(
            os.environ.get("RULE_REFRESH_INTERVAL_SECONDS", "300")
        ),
        session_path=os.environ.get("SESSION_PATH", "/app/session/user"),
    )
