# Configuration

Two layers, chosen by how often a value changes and who should change it.

| Layer           | Where                             | Changes require | Use for                                                                             |
| --------------- | --------------------------------- | --------------- | ----------------------------------------------------------------------------------- |
| **Environment** | `app/.env`, via pydantic-settings | a restart       | secrets, infrastructure endpoints, anything needed before the database is reachable |
| **Constance**   | `/admin/constance/config/`        | nothing         | operational knobs an admin should tune live                                         |

## Environment

[app/utils/config.py](../app/utils/config.py) defines a `Config(BaseSettings)` with nested sections, instantiated once as the module-level `config`. Nesting uses a `__` delimiter, so `API__DOCS__TITLE` maps to `config.api.docs.title`.

Copy [app/.env.example](../app/.env.example) to `app/.env` and fill it in.

| Prefix        | Covers                                                                                         |
| ------------- | ---------------------------------------------------------------------------------------------- |
| `ENVIRONMENT` | `local` / `staging` / `production` — drives log rendering, CORS, and the email backend default |
| `API__`       | docs title and description                                                                     |
| `DJANGO__`    | `SECRET_KEY`, `ENCRYPTION_SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS__0..n`                          |
| `DATABASE__`  | Postgres connection                                                                            |
| `CACHE__`     | Valkey host/port/password, `DB` for the cache, `CELERY_DB` for the broker                      |
| `LOGGING__`   | `LEVEL`                                                                                        |
| `EMAIL__`     | SMTP settings — see below                                                                      |
| `JWT__`       | signing defaults, overridable in Constance                                                     |

`extra="ignore"` is set, so `.env` may carry variables the app doesn't read — `DJANGO_SUPERUSER_*` is consumed only by the container entrypoint.

Generate the three secrets:

```bash
cd app
uv run python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
uv run python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
uv run python -c "import secrets; print(secrets.token_hex(32))"
```

`DJANGO__ENCRYPTION_SECRET_KEY` must be a valid Fernet key — it is passed to `Fernet()` at import time, so a malformed value stops the app booting.

## Constance

Backed by the database and cached in Valkey. Constance is read on **every request**, so a shared cache is mandatory — it explicitly rejects `LocMemCache` as per-process.

| Key                                                                                        | Meaning                                              |
| ------------------------------------------------------------------------------------------ | ---------------------------------------------------- |
| `MAX_ACTIVE_SUBSCRIPTIONS_PER_USER` / `MAX_ACTIVE_SESSIONS_PER_USER`                       | blank = unlimited                                    |
| `MIN_APP_VERSION`                                                                          | minimum client version                               |
| `CORS_ALLOWED_ORIGINS`                                                                     | one origin per line; applies immediately, no restart |
| `JWT_*`                                                                                    | blank = use the `JWT__*` environment value           |
| `SEND_INVOICES_VIA_ERP`, `SUBSCRIPTION_KINDS_TO_SEND_INVOICE`, `SEND_MESSAGES_VIA_WEBHOOK` | feature toggles                                      |

### Reading Constance safely

Resolve values **inside** functions, never at module scope — [app/utils/cors.py](../app/utils/cors.py) and [app/utils/auth.py](../app/utils/auth.py) are the reference implementations. Two reasons: `utils/auth.py` is imported by a migration and must stay importable against an empty database, and a value bound at import would never pick up an admin edit.

`ConstanceAllowedOrigins` is a `Sequence` that re-reads on every access rather than a `SimpleLazyObject`, which memoises. `django-cors-headers` reads `CORS_ALLOWED_ORIGINS` per request, so this is what makes admin edits take effect live.

**In async code**, a Constance read on a cold cache performs a synchronous query and raises `SynchronousOnlyOperation`. Tests covering async services patch the module's imported `config` instead.

## JWT: environment default, Constance override

All four JWT settings resolve Constance-first, falling back to the environment when the Constance value is blank. A fresh database therefore never has an empty signing key.

The admin's _Generate_ button on `JWT_SECRET_KEY` fills the field client-side via `crypto.getRandomValues`; the value only persists on **Save**.

**Rotating the secret invalidates every outstanding access and refresh token.** Because Constance is cached in Valkey rather than per-process memory, the rotation reaches all workers at once.

## Email

Environment only — deliberately not in Constance, which stores values unencrypted in the `constance_constance` table and renders them into admin HTML. The SMTP password never belongs there.

Leave `EMAIL__BACKEND` blank: local environments get the console backend, everything else gets SMTP. `/health/` reports mail reachability.

> Django 6.1 deprecates every `EMAIL_*` setting in favour of a `MAILERS` dict, removed in 7.0. This project is pinned `<6.1` by `django-celery-beat`, so `EMAIL_*` is correct today — migrate both together. See [dependencies.md](dependencies.md).

## Why CSRF_TRUSTED_ORIGINS stays in the environment

`CORS_ALLOWED_ORIGINS` can be dynamic because `django-cors-headers` re-reads it per request. `CSRF_TRUSTED_ORIGINS` cannot: Django's CSRF middleware computes `csrf_trusted_origins_hosts` as a `cached_property` on the middleware instance, built once per process. It is derived from `DJANGO__ALLOWED_HOSTS`.

## Related

- [architecture.md](architecture.md) — where these values are consumed
- [deployment.md](deployment.md) — container overrides
