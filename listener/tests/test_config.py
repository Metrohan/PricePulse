from config import load_config


def test_load_config_uses_documented_telegram_api_variables(monkeypatch):
    monkeypatch.setenv("POSTGRES_DB", "tracker")
    monkeypatch.setenv("POSTGRES_USER", "tracker")
    monkeypatch.setenv("POSTGRES_PASSWORD", "secret")
    monkeypatch.setenv("TELEGRAM_API_ID", "123456")
    monkeypatch.setenv("TELEGRAM_API_HASH", "documented-api-hash")
    monkeypatch.delenv("TELETHON_API_ID", raising=False)
    monkeypatch.delenv("TELETHON_API_HASH", raising=False)

    config = load_config()

    assert config.telethon_api_id == 123456
    assert config.telethon_api_hash == "documented-api-hash"
