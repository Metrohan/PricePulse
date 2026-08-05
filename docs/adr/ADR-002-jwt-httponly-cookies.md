# ADR-002: JWT kimlik doğrulama — httpOnly cookie ile kısa ömürlü access + refresh token

**Date:** 2026-08-04
**Status:** accepted

## Context

Web uygulaması için kimlik doğrulama gerekiyor. Token'ların nerede saklanacağı ve nasıl iletileceği güvenlik açısından kritik. Üç seçenek değerlendirildi: localStorage, Authorization header (Bearer), httpOnly cookie.

## Decision

- **Access token:** 15 dakika ömürlü JWT, httpOnly + Secure + SameSite=Lax cookie olarak iletilecek.
- **Refresh token:** 30 gün ömürlü opak token (UUID v4, hash'i DB'de saklanır), httpOnly + Secure + SameSite=Lax cookie.
- Refresh token DB'de tutulur; revoke edilebilir.
- CSRF riski SameSite=Lax ile azaltılır; ek CSRF token gerekmez (state-changing endpoint'ler POST/PUT/DELETE).

## Alternatives

**localStorage:** JavaScript'ten erişilebilir; XSS saldırılarında token çalınabilir. Reddedildi.

**Authorization Bearer header (JS ile yönetim):** Yenileme mantığı tamamen frontend'de yaşar; XSS riski aynı şekilde geçerli. Reddedildi.

**Session cookie (stateful):** DB'de oturum tablosu gerektirir; JWT'nin stateless avantajını yitirir. Reddedildi.

## Consequences

Pozitif:
- XSS saldırıları access token'a doğrudan erişemez.
- Access token süresi kısaldığı için sızıntı etkisi sınırlı.
- Refresh token DB'de tutulduğundan oturum sonlandırılabilir.

Negatif:
- CORS ayarları `withCredentials: true` ve `Access-Control-Allow-Credentials: true` gerektirir.
- Nginx reverse proxy `Set-Cookie` header'larını geçirmeli.
- Mobil uygulama eklenmek istenirse cookie yönetimi karmaşıklaşır (MVP dışı).

## Follow-up

- Refresh token tablosuna `revoked_at` kolonu ekle.
- `/auth/refresh` endpoint'i access token sürerken de çağrılabilmeli.
- `/auth/logout` refresh token'ı revoke etmeli ve her iki cookie'yi temizlemeli.
