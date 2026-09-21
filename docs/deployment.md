# Deployment

## Image

Two-stage build from `ghcr.io/astral-sh/uv:python3.14-alpine`, ~354MB.

The builder stage installs `build-base cargo rust libffi-dev openssl-dev postgresql-dev` because **`cryptography` and `psycopg-binary` publish no musllinux wheels for cp314** — on Alpine they compile from source. The runtime stage carries only `curl libffi libpq openssl`, so the Rust toolchain never reaches the final image.

```bash
docker compose build
docker compose up -d
```

The image runs as the unprivileged `app` user (uid 10001), exposes 8000, and declares a `HEALTHCHECK` against `/health/`. OCI labels are set — `org.opencontainers.image.source` in particular, which is what links a ghcr package back to the repository and lets it inherit repo permissions.

`docker-entrypoint.sh` runs migrations, creates a superuser if `DJANGO_SUPERUSER_*` are set, populates history, clears stale Constance keys, collects static files, then `exec`s uvicorn so PID 1 forwards `SIGTERM` and shutdown is graceful.

> Migrations are **applied**, never generated, at container start. Run `make migrate` locally and commit the result — generating schema inside a running image is non-deterministic.

## Compose topology

| Service         | Role                                                                                                                                                                                                                                                                          |
| --------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `postgres_db`   | Postgres 18. Volume mounts at `/var/lib/postgresql` — 18+ puts data in a versioned subdirectory and mounting `/data` makes it restart-loop. `max_locks_per_transaction=512` is required by the test suite, which builds the whole schema in one transaction per xdist worker. |
| `valkey`        | Cache, Constance backing store, and Celery broker/result backend — on separate logical databases                                                                                                                                                                              |
| `app`           | uvicorn, workers scaled to `2 × nproc + 1` clamped to 2–8                                                                                                                                                                                                                     |
| `celery_worker` | Task execution                                                                                                                                                                                                                                                                |
| `celery_beat`   | `DatabaseScheduler`, so schedules are managed in the admin                                                                                                                                                                                                                    |

Both Celery services override the entrypoint (it is web-only) and wait on `app` with `service_started` — **not** `service_healthy`. The app's health check includes a Celery ping, so gating on health would deadlock: the worker would wait for an app that cannot become healthy until the worker is up.

```bash
make docker-up      # everything
make docker-db      # backing services only, for local development
make docker-down
make docker-clean   # also drops volumes and images
```

## Publishing to ghcr — not yet wired

There is **no `.github/` directory and no workflow committed.** The image builds locally; this is the procedure to adopt when you want CI publishing.

Target: `ghcr.io/guimorone/subscription-manager`.

Use `docker/metadata-action` to derive tags and `docker/build-push-action` to build and push. `GITHUB_TOKEN` with `permissions: packages: write` is sufficient — no additional secrets.

```yaml
on:
  push:
    branches: [main]
    tags: ['v*']
  pull_request:

tags: |
  type=ref,event=branch
  type=semver,pattern={{version}}
  type=semver,pattern={{major}}.{{minor}}
  type=sha
```

Build on pull requests without pushing, so a broken Dockerfile is caught before merge. Note the build compiles `cryptography` from source on Alpine, so budget several minutes and cache the uv layer.

## Releases

`version` in [app/pyproject.toml](../app/pyproject.toml) is the single source of truth — it is read at runtime by `get_app_version()` and surfaced in the admin subheader and the API docs.

1. Bump `version`.
2. Move `CHANGELOG.md`'s `## [Unreleased]` content under a new `## [x.y.z] - YYYY-MM-DD` heading and update the compare links.
3. Commit and tag `vx.y.z`.
4. The GitHub Release body comes from that changelog section.

## Environment

Containers read `app/.env` via `env_file`, with `DATABASE__HOST` and `CACHE__HOST` overridden per service to the compose service names. See [configuration.md](configuration.md).

`app/.env` is gitignored and never reaches the image — `.dockerignore` excludes `**.env*` (verified with a probe build).

## Base image

Both build stages run on `ghcr.io/astral-sh/uv:python3.14-trixie-slim` (Debian 13).

It was Alpine until `iptocc` was added. That package publishes manylinux, macOS and Windows wheels but **no musllinux wheel**, so on a musl base it fell back to the source distribution and compiled a Rust crate on every image build. Moving to a glibc base makes it a prebuilt wheel again.

The trade is a larger image for faster, more reproducible builds. If you ever move back to Alpine, the builder stage needs `cargo` and `rust` reinstated, and every image build pays that compile.

Debian package names differ from Alpine's, so the two stages install `build-essential`/`libpq-dev` and `curl`/`libpq5` respectively, clean up `/var/lib/apt/lists/*` rather than `/var/cache/apk/*`, and create the unprivileged user with `groupadd`/`useradd -r` rather than `addgroup`/`adduser -S`.

## Related

- [configuration.md](configuration.md)
- [dependencies.md](dependencies.md)
