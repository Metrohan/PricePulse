# ISS-001 Handoff

Tamamlama tarihi: 2026-08-04
Durum: TAMAMLANDI

## Ne Yapıldı

Proje iskelet yapısı ve Docker Compose ortamı kuruldu.

## Oluşturulan Dosyalar

```
backend/
  app/__init__.py
  app/main.py          ← FastAPI + /healthz endpoint
  Dockerfile
  requirements.txt
  .dockerignore

frontend/
  src/main.tsx
  src/App.tsx
  Dockerfile           ← multi-stage: dev (Vite) + build + prod (nginx)
  index.html
  package.json
  package-lock.json    ← npm ci için gerekli; commit'e dahil
  vite.config.ts
  tsconfig.json
  .dockerignore

listener/
  main.py              ← asyncio heartbeat loop (no-op)
  Dockerfile
  requirements.txt
  .dockerignore

nginx/
  nginx.conf

docker-compose.yml
docker-compose.override.yml  ← dev hot-reload
.env.example
justfile                     ← güncellendi

tasks/active/ISS-001/
  TASK.md, PLAN.md, STATE.yaml, TESTS.md, HANDOFF.md
```

## Önemli Kararlar

- Nginx `/api/` prefix'ini strip eder: `proxy_pass http://api:8000/` trailing slash ile. FastAPI route'ları `/healthz` gibi (prefix yok).
- Frontend dev mode: Vite dev server container içinde çalışır; Nginx proxy yapar, HMR WebSocket için `Upgrade` header iletilir.
- Listener SIGTERM'i `asyncio.Event` ile anında yakalar; `time.sleep` değil.
- `package-lock.json` lokalde `npm install` ile oluşturuldu; Dockerfile `npm ci` kullanır.

## Test Sonuçları (Özet)

- `docker compose build` → PASS
- `docker compose up -d` → 5 servis sağlıklı
- `curl http://localhost/api/healthz` → `{"status":"ok"}`
- `curl http://localhost/` → HTTP 200
- `docker compose down` → graceful shutdown

## Sonraki Adım

**ISS-002: Veritabanı şeması ve migration altyapısı**

- SQLAlchemy 2 model sınıflarını `backend/app/models/` altında oluştur.
- Alembic kurulumu ve `0001_initial` migration.
- `just migrate` komutunu test et.

Bloke eden: Yok — ISS-001 tamamlandı.
