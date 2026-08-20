# CLAUDE.md

Guidance for Claude Code when working in this repository.

## Layout

Everything lives under [app/](app/). The repository root holds only tooling (`Makefile`, `Dockerfile`, `docker-compose.yml`, `.pre-commit-config.yaml`) and docs.

- `app/backend/` — Django project: `settings.py`, `urls.py`, `asgi.py`, `wsgi.py`, `celery.py`, `views.py`
- `app/api/` and `app/utils/` — support packages, **not** in `INSTALLED_APPS`
- The 8 Django apps: `partners`, `users`, `profiles`, `territories`, `subscriptions`, `coupons`, `tasks`, `authentication`
- `app/tests/` — mirrors the production package layout

`tasks` defines no models of its own; it registers `django_celery_beat`'s schedule models with `simple_history` and re-skins their admin.

## Commands

Always go through the `Makefile` — it `cd`s into `app/` and wraps `uv run`.

```bash
make sync              # install deps + pre-commit hooks
make lint              # pre-commit (ruff, ty) + manage.py check
make test              # pytest
make test-cov          # pytest with coverage
make migrate           # makemigrations + migrate
make docker-up         # full stack: app + postgres + valkey + worker + beat
make docker-db         # backing services only
```

Run `make lint` before committing.

## Conventions

- **Comments are rare.** Tagged and single-line when used: `# INFO:` / `# NOTE:` / `# TODO:`. Never restate what the code says. `backend/settings.py` uses bare section headers plus a docs URL instead.
- `ruff` with `line-length = 122`, double quotes, LF. `ty` for type checking. First-party import roots are listed in `[tool.ruff.lint.isort]`.
- Migrations are excluded from lint — they are `makemigrations` output.
- Docstrings are used sparingly, on non-obvious helpers only (see `utils/http.py`, `utils/mail.py`).

## Gotchas

- **Adding or removing a partner touches four hand-maintained lists.** See [docs/partners.md](docs/partners.md). `PartnerCode` keys off `PARTNER_CODE_LABELS[slug]` — never reintroduce positional indexing into `PARTNER_CODE_CHOICES`.
- **Configuration has two layers**: environment (pydantic-settings) and runtime (Constance, admin-editable). JWT settings use env as the default with Constance overriding. See [docs/configuration.md](docs/configuration.md).
- **Constance is read per request.** Reads hit Valkey, not the database. Never bind a Constance value at module scope — resolve it inside the function (see `utils/cors.py`, `utils/auth.py`).
- **Constance reads raise `SynchronousOnlyOperation` in async code on a cold cache.** Async services that need a Constance value are tested by patching the module's imported `config`.
- **Tests run with `--no-migrations`**, so a green suite says nothing about migration correctness — run `make migrate` for that.
- **Postgres needs `max_locks_per_transaction` raised** (set in `docker-compose.yml`); `--no-migrations` builds the whole schema in one transaction per xdist worker.
- `ty` suppresses three rules that no static checker can resolve without a django-stubs plugin. The rationale is in [docs/dependencies.md](docs/dependencies.md) — don't relitigate it.
- Django is pinned `<6.1` because `django-celery-beat` caps it. See the `# TODO` in `app/pyproject.toml`.

## Documentation

- [docs/architecture.md](docs/architecture.md)
- [docs/partners.md](docs/partners.md)
- [docs/configuration.md](docs/configuration.md)
- [docs/deployment.md](docs/deployment.md)
- [docs/dependencies.md](docs/dependencies.md)
