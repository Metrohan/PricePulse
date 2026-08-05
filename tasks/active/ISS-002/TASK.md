# ISS-002: Veritabanı şeması ve migration altyapısı

## Problem

Veritabanında hiçbir tablo yok. Backend modelleri ve Alembic migration altyapısı olmadan ISS-003 (auth) başlatılamaz.

## Goal

SQLAlchemy 2 model sınıfları ve Alembic kurulumu tamamlanır. `alembic upgrade head` tüm tabloları oluşturur; `alembic downgrade -1` geri alır.

## Acceptance criteria

- [ ] `alembic upgrade head` hatasız çalışır.
- [ ] `alembic downgrade -1` şemayı geri alır.
- [ ] Tüm tablolar, kolonlar ve constraint'ler `docs/ARCHITECTURE.md` ile örtüşür.
- [ ] `UNIQUE(user_id, channel_id, telegram_message_id)` constraint `matches` tablosunda mevcut.
- [ ] `(user_id, created_at DESC)` composite index `matches` tablosunda mevcut.
- [ ] SQLAlchemy model foreign key tanımları doğru (relationship yok, FK kolonlar var).

## In scope

- `backend/app/models/` — 9 model dosyası + base + enums
- `backend/app/core/config.py` — pydantic-settings ile ortam değişkeni yönetimi
- `backend/app/core/database.py` — engine, SessionLocal, get_db
- `backend/alembic.ini` + `backend/alembic/env.py` + `script.py.mako`
- `0001_initial` Alembic migration (autogenerate ile)
- `just migrate` komutu test edilecek

## Out of scope

- ORM relationship tanımları (ihtiyaç oldukça eklenecek)
- Seed data
- Async SQLAlchemy (sync yeterli, async gerekirse sonra)

## Constraints

- UUID primary key tüm tablolarda.
- `created_at` timezone-aware.
- ENUM'lar PostgreSQL native ENUM.
- Tüm foreign key kolon adları `ARCHITECTURE.md`'deki tabloya uygun.

## Known risks

- Autogenerate bazen ENUM drop/create sırasını yanlış üretebilir; migration dosyası review edilmeli.
- `onupdate=func.now()` SQLAlchemy tarafında işler; PostgreSQL trigger kullanılmıyor.

## Human verification

1. `just migrate` çalıştır.
2. `docker compose exec db psql -U tracker_user -d telegram_tracker -c "\dt"` ile tabloları listele.
3. `alembic downgrade -1` çalıştır, tabloların silindiğini doğrula.
