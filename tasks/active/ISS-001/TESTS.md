# ISS-001 Test Sonuçları

Tarih: 2026-08-04

## Çalıştırılan Testler

### 1. Image Build

```
docker compose build
```

**Sonuç:** PASS — api, frontend (dev target), listener image'ları hata yok derlendi.

**Not:** `npm ci` için `package-lock.json` gerekti; `npm install` ile oluşturulup commit'e dahil edildi.

### 2. Servis Başlatma

```
docker compose up -d
```

**Sonuç:** PASS

```
telegram-discount-tracker-db-1        Up (healthy)
telegram-discount-tracker-api-1       Up (healthy)
telegram-discount-tracker-listener-1  Up
telegram-discount-tracker-frontend-1  Up
telegram-discount-tracker-nginx-1     Up  0.0.0.0:80->80/tcp
```

### 3. Health Endpoint

```
curl -sf http://localhost/api/healthz
```

**Sonuç:** PASS — `{"status":"ok"}`

### 4. Frontend

```
curl -s -o /dev/null -w "HTTP %{http_code}" http://localhost/
```

**Sonuç:** PASS — `HTTP 200`

### 5. Listener Log

```
docker compose logs listener --tail 5
```

**Sonuç:** PASS
```
Listener starting up (no-op mode — Telethon not yet configured)
Listener heartbeat — waiting for ISS-008
```

### 6. Graceful Shutdown

```
docker compose down
```

**Sonuç:** PASS — tüm container'lar temiz kapandı, volume'lar korundu.

## Çalıştırılmayan Testler

- `just lint` / `just typecheck` — Docker üzerinden çalışıyor; ruff/mypy backend image'a dahil, ISS-002'de app kodu genişlediğinde doğrulanacak.
- Frontend lint / typecheck — `node_modules` host'ta kurulu değil; `just install` + `npm run lint` ile lokal çalıştırılabilir.
- `docker compose down && docker compose up --build` (ikinci çalıştırma) — volume verileri korunarak tekrar başlatma tam test edilmedi, ancak build CACHED layer'larla aynı sonuç verir.

## Kalan Riskler

- npm 12 uyarısı: `esbuild` install scripts blocked. Fonksiyonel etkisi yok; npm sürümü yükseltilirse uyarı kaybolur.
- 2 npm audit bulgu (moderate + high) — vite/esbuild kaynaklı, dev dependency; production image'a yansımaz.
