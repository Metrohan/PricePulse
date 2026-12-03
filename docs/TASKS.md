# MVP Issue Listesi

Son güncelleme: 2026-08-04 (kapsam daraltıldı — 2 kullanıcı, bot odaklı)

## Durum Göstergesi

- `[ ]` Bekliyor
- `[~]` Devam ediyor
- `[x]` Tamamlandı
- `[-]` Kapsam dışı bırakıldı

## Bağımlılık Grafiği (güncel)

```
ISS-001 (scaffolding)  ✅
  └─ ISS-002 (schema)  ✅
       └─ ISS-003 (auth)  ✅
            ├─ ISS-005 (channel mgmt)
            ├─ ISS-006 (product mgmt)
            └─ ISS-007 (telegram link)

ISS-008 (listener) ← ISS-005
ISS-009 (match engine) ← ISS-006, ISS-008
ISS-010 (notification) ← ISS-009, ISS-007
ISS-011 (duplicate detection) ← ISS-008, ISS-009
ISS-012 (match history API) ← ISS-009

ISS-015 (frontend) ← ISS-001, ISS-003

[seed script yerine ISS-004 yok]
ISS-013, ISS-014, ISS-016 → kapsam dışı
```

---

## ISS-001: Proje iskelet yapısı ve Docker Compose ortamı

**Durum:** `[x]` Tamamlandı

---

## ISS-002: Veritabanı şeması ve migration altyapısı

**Durum:** `[x]` Tamamlandı

---

## ISS-003: Kullanıcı kimlik doğrulama

**Durum:** `[x]` Tamamlandı — 22/22 test geçti

---

## ISS-004: Davet yönetimi

**Durum:** `[-]` Kapsam dışı

**Gerekçe:** 2 sabit kullanıcı; `scripts/seed.py` ile admin + member hesap doğrudan oluşturulur. Dinamik invite UI gereksiz.

---

## ISS-005: Kanal yönetimi (Admin)

**Durum:** `[x]` Uygulandı; ISS-017 bağımsız review tamamlandı

### Amaç

Admin'in Telegram kanal havuzunu yönetebilmesi: ekleme, listeleme, aktif/pasif yapma.

### Kapsam

- `POST /admin/channels` — yeni kanal ekler (`telegram_channel_id`, `name`)
- `GET /admin/channels` — tüm kanalları listeler
- `PATCH /admin/channels/{id}` — `name` veya `is_active` günceller
- `DELETE /admin/channels/{id}` — kanalı siler

### Kapsam Dışı

- Telegram API ile kanal var mı doğrulama
- Her kullanıcının kendi kanallarını eklemesi

### Bağımlılıklar

- ISS-003 (`require_admin`)

### Kabul Kriterleri

- [ ] Aynı `telegram_channel_id` ile ikinci ekleme 409 döner.
- [ ] Pasif kanal listener tarafından işlenmez.
- [ ] Admin olmayan kullanıcı 403 alır.

### Gerekli Testler

- Duplicate kanal ekleme testi.
- Yetki testi (member → 403).
- CRUD akışı testi.

### Etkilenecek Modüller

- `backend/app/api/admin/channels.py`
- `backend/app/schemas/channel.py`

---

## ISS-006: Takip ürünü yönetimi (Member)

**Durum:** `[x]` Uygulandı; ISS-017 bağımsız review tamamlandı

### Amaç

Kullanıcının takip etmek istediği ürünleri ve eşleşme kurallarını (include/required/exclude) yönetebilmesi.

### Kapsam

- `POST /products` — yeni ürün oluşturur
- `GET /products` — mevcut kullanıcının ürünlerini listeler
- `GET /products/{id}` — ürün detayı ve kuralları
- `PATCH /products/{id}` — `name` veya `is_active` günceller
- `DELETE /products/{id}` — soft delete (`is_active = false`)
- `POST /products/{id}/rules` — kurala yeni ifade ekler
- `DELETE /products/{id}/rules/{rule_id}` — kural siler
- Kural ifadeleri normalize edilerek kaydedilir (ADR-003)

### Kapsam Dışı

- Ürün paylaşımı kullanıcılar arasında
- Kanal bazlı filtre (tüm kanallar taranır)

### Bağımlılıklar

- ISS-003 (`get_current_user`)

### Kabul Kriterleri

- [ ] Kullanıcı başka kullanıcının ürününe 404 alır.
- [ ] Kural ifadesi normalize değer yanıtta döner.
- [ ] Maksimum kural ifadesi uzunluğu 200 karakter; aşılırsa 422.

### Gerekli Testler

- Yetki izolasyonu testi.
- Normalleştirilmiş kural değeri testi.
- Soft delete testi.

### Etkilenecek Modüller

- `backend/app/api/products.py`
- `backend/app/core/normalizer.py`
- `backend/app/schemas/product.py`

---

## ISS-007: Telegram hesap bağlama

**Durum:** `[x]` Uygulandı; ISS-017 bağımsız review tamamlandı

### Amaç

Kullanıcının Telegram hesabını web panelinden bağlaması. Bağlama sonrası bot üzerinden bildirim gönderilir.

### Kapsam

**Backend:**
- `POST /me/telegram/link-token` — tek kullanımlık token üretir (10 dk)
- `POST /internal/telegram/verify-link` — bot'tan gelen verify isteği (`BOT_INTERNAL_SECRET` header)
- `DELETE /me/telegram` — Telegram hesabını ayırır

**Bot handler (listener içinde):**
- `/start <token>` alır → internal endpoint çağırır → `telegram_chat_id` güncellenir

### Bağımlılıklar

- ISS-003 (`get_current_user`)

### Kabul Kriterleri

- [ ] Geçerli token ile `/start` → `telegram_chat_id` güncellenir.
- [ ] Süresi dolmuş token 400 döner.
- [ ] Kullanılmış token tekrar kullanılamaz.

---

## ISS-008: Telethon listener servisi

**Durum:** `[x]` ISS-017 kapsamında review bulguları düzeltildi; bağımsız review tamamlandı

### Amaç

Tek Telethon user session ile aktif kanalları dinleyen servis altyapısı.

### Kapsam

- Telethon `TelegramClient` başlatma
- `NewMessage` event handler
- Kanal listesini DB'den yükleme (başlangıç + her 5 dk yenileme)
- `post_cache` tablosuna mesaj kaydı (UNIQUE ile duplicate engeli)
- `FloodWaitError` ve bağlantı kopması yönetimi
- Graceful shutdown (SIGTERM)

### Bağımlılıklar

- ISS-001, ISS-002, ISS-005

### Kabul Kriterleri

- [x] Aktif kanala gelen mesaj `post_cache`'e yazılır.
- [x] Aynı mesaj ikinci kez `ON CONFLICT DO NOTHING` ile atlanır.
- [x] SIGTERM alındığında temiz kapanır.

---

## ISS-009: Eşleştirme motoru

**Durum:** `[x]` Uygulandı; ISS-017 bağımsız review tamamlandı

### Amaç

Gelen mesajları kullanıcı kurallarıyla karşılaştırır, eşleşmeleri `matches` tablosuna kaydeder.

### Kapsam

- `normalizer.py`: ADR-003 pipeline (NFKC → Türkçe karakter → lowercase → birim → noktalama → boşluk)
- `matcher.py`: `(normalized_text, rules) → [(user_id, matched_rule_ids)]`
- Mantık: en az 1 include EşleŞmesi VE tüm required'lar VE hiçbir exclude yok
- `matches` INSERT (`ON CONFLICT DO NOTHING`)

### Bağımlılıklar

- ISS-008, ISS-006

### Kabul Kriterleri

- [ ] Include listesi boş ürün eşleşmez.
- [ ] Tüm required'lar yoksa eşleşmez.
- [ ] Herhangi bir exclude varsa eşleşmez.
- [ ] Pasif ürün kuralları işlenmez.

---

## ISS-010: Telegram bildirim servisi

**Durum:** `[x]` Uygulandı; ISS-017 bağımsız review tamamlandı

### Amaç

Eşleşme bulunduğunda Bot API üzerinden kullanıcıya bildirim gönderir.

### Kapsam

- `notifier.py`: `send_match_notification(match, user)`
- `sendPhoto` (fotoğraf varsa) veya `sendMessage`
- Başarılı → `matches.notified_at` güncellenir
- Hata: 3 deneme, exponential backoff
- `Forbidden` → `telegram_chat_id = NULL`

### Bağımlılıklar

- ISS-009, ISS-007

---

## ISS-011: Duplicate bildirim engelleme

**Durum:** `[x]` Uygulandı; ISS-017 bağımsız review tamamlandı

### Amaç

Aynı mesaj için aynı kullanıcıya birden fazla bildirim gönderilmemesi.

### Kapsam

- Match geçmişi ürün bazında idempotent kalır: `UNIQUE(user_id, product_id, channel_id, telegram_message_id)`
- Bildirim teslimatı kullanıcı+kanal+mesaj düzeyinde tek birleşik gönderim olarak gruplanır
- Duplicate event, tamamlanmamış `notified_at` kayıtlarının yeniden denenmesini tetikler
- `post_cache` ve Match kayıtları aynı mesaj transaction'ında yazılır

### Bağımlılıklar

- ISS-008, ISS-009

---

## ISS-012: Eşleşme geçmişi (Member)

**Durum:** `[x]` Uygulandı; ISS-017 bağımsız review tamamlandı

### Amaç

Kullanıcının kendi eşleşmelerini web panelinden görebilmesi.

### Kapsam

- `GET /matches` — sayfalanmış (varsayılan: son 50, tarih desc)
- Query: `product_id`, `page`, `per_page` (maks 100)
- Yanıt: eşleşme zamanı, ürün adı, kanal, caption, Telegram `photo_file_id` medya referansı ve mesaj linki

### Bağımlılıklar

- ISS-009, ISS-003

### Kabul Kriterleri

- [ ] Kullanıcı yalnızca kendi eşleşmelerini görür.
- [ ] `per_page > 100` → 422.

---

## ISS-013: Eşleşme test ekranı

**Durum:** `[-]` Kapsam dışı

**Gerekçe:** Geliştirici kolaylığı — ISS-009 birim testleri bu ihtiyacı karşılar.

---

## ISS-014: Admin paneli

**Durum:** `[-]` Kapsam dışı

**Gerekçe:** 2 sabit kullanıcı için aşırı karmaşık. Kullanıcı yönetimi seed script + DB erişimi ile yönetilir.

---

## ISS-015: Frontend iskelet yapısı ve kimlik doğrulama arayüzü

**Durum:** `[x]` Uygulandı; ISS-017 bağımsız review tamamlandı

### Amaç

React + Vite + TypeScript SPA altyapısı, routing, auth akışı.

### Kapsam

- React Router ile sayfa routing
- Auth context (kullanıcı durumu, login/logout)
- Korunan route (`PrivateRoute`)
- Sayfalar: `/login`, `/dashboard` (iskelet), `/products`, `/matches`
- API client: `fetch` ile `credentials: 'include'`
- Access token expire → otomatik refresh interceptor

### Bağımlılıklar

- ISS-001, ISS-003

---

## ISS-016: Health check ve loglama

**Durum:** `[-]` Ertelendi

**Gerekçe:** Çalışan sistem üzerine eklenebilir; MVP kritik değil.

---

## Seed Script (ISS-004 yerine)

`scripts/seed.py` — `just seed` komutu ile çalışır:

- Admin kullanıcı oluşturur (env: `SEED_ADMIN_EMAIL`, `SEED_ADMIN_PASSWORD`)
- Member kullanıcı oluşturur (env: `SEED_MEMBER_EMAIL`, `SEED_MEMBER_PASSWORD`)
- Mevcut kullanıcılar varsa idempotent çalışır (atlar)
- ISS-005 sonrası eklenebilir
