# ISS-003: Kullanıcı kimlik doğrulama

## Problem

Auth endpoint'leri yok; sisteme giriş ve kayıt yapılamıyor.

## Goal

Davet tabanlı kayıt, giriş, token yenileme, çıkış ve mevcut kullanıcı bilgisi endpoint'leri tamamlanır. `get_current_user` ve `require_admin` dependency'leri diğer tüm issue'larda kullanılacak.

## Acceptance criteria

- [ ] Geçerli davet token'ı ile kayıt başarılı; token `used_at` ile işaretlenir.
- [ ] Süresi dolmuş veya kullanılmış davet token'ı ile kayıt 400 döner.
- [ ] Geçerli kimlik bilgileriyle giriş access + refresh token cookie set eder.
- [ ] Hatalı şifre ile giriş 401 döner.
- [ ] `GET /api/auth/me` geçerli access token olmadan 401 döner.
- [ ] Logout sonrası refresh token revoke edilir, cookie'ler temizlenir.
- [ ] Refresh endpoint geçerli refresh token ile yeni access token döner.
- [ ] 10 başarısız giriş denemesi sonrası 429 döner.
- [ ] Deaktif kullanıcı giriş yapamaz (403).
- [ ] Birim + entegrasyon testleri pytest ile geçer.

## In scope

- `POST /api/auth/register`
- `POST /api/auth/login`
- `POST /api/auth/refresh`
- `POST /api/auth/logout`
- `GET /api/auth/me`
- `app/core/security.py` — bcrypt, JWT, token utilities
- `app/core/rate_limit.py` — in-memory sliding window rate limiter
- `app/core/dependencies.py` — get_current_user, require_admin
- `app/schemas/auth.py` — Pydantic request/response modelleri
- `backend/tests/` — conftest + test_auth.py

## Out of scope

- Şifre sıfırlama
- 2FA
- Redis tabanlı rate limiting

## Constraints

- Access token: JWT HS256, 15 dk, httpOnly cookie.
- Refresh token: opak UUID, hash DB'de, 30 gün, httpOnly cookie.
- bcrypt cost factor 12.
- Rate limit: 10 istek/dakika/IP için login.
- Test transaction rollback pattern ile DB izolasyonu.
