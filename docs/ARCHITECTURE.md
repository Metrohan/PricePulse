# Architecture

Last updated: 2026-08-04

## Purpose

Çok kullanıcılı web uygulaması. Kullanıcılar takip etmek istedikleri ürünleri web panelinden yönetir. Sistem, ortak Telegram kanallarını dinler; bir gönderi kullanıcının kurallarıyla eşleşirse Telegram Bot API üzerinden bildirim gönderir.

## High-level flow

```
Kullanıcı (tarayıcı)
  → Nginx (reverse proxy, TLS)
  → Frontend (React SPA, static)
  → Backend API (FastAPI)
  → PostgreSQL

Telegram Kanalları
  → Listener (Telethon, tek user session)
  → PostgreSQL (matches + post_cache yazar)
  → Telegram Bot API (bildirim gönderir)

Kullanıcı (Telegram)
  ← Telegram Bot API (bildirim alır)
```

## Components

### Frontend

**Purpose:** React + Vite + TypeScript SPA. Tüm ürün yönetimi, eşleşme geçmişi ve admin işlemleri burada yapılır.

**Inputs:** Kullanıcı etkileşimi, Backend REST API yanıtları.

**Outputs:** REST API istekleri (httpOnly cookie ile kimlik doğrulama).

**Dependencies:** Backend API.

**Failure modes:** API erişilemezse form submit çalışmaz; statik dosyalar Nginx'ten servis edildiği için görüntülenebilir.

**Relevant code:** `frontend/src/`

### Backend API

**Purpose:** FastAPI uygulaması. Tüm iş kurallarını, kimlik doğrulamayı, yetkilendirmeyi ve veri erişimini yönetir.

**Inputs:** HTTP istekleri (frontend, bildirim tetikleme iç API).

**Outputs:** JSON yanıtlar, PostgreSQL yazma işlemleri.

**Dependencies:** PostgreSQL, Telegram Bot API (bildirim gönderimi listener tarafından yönetildiğinden API doğrudan Bot API'yi çağırmaz; bildirim listener sorumluluğundadır).

**Failure modes:** DB bağlantı hatası tüm endpoint'leri etkiler. Bot API erişimsizliği bildirimleri etkiler ama core API çalışmaya devam eder.

**Relevant code:** `backend/app/`

### Listener

**Purpose:** Telethon ile ortak Telegram kanallarını dinler. Gelen mesajları eşleştirme kurallarıyla karşılaştırır. Eşleşme bulursa `matches` tablosuna yazar ve Telegram Bot API ile bildirim gönderir.

**Inputs:** Telegram MTProto akışı (yeni kanal mesajları), PostgreSQL'den kural listesi (5 dakika aralıkla yenilenir).

**Outputs:** `matches` tablosuna INSERT, `post_cache` tablosuna INSERT, Telegram Bot API bildirimi.

**Dependencies:** PostgreSQL, Telethon session, Telegram Bot API.

**Failure modes:** Session bozulursa dinleme durur; tüm kullanıcılar etkilenir. DB bağlantı hatası match yazımını engeller. Bot API hatası bildirimi engeller ama eşleşme yine kaydedilir.

**Relevant code:** `listener/`

### PostgreSQL

**Purpose:** Tek kalıcı veri deposu. Tüm kullanıcı, ürün, kanal, eşleşme ve token verileri burada saklanır.

**Relevant code:** `backend/alembic/`

### Nginx

**Purpose:** Reverse proxy. Frontend statik dosyaları servis eder, `/api/*` isteklerini backend'e, `/` isteklerini frontend'e yönlendirir. TLS terminasyonu.

**Relevant code:** `nginx/`

---

## Persistence

**Database:** PostgreSQL

### Entities

#### `users`
| Kolon | Tür | Notlar |
|---|---|---|
| id | UUID | PK |
| email | TEXT | UNIQUE NOT NULL |
| username | TEXT | UNIQUE NOT NULL |
| password_hash | TEXT | bcrypt |
| role | ENUM(admin,member) | NOT NULL, varsayılan member |
| is_active | BOOLEAN | varsayılan true |
| telegram_chat_id | BIGINT | NULL, bot aracılığıyla bağlanır |
| created_at | TIMESTAMPTZ | |
| updated_at | TIMESTAMPTZ | |

#### `invitations`
| Kolon | Tür | Notlar |
|---|---|---|
| id | UUID | PK |
| token | UUID | UNIQUE, tek kullanımlık |
| role | ENUM(admin,member) | hedef rol |
| created_by | UUID | FK users.id |
| expires_at | TIMESTAMPTZ | varsayılan +7 gün |
| used_by | UUID | FK users.id, NULL |
| used_at | TIMESTAMPTZ | NULL |

#### `channels`
| Kolon | Tür | Notlar |
|---|---|---|
| id | UUID | PK |
| telegram_channel_id | BIGINT | UNIQUE |
| name | TEXT | görünen ad |
| username | TEXT | @username veya NULL |
| is_active | BOOLEAN | varsayılan true |
| added_by | UUID | FK users.id |
| added_at | TIMESTAMPTZ | |

#### `tracked_products`
| Kolon | Tür | Notlar |
|---|---|---|
| id | UUID | PK |
| user_id | UUID | FK users.id, INDEX |
| name | TEXT | NOT NULL |
| is_active | BOOLEAN | varsayılan true |
| created_at | TIMESTAMPTZ | |
| updated_at | TIMESTAMPTZ | |

#### `match_rules`
| Kolon | Tür | Notlar |
|---|---|---|
| id | UUID | PK |
| product_id | UUID | FK tracked_products.id, INDEX |
| rule_type | ENUM(include,required,exclude) | NOT NULL |
| value | TEXT | normalize edilmiş ifade |
| created_at | TIMESTAMPTZ | |

#### `post_cache`
| Kolon | Tür | Notlar |
|---|---|---|
| id | UUID | PK |
| channel_id | UUID | FK channels.id, INDEX |
| telegram_message_id | BIGINT | |
| content_hash | TEXT | SHA-256, duplicate tespit için |
| processed_at | TIMESTAMPTZ | |
| UNIQUE(channel_id, telegram_message_id) | | |

#### `matches`
| Kolon | Tür | Notlar |
|---|---|---|
| id | UUID | PK |
| user_id | UUID | FK users.id, INDEX |
| product_id | UUID | FK tracked_products.id |
| channel_id | UUID | FK channels.id |
| telegram_message_id | BIGINT | |
| message_url | TEXT | |
| caption | TEXT | orijinal metin |
| photo_file_id | TEXT | Telegram file_id |
| matched_rules | JSONB | hangi include/required ifadeleri eşleşti |
| notified_at | TIMESTAMPTZ | NULL = bildirim gönderilmedi |
| created_at | TIMESTAMPTZ | |
| UNIQUE(user_id, product_id, channel_id, telegram_message_id) | | ayrı ürün eşleşmelerini idempotent tutar |

#### `refresh_tokens`
| Kolon | Tür | Notlar |
|---|---|---|
| id | UUID | PK |
| user_id | UUID | FK users.id |
| token_hash | TEXT | SHA-256, opak token hash'i |
| expires_at | TIMESTAMPTZ | |
| revoked_at | TIMESTAMPTZ | NULL = aktif |
| created_at | TIMESTAMPTZ | |

#### `telegram_link_tokens`
| Kolon | Tür | Notlar |
|---|---|---|
| id | UUID | PK |
| user_id | UUID | FK users.id |
| token | TEXT | UNIQUE, UUID v4 |
| expires_at | TIMESTAMPTZ | varsayılan +10 dakika |
| used_at | TIMESTAMPTZ | NULL |

### Constraints

- Tüm kullanıcı verisi `user_id` ile izole edilir; backend sorguları her zaman aktif kullanıcının `user_id`'sini filtreler.
- Admin endpoint'leri rol kontrolü ile korunur; ORM sorguları bile admin olsa kullanıcı izolasyonunu zorunlu kılar.
- `matches` tablosundaki dört kolonlu constraint ayrı ürün eşleşmelerini idempotent tutar; notification kimliği değildir.
- Bildirim teslimatı kullanıcı gruplarını kanal+Telegram mesajı düzeyinde birleştirir. PostgreSQL transaction-scoped advisory lock aynı post için eşzamanlı handler'ları serialize eder; ikinci handler lock sonrasında `notified_at` durumunu yeniden okur.

### Transactions

- Eşleşme kaydı + bildirim gönderimi iki adım; bildirim başarısız olursa `notified_at` NULL kalır ve retry yapılabilir. Telegram send ile DB acknowledgement arasında global transaction olmadığından send sonrası process crash dar bir at-least-once tekrar penceresi bırakır.
- Davet kullanımı: token `used_at` güncellemesi + kullanıcı kaydı tek transaction'da.

### Soft delete

- `users.is_active = false` ile deaktif etme (silme yok).
- `tracked_products.is_active = false` ile ürün deaktif etme.
- Channels: `is_active = false`.

---

## External integrations

| Entegrasyon | Amaç | Timeout | Retry | Rate limit | Hata normalizasyonu |
|---|---|---:|---:|---:|---|
| Telegram MTProto (Telethon) | Kanal dinleme | N/A (event push) | Otomatik yeniden bağlanma | Telegram flood wait | FloodWaitError → bekleme |
| Telegram Bot API | Kullanıcıya bildirim | 10s | 3 deneme, exponential backoff | 30 msg/s global | TelegramError → log, notified_at NULL |

---

## Security boundaries

**Authentication:** httpOnly cookie — access JWT (15 dk) + refresh token (30 gün). Bkz. ADR-002.

**Authorization:** Role-based. Tüm endpoint'ler `get_current_user` dependency'si ile korunur. Admin endpoint'leri ek `require_admin` dependency'si gerektirir. Member kullanıcılar yalnızca kendi kayıtlarına erişebilir (sorgu seviyesinde `user_id = current_user.id` filtresi).

**Input validation:** Pydantic v2 ile tüm request body'leri doğrulanır. Kural ifadeleri kayıt sırasında normalleştirilir. Maksimum uzunluk limitleri (kural ifadesi ≤ 200 karakter).

**Secrets:** API key, session string, bot token yalnızca environment variable olarak iletilir; DB'ye veya loglara yazılmaz.

**Network:** Listener ve API aynı Docker internal network'ünde; dışarıya yalnızca Nginx açık. Bot API çağrıları HTTPS.

**Telegram link token:** Tek kullanımlık, 10 dakika ömürlü UUID. Bot üzerinden gönderilir; başkası kullanmaya çalışırsa bağlanma gerçekleşmez.

---

## Performance-sensitive paths

- **Listener eşleştirme döngüsü:** Her yeni mesajda aktif ürünler ve kuralları tek eager-load sorgusuyla alınır ve O(n_rules) taranır. Bu MVP yaklaşımı N+1 sorguyu önler; ölçek büyürse ölçüm sonrası sürümlü cache eklenebilir.
- **Eşleşme geçmişi API:** Büyük kullanıcılarda `matches` sorgusu yavaşlayabilir; `(user_id, created_at DESC)` composite index gerekli.
- **Duplicate kontrolü:** `post_cache` UNIQUE constraint DB seviyesinde; cache claim ve Match insertleri mesaj başına tek transaction'da tamamlanır. Ayrı ürün eşleşmeleri geçmişte korunur; bildirimler kullanıcı+kanal+mesaj düzeyinde gruplanır.

---

## Fragile areas

- **Telethon session:** Tek nokta başarısızlık. Session bozulursa tüm kullanıcılar bildirim almaz. İzleme kritik.
- **Telegram flood wait:** Çok sayıda kanala hızlı katılmak flood wait tetikleyebilir. Kanal ekleme admin işlemi; hız sınırsız değil.
- **Bot bildirimi:** Kullanıcı botu engellemişse `Forbidden` hatası alınır; `telegram_chat_id` NULL'a dönmeli.
- **Kural yenileme gecikmesi (5 dk):** Kullanıcı yeni kural ekleyip anında bildirim beklerse hayal kırıklığı yaşayabilir; arayüzde uyarı gösterilmeli.
- **Şifre hash:** bcrypt, yüksek cost factor ile CPU yoğundur; `/auth/login` endpoint'ine rate limiting uygulanmalı.
