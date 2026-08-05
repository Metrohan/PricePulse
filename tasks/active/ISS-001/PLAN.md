# ISS-001 Plan

## Approach

Her servis için minimal, çalışır Dockerfile ve kaynak dosyası oluştur. Docker Compose'u entegre et. Acceptance criteria'ları sırayla doğrula.

## File Tree

```
backend/
  app/
    __init__.py
    main.py           ← FastAPI app + /healthz
  Dockerfile
  requirements.txt
  .dockerignore

frontend/
  src/
    main.tsx
    App.tsx
  Dockerfile          ← multi-stage: dev (Vite) + build + prod (nginx)
  index.html
  package.json
  tsconfig.json
  vite.config.ts
  .dockerignore

listener/
  main.py             ← asyncio loop, heartbeat log (no-op)
  Dockerfile
  requirements.txt
  .dockerignore

nginx/
  nginx.conf          ← /api/ → api:8000/, / → frontend:5173

docker-compose.yml
docker-compose.override.yml
.env.example
justfile              ← güncellenecek
```

## Key Decisions

1. **Nginx prefix stripping:** `proxy_pass http://api:8000/;` trailing slash ile `/api/` prefix strip edilir. FastAPI route'ları `/healthz` gibi tanımlanır; dışarıdan `/api/healthz` olarak erişilir.

2. **Frontend container (dev):** Vite dev server `0.0.0.0:5173` üzerinde çalışır. Nginx bu adrese proxy yapar. Hot-reload WebSocket için Nginx'e `Upgrade` header'ı eklenir.

3. **docker-compose.override.yml:** Kaynak kodlar volume mount edilir. Backend için `--reload` eklenir. Production docker-compose.yml değiştirilmez.

4. **Listener (no-op):** ISS-008'e kadar Telethon bağlantısı kurmaz; sadece asyncio loop ile heartbeat log yazar. Container çalışıyor ve yeniden başlamıyor olması yeterli.

## Steps

1. Task dosyaları oluştur (bu dosya dahil).
2. Backend (Dockerfile + requirements + FastAPI main).
3. Frontend (Dockerfile + Vite scaffolding).
4. Listener (Dockerfile + no-op main).
5. Nginx config.
6. docker-compose.yml + override.
7. .env.example.
8. justfile güncelle.
9. `docker compose up --build` ile smoke test.
10. STATE.yaml ve HANDOFF.md güncelle.
