import pytest
from pydantic import ValidationError

from app.core.config import Settings


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("postgres_password", "changeme"),
        ("secret_key", "changeme"),
        ("bot_internal_secret", "changeme"),
    ],
)
def test_production_rejects_placeholder_secrets(field: str, value: str) -> None:
    values = {
        "app_env": "production",
        "postgres_password": "database-secret",
        "secret_key": "jwt-secret-with-enough-entropy",
        "bot_internal_secret": "internal-secret-with-enough-entropy",
        field: value,
    }

    with pytest.raises(ValidationError):
        Settings(**values)


def test_development_allows_local_defaults() -> None:
    settings = Settings(app_env="development")
    assert settings.app_env == "development"
