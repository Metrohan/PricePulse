# PricePulse

Self-hosted Telegram deal & discount tracker. Monitors joined Telegram channels in real time, filters noisy deal feeds with keyword rules (`include`, `required`, `exclude`) and Turkish text normalization, and sends instant Telegram bot alerts when a tracked product matches.

## Features

- **Real-time channel listener:** Uses Telethon (user session) to listen to configured Telegram channels and a Telegram bot to deliver instant notifications.
- **Turkish-aware keyword matching:** Normalizes Turkish characters (`İ/I/ı`, `ğ/ş/ü/ö/ç`), enforces word boundaries, and supports `include` (OR), `required` (AND), and `exclude` (veto) rules per tracked product.
- **Web dashboard:** React + FastAPI interface for managing tracked products, rules, match history, Telegram account linking, and admin channel lists.
- **Invite-only & self-hosted:** Runs locally or on your own server with Docker Compose and PostgreSQL.

## Stack

- **Backend:** FastAPI, SQLAlchemy, Alembic, PostgreSQL 16
- **Listener:** Python, Telethon (MTProto user client + bot client)
- **Frontend:** React, TypeScript, Vite (static Nginx build in production)
- **Proxy:** Nginx

## Quick Start

```bash
# 1. Generate .env with random secrets (mode 600)
just init
# Fill in TELEGRAM_API_ID, TELEGRAM_API_HASH, TELEGRAM_BOT_TOKEN, BOT_USERNAME, and SEED_*
# Note: wrap any password containing '$' in single quotes in .env

# 2. Build and start services (development)
just dev
just migrate
just seed

# 3. Link your Telegram user account via QR code (one-time)
just telegram-login

# 4. Find the marked (-100...) IDs of your joined deal channels
just list-channels
```

## Production Deployment (Self-Hosted)

```bash
just init
# Set APP_ENV=production and FRONTEND_ORIGIN=https://deals.example.com in .env

docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.yml -f docker-compose.prod.yml run --rm api alembic upgrade head
docker compose -f docker-compose.yml -f docker-compose.prod.yml run --rm api python -m app.seed

# One-time interactive QR login for the Telethon listener:
docker compose -f docker-compose.yml -f docker-compose.prod.yml stop listener
docker compose -f docker-compose.yml -f docker-compose.prod.yml run --rm -it listener python qr_login.py
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d listener
```

The production compose binds Nginx to `127.0.0.1:8085` by default (`PRICEPULSE_PORT`). Place a TLS-terminating reverse proxy in front of it (see `deploy/pricepulse.nginx.conf.example`). To print your joined channel IDs in production, run `list_channels.py` inside the `listener` container (stopping `listener` briefly to avoid SQLite lock).

## Checks

```bash
just check   # lint + typecheck + tests across backend, listener, and frontend
```
