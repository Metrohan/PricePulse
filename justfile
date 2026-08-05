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

# --- Meto Agent Control Plane ---

task id title:
    meto-ai task "{{id}}" "{{title}}"

next id="":
    meto-ai next "{{id}}"

review id="":
    meto-ai review "{{id}}"

checkpoint id="":
    meto-ai checkpoint "{{id}}"

doctor:
    meto-ai doctor
