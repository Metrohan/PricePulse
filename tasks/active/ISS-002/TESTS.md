# ISS-002 Test Sonuçları

Tarih: 2026-08-04

## Çalıştırılan Testler

### 1. Migration Upgrade

```
docker compose run --rm api alembic upgrade head
```

**Sonuç:** PASS
```
INFO Running upgrade  -> 99ee1c87f423, initial
```

### 2. Tablo Listesi Doğrulama

```
docker compose exec db psql -U tracker_user -d telegram_tracker -c "\dt"
```

**Sonuç:** PASS — 10 satır (9 uygulama tablosu + alembic_version):
- channels, invitations, match_rules, matches, post_cache,
  refresh_tokens, telegram_link_tokens, tracked_products, users

### 3. Index ve Constraint Doğrulama

```sql
SELECT indexname, indexdef FROM pg_indexes
WHERE tablename IN ('matches', 'tracked_products', 'match_rules', 'post_cache')
ORDER BY tablename, indexname;
```

**Sonuç:** PASS
- `uq_match_user_channel_message` UNIQUE(user_id, channel_id, telegram_message_id) ✓
- `ix_matches_user_created` INDEX(user_id, created_at) ✓
- `uq_post_cache_channel_message` UNIQUE(channel_id, telegram_message_id) ✓
- `ix_tracked_products_user_id` INDEX(user_id) ✓
- `ix_match_rules_product_id` INDEX(product_id) ✓

### 4. Migration Downgrade

```
docker compose run --rm api alembic downgrade -1
```

**Sonuç:** PASS — tablolar silindi; yalnızca `alembic_version` kaldı.
ENUM tipleri (userrole, ruletype) da silindi (el ile eklenmiş downgrade satırları).

### 5. Tekrar Upgrade

```
docker compose run --rm api alembic upgrade head
```

**Sonuç:** PASS — temiz state'ten başarıyla oluştu.

### 6. API Sağlık Kontrolü (main.py değişikliği sonrası)

```
curl http://localhost/api/healthz
```

**Sonuç:** PASS — `{"status":"ok"}`

## Çalıştırılmayan Testler

- SQLAlchemy model INSERT/SELECT birim testleri — ISS-003'te model kullanımı başlayınca eklenecek.
- `just migrate` CLI komutu — `docker compose run` ile eşdeğer, çalıştırılmadı ama komut config'i doğru.
