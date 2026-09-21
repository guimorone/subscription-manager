# Running the published image

The application ships as a single image on GitHub Container Registry:

```bash
docker pull ghcr.io/guimorone/subscription-manager:latest
```

It is published for `linux/amd64` and `linux/arm64` on every push to `main`.

## Pick a tag

| Tag           | Moves?                   | Use for                    |
| ------------- | ------------------------ | -------------------------- |
| `latest`      | every merge to `main`    | trying it out              |
| `1.0.0`       | when the version changes | pinning to a release       |
| `sha-abc1234` | never                    | reproducing an exact build |

`latest` tracks whatever merged most recently. Pin the version or the SHA for anything you
care about keeping stable.

## One image, four roles

The role is chosen by the command, not by a separate image. The web server is the default.

| Command           | What runs                                                        |
| ----------------- | ---------------------------------------------------------------- |
| _(none)_ or `web` | uvicorn serving the admin and the API, after optional migrations |
| `worker`          | a Celery worker                                                  |
| `beat`            | Celery beat with the database scheduler                          |
| `migrate`         | applies migrations, then exits                                   |

Anything else is executed verbatim, so management commands and a shell still work:

```bash
docker run --rm ghcr.io/guimorone/subscription-manager:latest python manage.py shell
docker run --rm ghcr.io/guimorone/subscription-manager:latest sh
```

Extra arguments after `worker` or `beat` are passed through to Celery:

```bash
docker run --rm ghcr.io/guimorone/subscription-manager:latest worker --concurrency 4
```

Only the `web` role runs migrations, creates the superuser or touches history. A worker or beat
container never does, so they cannot race each other at startup.

## Trying it out

With `ENVIRONMENT=local`, any missing secret is generated at boot so the container starts with
no configuration at all:

```bash
docker run --rm -p 8000:8000 -e ENVIRONMENT=local ghcr.io/guimorone/subscription-manager:latest
```

**Read the warnings it prints.** A generated key lives only as long as that container:

- Every container generates a _different_ value, so web, worker and beat will disagree with each
  other. Set the secrets explicitly as soon as more than one role runs.
- Anything written to an encrypted column with a generated `DJANGO__ENCRYPTION_SECRET_KEY`
  becomes permanently unreadable once the container is replaced.

Outside `local`, a missing secret is a hard failure that names the variable rather than a silent
fallback.

## Environment

Settings use a `__` delimiter for nesting, so `API__DOCS__TITLE` maps to `config.api.docs.title`.
See [configuration.md](configuration.md) for the full picture and which values belong in the
database instead.

| Variable                                                 | Required        | Notes                                                                    |
| -------------------------------------------------------- | --------------- | ------------------------------------------------------------------------ |
| `ENVIRONMENT`                                            | no              | `local`, `staging` or `production`. Defaults to `local`                  |
| `DJANGO__SECRET_KEY`                                     | outside `local` | Django signing key                                                       |
| `DJANGO__ENCRYPTION_SECRET_KEY`                          | outside `local` | **must be a valid Fernet key**; encrypts partner credentials             |
| `JWT__SECRET_KEY`                                        | outside `local` | signs access and refresh tokens                                          |
| `DJANGO__DEBUG`                                          | no              | never enable outside `local`                                             |
| `DJANGO__ALLOWED_HOSTS__0..n`                            | outside `local` | one host per index                                                       |
| `DATABASE__HOST` / `NAME` / `PORT` / `USER` / `PASSWORD` | yes             | Postgres                                                                 |
| `CACHE__HOST` / `PORT` / `PASSWORD`                      | no              | Valkey or Redis. Defaults to `127.0.0.1:6379`                            |
| `CACHE__DB` / `CACHE__CELERY_DB`                         | no              | the cache and the Celery broker must use **different** logical databases |
| `RUN_MIGRATIONS`                                         | no              | `true` by default; set `false` to migrate as a separate step             |
| `UVICORN_WORKERS`                                        | no              | derived from CPU count, clamped to 2–8                                   |
| `CELERY_LOG_LEVEL`                                       | no              | defaults to `INFO`                                                       |
| `DJANGO_SUPERUSER_USERNAME` / `EMAIL` / `PASSWORD`       | no              | all three create a superuser on first `web` boot                         |
| `EMAIL__*`                                               | no              | leave `EMAIL__BACKEND` blank for the console backend locally             |
| `LOGGING__LEVEL`                                         | no              | defaults to `INFO`                                                       |

Generate the three secrets with:

```bash
docker run --rm ghcr.io/guimorone/subscription-manager:latest python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
docker run --rm ghcr.io/guimorone/subscription-manager:latest python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
docker run --rm ghcr.io/guimorone/subscription-manager:latest python -c "import secrets; print(secrets.token_hex(32))"
```

## A full stack

Valkey is required, not optional: it backs the cache, the runtime settings and the Celery broker.

```yaml
x-app: &app
  image: ghcr.io/guimorone/subscription-manager:latest
  restart: unless-stopped
  environment: &app-env
    ENVIRONMENT: production
    DJANGO__SECRET_KEY: ${DJANGO__SECRET_KEY:?set me}
    DJANGO__ENCRYPTION_SECRET_KEY: ${DJANGO__ENCRYPTION_SECRET_KEY:?set me}
    JWT__SECRET_KEY: ${JWT__SECRET_KEY:?set me}
    DJANGO__ALLOWED_HOSTS__0: http://localhost:8000
    DATABASE__HOST: postgres
    DATABASE__NAME: subscription_manager
    DATABASE__USER: admin
    DATABASE__PASSWORD: ${DATABASE__PASSWORD:?set me}
    CACHE__HOST: valkey
    CACHE__DB: 0
    CACHE__CELERY_DB: 1
  depends_on:
    postgres: { condition: service_healthy }
    valkey: { condition: service_healthy }

services:
  postgres:
    image: postgres:18-alpine
    command: -c max_locks_per_transaction=512
    environment:
      POSTGRES_DB: subscription_manager
      POSTGRES_USER: admin
      POSTGRES_PASSWORD: ${DATABASE__PASSWORD:?set me}
    volumes:
      - db-data:/var/lib/postgresql
    healthcheck:
      test: ['CMD-SHELL', 'pg_isready -U $${POSTGRES_USER} -d $${POSTGRES_DB}']
      interval: 5s
      retries: 5

  valkey:
    image: valkey/valkey:9-alpine
    command: valkey-server --save 60 1 --appendonly no
    volumes:
      - valkey-data:/data
    healthcheck:
      test: ['CMD-SHELL', 'valkey-cli ping | grep -q PONG']
      interval: 5s
      retries: 5

  app:
    <<: *app
    ports:
      - 8000:8000

  worker:
    <<: *app
    command: ['worker']
    environment:
      <<: *app-env
      RUN_MIGRATIONS: 'false'

  beat:
    <<: *app
    command: ['beat']
    environment:
      <<: *app-env
      RUN_MIGRATIONS: 'false'

volumes:
  db-data:
  valkey-data:
```

`max_locks_per_transaction` is raised because the schema is large enough to exhaust the default
limit when it is built in a single transaction.

## After it starts

- `/health/` reports every dependency. Add `?format=json` for a machine-readable body; it returns
  503 when any check fails, including when no Celery worker has connected yet.
- `/admin/` is the operator interface, and `/admin/constance/config/` holds the settings that are
  editable at runtime.
- `/api/v1/docs` serves the API documentation. Outside `local` it requires a staff login.

Periodic tasks are created in the admin under the scheduling models, so adding or retiming a
sweep needs no redeploy.

## Logs

Everything is rendered by one formatter: coloured console output when `ENVIRONMENT=local`,
single-line JSON everywhere else. Uvicorn and Celery records are routed through it too, so a log
aggregator sees one shape.

Two lines are the exception. Uvicorn's master process prints these before it imports the
application, so no Django configuration exists yet and they stay plain text:

```text
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Started parent process [1]
```

They appear once at startup and never per request. Passing `--log-config` would capture them, but
the shared formatter needs Python callables that a JSON or YAML log-config file cannot express, so
it would mean a second, partly duplicated logging configuration for two startup lines.

Access logs are set to `WARNING` deliberately — request logging is already handled with structured
context, so uvicorn's own access line would only duplicate it.

## Related

- [configuration.md](configuration.md) — environment versus runtime settings
- [deployment.md](deployment.md) — the image internals and the base-image choice
- [architecture.md](architecture.md) — what runs where
