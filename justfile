set shell := ["bash", "-cu"]

default:
    @just --list

# Install frontend dependencies locally (for IDE support / outside Docker)
install:
    cd frontend && npm ci

# Start all services in development mode (hot-reload enabled via override)
dev:
    docker compose up --build

# Stop and remove containers
down:
    docker compose down

# Stop and remove containers + volumes (destructive: wipes DB data)
down-volumes:
    docker compose down -v

# Build all images without starting
build:
    docker compose build

# --- Code quality (run inside Docker so toolchain version matches) ---

lint:
    docker compose run --rm api python -m ruff check app/
    docker compose run --rm listener python -m ruff check . --exclude tests
    cd frontend && npm run lint

typecheck:
    docker compose run --rm api python -m mypy app/ --ignore-missing-imports
    docker compose run --rm listener python -m mypy . --exclude tests --ignore-missing-imports
    cd frontend && npm run typecheck

test:
    docker compose run --rm api python -m pytest tests/ -v
    docker compose run --rm listener python -m pytest tests/ -v
    cd frontend && npm run test

check: lint typecheck test

# --- Database ---

# Run Alembic migrations (applied inside the api container)
migrate:
    docker compose run --rm api alembic upgrade head

# Show current migration revision
db-revision:
    docker compose run --rm api alembic current

# Idempotently provision the configured fixed admin and member accounts
seed:
    docker compose run --rm api python -m app.seed

# --- Self-hosting helpers ---

# Bootstrap .env from .env.example with generated random secrets (chmod 600)
init:
    python3 scripts/init_env.py

# One-time interactive Telegram QR login (writes Telethon session to volume)
telegram-login:
    docker compose stop listener || true
    docker compose run --rm -it listener python qr_login.py

# List joined Telegram channels/groups with their marked (-100...) IDs
list-channels:
    docker compose stop listener || true
    docker compose run --rm listener python list_channels.py
    docker compose start listener || true
