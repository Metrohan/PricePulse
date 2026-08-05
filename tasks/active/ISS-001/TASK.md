# ISS-001: Proje iskelet yapısı ve Docker Compose ortamı

## Problem

Repository boş; hiçbir servis çalışmıyor. Geliştirmeye başlamak için temel dizin yapısı, Docker Compose ortamı ve çalışan bir health check endpoint'i gerekli.

## Goal

`docker compose up --build` komutuyla dört servis (api, listener, db, nginx) ayağa kalksın. `http://localhost/api/healthz` yanıt versin. Frontend placeholder sayfası görüntülensin. Geliştirici hot-reload desteğiyle çalışabilsin.

## Acceptance criteria

- [ ] `docker compose up --build` tüm servisleri başlatır, hata yok.
- [ ] `http://localhost` yanıt verir (frontend placeholder).
- [ ] `http://localhost/api/healthz` → `{"status": "ok"}` döner.
- [ ] `.env.example` tüm zorunlu değişkenleri belgelenmiş biçimde içerir.
- [ ] `just dev` geliştirme ortamını başlatır.
- [ ] `docker compose down && docker compose up --build` ikinci çalıştırma da başarılı.

## In scope

- `backend/`, `frontend/`, `listener/`, `nginx/` dizin yapıları
- `docker-compose.yml` (api, listener, db, nginx, frontend servisleri)
- `docker-compose.override.yml` (geliştirme: kaynak kodu volume mount, hot-reload)
- `.env.example` (tüm env var'lar placeholder değerlerle)
- `nginx/nginx.conf` (`/api/*` → backend, `/*` → frontend)
- Backend Dockerfile + FastAPI uygulaması (yalnızca `/healthz` endpoint)
- Frontend Dockerfile + Vite + React + TypeScript iskelet
- Listener Dockerfile + başlangıç mantığı (no-op, ISS-008'de tamamlanacak)
- `justfile` komutlarının güncellenmesi

## Out of scope

- DB şeması ve migration (ISS-002)
- Auth endpoint'leri (ISS-003)
- SSL/TLS sertifikası kurulumu
- CI/CD pipeline
- Gerçek iş mantığı

## Constraints

- Nginx, `/api/` prefix'ini backend'e geçirmeden strip eder; FastAPI `/healthz` endpoint'i tanımlar.
- Telethon session'ı `telethon_session` named volume'da saklanır.
- Tüm secret'lar yalnızca `.env` dosyasından gelir; Dockerfile içinde hard-code edilmez.

## Known risks

- Kullanıcının local'inde 80 portu başka bir süreç tarafından kullanılıyor olabilir.
- Frontend `npm ci` ilk çalıştırmada internet bağlantısı gerektirir.

## Human verification

1. `docker compose up --build` çalıştır, tüm servisler "healthy" veya "started" durumuna geçsin.
2. `curl http://localhost/api/healthz` → `{"status":"ok"}` yanıtı gör.
3. `curl http://localhost` → HTML yanıtı gör.
