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

- **Adding or removing a partner touches six hand-maintained lists.** See [docs/partners.md](docs/partners.md). `PartnerCode` keys off `PARTNER_CODE_LABELS[slug]` — never reintroduce positional indexing into `PARTNER_CODE_CHOICES`.
- **Configuration has two layers**: environment (pydantic-settings) and runtime (Constance, admin-editable). JWT settings use env as the default with Constance overriding. See [docs/configuration.md](docs/configuration.md).
- **Constance is read per request.** Reads hit Valkey, not the database. Never bind a Constance value at module scope — resolve it inside the function (see `utils/cors.py`, `utils/auth.py`).
- **Constance reads raise `SynchronousOnlyOperation` in async code on a cold cache.** Async services that need a Constance value are tested by patching the module's imported `config`.
- **Tests run with `--no-migrations`**, so a green suite says nothing about migration correctness — run `make migrate` for that.
- **Postgres needs `max_locks_per_transaction` raised** (set in `docker-compose.yml`); `--no-migrations` builds the whole schema in one transaction per xdist worker.
- `ty` suppresses three rules that no static checker can resolve without a django-stubs plugin. The rationale is in [docs/dependencies.md](docs/dependencies.md) — don't relitigate it.
- Django is pinned `<6.1` because `django-celery-beat` caps it. See the `# TODO` in `app/pyproject.toml`.
- **No `EncryptedTextField` can be queried.** Fernet embeds a random IV, so the same plaintext encrypts differently every time and `filter(field=value)` never matches. Use `HashedEncryptedTextField`, which keeps a deterministic companion hash. See [docs/api.md](docs/api.md).
- **`HashedCharField` hashes on query as well as on write.** Pass the **raw** value to a filter and let the field hash it; a pre-hashed value double-hashes and matches nothing.
- **`HashedEncryptedTextField` breaks MTI inheritance.** It assigns both companion fields the same `creation_counter`, so polymorphic children do not inherit them and fail `validate_unique` with `FieldDoesNotExist`. Declare the companion columns explicitly on the parent, as `Partner` does.
- **Constance reads inside async code raise `SynchronousOnlyOperation` on a cold cache.** Use the `a`-prefixed token helpers in `utils/auth.py`, or wrap the read in `sync_to_async`.
- **`BaseModel.save()` does not call `full_clean()`** — only `BasePolymorphicModel` does. A service writing a `BaseModel` subclass must call it itself, or model-level `clean()` validation silently never runs.
- **API middleware ordering is load-bearing.** `RequestIdMiddleware` and `ViewerCountryMiddleware` must sit immediately after `django_structlog.middlewares.RequestMiddleware`, which binds the request id and clears contextvars on the way out.
- **Two of the six partner lists are route aggregators** — `partners/views/webhooks.py` and `subscriptions/views/purchases.py`. A partner missing from one has models and admin but no HTTP surface, and nothing fails to say so. Inbound partner-driven routes sit in a third aggregator, `partners/views/partners.py`.
- **An `Annotated` ninja parameter needs its `Param` last.** `Annotated[str, AfterValidator(...), Header(...)]` works; reversing the two silently turns it into a **query** parameter. Import `Header`/`Query` from `ninja.params.functions` — the top-level names are generic aliases to the type checker.
- **The viewer country is header first, request address second**, resolved only by `resolve_viewer_country()` in `api/headers.py` and bound to the logs under `country`. A stored address is never consulted.
- **The already-subscribed guard must be called on the base `SubscriptionService`.** A partner subclass's manager sees only its own rows, so calling it on a subclass would allow a second subscription from a different partner.
- **Webhook signatures cover the literal request bytes.** Those operations declare no body schema and read `request.body` before anything parses it. `WebhookDelivery` records the event on both paths and swallows its own failures, so telemetry can never turn a handled callback into a 500.
- **The digible routes deliberately bypass the shared error envelope**, returning the partner's own `{response, error, detail}` shape with HTTP 200 on failure. They are the only exception; don't "fix" them.
- **Provider clients are stubs that raise.** Each method raises `ProviderNotImplemented` (502). Never make one return a plausible empty result — a purchase route would report success while creating no subscription.
- **Seeded `PeriodicTask` rows mean the sweeps run on first deploy.** That is intended; see [docs/architecture.md](docs/architecture.md).
- On Windows, `uv sync` can fail to replace `ruff.exe` because the editor's Ruff language server holds it open. Rename the binary rather than deleting it; see [docs/dependencies.md](docs/dependencies.md).

## Documentation

- [docs/architecture.md](docs/architecture.md)
- [docs/partners.md](docs/partners.md)
- [docs/configuration.md](docs/configuration.md)
- [docs/deployment.md](docs/deployment.md)
- [docs/dependencies.md](docs/dependencies.md)
