# ISS-002 Handoff

Tamamlama tarihi: 2026-08-04
Durum: TAMAMLANDI

## Ne Yapıldı

SQLAlchemy 2 model sınıfları ve Alembic migration altyapısı kuruldu.

## Oluşturulan Dosyalar

```
backend/app/core/
  __init__.py
  config.py          ← pydantic-settings, DATABASE_URL property ile
  database.py        ← engine, SessionLocal, get_db generator

backend/app/models/
  __init__.py        ← Alembic import noktası — tüm modeller burada import edilir
  base.py            ← Base, UUIDPrimaryKeyMixin, CreatedAtMixin, TimestampMixin
  enums.py           ← UserRole, RuleType
  user.py            ← User
  invitation.py      ← Invitation
  channel.py         ← Channel
  product.py         ← TrackedProduct, MatchRule
  post_cache.py      ← PostCache
  match.py           ← Match (UNIQUE + composite INDEX)
  token.py           ← RefreshToken, TelegramLinkToken

backend/
  alembic.ini
  alembic/
    env.py           ← settings.database_url kullanır
    script.py.mako
    versions/
      99ee1c87f423_initial.py  ← autogenerate + ENUM drop fix
```

## Değiştirilen Dosyalar

- `backend/app/main.py` — `os.getenv` yerine `settings.frontend_origin` kullanır

## Önemli Kararlar

- `DATABASE_URL` `.env.example`'daki shell expansion yerine config.py'de property olarak inşa edilir.
- `Mapped[str]` NOT NULL, `Mapped[Optional[str]]` NULL — explicit `nullable=` yok.
- `alembic downgrade`'de ENUM tiplerini silmek gerekir; autogenerate bunu yapmaz. Migration'a el ile eklendi.
- `compare_type=True` env.py'de: sütun tipi değişiklikleri otomatik algılanır.
- Migration dosyası adı: `99ee1c87f423_initial.py` (Alembic'in ürettiği rev ID).

## Test Sonuçları

- `alembic upgrade head` → 9 tablo + alembic_version
- `alembic downgrade -1` → tablolar + ENUM'lar silindi
- `UNIQUE(user_id, channel_id, telegram_message_id)` → doğrulandı
- `INDEX(user_id, created_at)` on matches → doğrulandı
- API `/healthz` → hâlâ çalışıyor

## Sonraki Adım

**ISS-003: Kullanıcı kimlik doğrulama**

- `POST /api/auth/register`, `/api/auth/login`, `/api/auth/logout`, `/api/auth/refresh`, `GET /api/auth/me`
- bcrypt hash, JWT access token (15 dk), refresh token (30 gün)
- httpOnly cookie
- `get_current_user`, `require_admin` FastAPI dependencies

Bloke eden: Yok — ISS-002 tamamlandı.
