# Test Evidence

## Test matrix

| Scenario | Command or test | Result |
|---|---|---|
| Existing listener baseline | Full listener pytest | 44 passed |
| Active/inactive channel routing | `listener/tests/test_main.py` | Passed |
| FloodWait/general error isolation | `listener/tests/test_main.py` | Passed |
| Refresh success/failure | `listener/tests/test_main.py` | Passed |
| Duplicate cache insert | `listener/tests/test_message_handler.py` | Passed |
| Graceful shutdown | `listener/tests/test_main.py` | Passed |
| Full listener regression | Full listener pytest | 51 passed |
| Python compilation | `python -m compileall -q .` | Passed |
| Compose validation | `docker compose config --quiet` | Passed |

## Commands executed

### `docker compose run --rm listener python -m pytest tests/ -v`

Executed at: 2026-08-05

Result: `passed`

```text
collected 51 items
51 passed in 0.53s
```

### `docker compose run --rm listener python -m pytest tests/test_main.py -v`

Executed at: 2026-08-05

Result: `passed`

```text
collected 7 items
7 passed in 0.32s
```

### Compilation and Compose

```text
docker compose run --rm listener python -m compileall -q .  # passed
docker compose config --quiet                                # passed
```

## Failed checks

- None.

## Manual verification

- [ ] Gerçek aktif Telegram kanal mesajı `post_cache` tablosuna yazıldı.
- [ ] Listener SIGTERM ile kontrollü kapandı.

## Environment limitations

- Gerçek Telegram testi API credentials ve önceden oluşturulmuş user session gerektirir.
- Repository `just test` şu anda yalnızca backend ve frontend testlerini çalıştırıyor; listener test komutu ayrıca çalıştırılmalıdır.
- pytest-asyncio `asyncio_default_fixture_loop_scope` ayarı için deprecation warning üretiyor.

## Remaining untested risks

- Telethon reconnect davranışı.
- Gerçek FloodWait davranışı.
- Session dosyasının volume üzerinde production izinleri.
