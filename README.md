# Subscription Manager

Unified Subscription Manager System for all apps

## Documentation

- [CLAUDE.md](CLAUDE.md) — conventions and gotchas for working in this repo
- [CHANGELOG.md](CHANGELOG.md) — release history
- [docs/architecture.md](docs/architecture.md) — apps, the partner/subscription pairing, Celery topology
- [docs/api.md](docs/api.md) — the v1 HTTP API contract and the rules that are easy to break
- [docs/roadmap.md](docs/roadmap.md) — **temporary**: outstanding work, delete once it is all done
- [docs/image.md](docs/image.md) — running the published container image
- [docs/partners.md](docs/partners.md) — adding or removing a partner integration
- [docs/msisdn.md](docs/msisdn.md) — how phone identifiers are stored and resolved
- [docs/configuration.md](docs/configuration.md) — environment vs. admin-editable settings
- [docs/deployment.md](docs/deployment.md) — image, compose topology, releases
- [docs/dependencies.md](docs/dependencies.md) — upgrading, pins, lint suppressions

## Run the published image

No checkout required. The role is chosen by the command, and with `ENVIRONMENT=local` any
missing secret is generated at boot:

```bash
docker run --rm -p 8000:8000 -e ENVIRONMENT=local ghcr.io/guimorone/subscription-manager:latest
```

`worker`, `beat` and `migrate` select the other roles. Read [docs/image.md](docs/image.md)
before using it for anything you intend to keep — generated secrets are ephemeral, and a
multi-container setup must set them explicitly.

## Requirements

- Python 3.14
- [uv](https://github.com/astral-sh/uv)
- Docker & Docker Compose

## Setup

1. **Install dependencies:**

   ```bash
   make sync
   ```

2. **Configure environment:**
   - Copy `app/.env.example` to `app/.env`
   - Generate a Django secret key:

     ```bash
     cd app && uv run python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
     ```

   - Generate an encryption secret key:

     ```bash
     cd app && uv run python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
     ```

   - Generate a JWT secret key (must be at least 32 bytes to avoid InsecureKeyLengthWarning):

     ```bash
     cd app && uv run python -c "import secrets; print(secrets.token_hex(32))"
     ```

   - Update `DJANGO__SECRET_KEY` in `app/.env` with the generated Django secret key
   - Update `DJANGO__ENCRYPTION_SECRET_KEY` in `app/.env` with the generated encryption secret key
   - Update `JWT__SECRET_KEY` in `app/.env` with the generated JWT secret key
   - Update `CACHE__*`, `EMAIL__*` and `LOGGING__LEVEL` as needed — see [docs/configuration.md](docs/configuration.md)

3. **Start services:**

   **Option A - Backing services only (for local development):**

   ```bash
   make docker-db
   ```

   Starts Postgres and Valkey. Both are required — Valkey backs the cache, the runtime settings and the Celery broker.

   **Option B - All services (app + database + cache + Celery worker & beat):**

   ```bash
   make docker-up
   ```

## Makefile Commands

### Development

- `make sync` - Install/update dependencies and setup pre-commit hooks
- `make run` - Start Django development server
- `make migrate` - Run database migrations
- `make makemigrations` - Create new database migrations
- `make collectstatic` - Collect the static files

### Code Quality

- `make lint` - Run all pre-commit hooks (ruff, ty, etc.)
- `make clean` - Remove cache files and `__pycache__` directories

### Testing

- `make test` - Run all tests with pytest
- `make test-cov` - Run tests with coverage report

### Dependencies

- `make upgrade-packages` - Upgrade all packages to latest versions

### Docker

- `make docker-up` - Start all services (app + Postgres + Valkey + Celery worker & beat)
- `make docker-db` - Start only the backing services (Postgres + Valkey)
- `make docker-down` - Stop all services
- `make docker-clean` - Stop services and remove volumes/images

## Development Workflow

1. **Initial setup:**

   ```bash
   make sync
   make docker-db  # Postgres + Valkey
   make migrate
   ```

2. **Run the development server:**

   ```bash
   make run
   ```

3. **Run tests:**

   ```bash
   make test
   ```

4. **Before committing:**

   ```bash
   make lint
   ```
