# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0]

### Added

- Valkey service, used as the Django cache, the Constance backing store and the Celery broker/result backend.
- Celery wiring — app instance, worker and beat containers, `DatabaseScheduler` so schedules are managed in the admin, `django-structlog` Celery integration, and a Celery health check.
- `subscriptions.expire_ended_subscriptions` task, sweeping active subscriptions whose most recent period has ended.
- Email support — environment-driven SMTP settings, a console backend for local development, a `send_email` helper with HTML templates, a Celery task with broker-scheduled retry, and a mail health check.
- Admin dashboard on the index page: user and subscription counts, a 30-day new-subscription trend chart, and breakdowns by partner and status.
- JWT settings are now tunable in the admin, with a _Generate_ button for the secret key and a constrained algorithm picker.
- `CORS_ALLOWED_ORIGINS` is editable in the admin and applies without a restart.
- Configurable log level via `LOGGING__LEVEL`.
- `CLAUDE.md` and a `docs/` folder covering architecture, partners, configuration, deployment and dependencies.
- Prettier runs in `make lint` via `bunx`, formatting Markdown, JSON and YAML alongside `ruff` for Python.
- `iptocc` for offline IP-to-country resolution, used to annotate request logs.
- **The application is published as a container image** at `ghcr.io/guimorone/subscription-manager` for `linux/amd64` and `linux/arm64`. One image serves every role — no argument runs the web server, `worker` and `beat` run Celery, `migrate` applies migrations and exits, and anything else is executed verbatim. With `ENVIRONMENT=local` a missing secret is generated at boot; outside it, a missing secret is a hard failure. See [docs/image.md](docs/image.md).
- GitHub workflows: `ci.yml` runs the linters and tests on pull requests to `main`, and `release.yml` reuses those checks before publishing the image, tagging the repository and creating a release whose notes come from this changelog.
- MSISDN normalization (`utils/msisdn.py`) — one canonical spelling on write, candidate resolution on read, a per-country rule registry, and masking for logs. See [docs/msisdn.md](docs/msisdn.md).
- `Partner.api_key` is now resolvable from an inbound key. It carries a deterministic companion hash plus a four-character suffix for display, so a partner is found with one indexed lookup and no decryption.
- Coverage configuration, and tests for the CORS origin list, admin mixins, model validation, mail, Celery tasks, the dashboard, and admin page rendering.

### Changed

- **The carrier partner on a phone number credential is now optional.** It was a required foreign key; it is now nullable with `on_delete=SET_NULL`, so a credential survives the removal of the carrier it was provisioned through. Stored numbers are canonicalized on write and a unique constraint keeps one number to one user.
- The base image moved from Alpine to Debian Trixie, because `iptocc` publishes no musllinux wheel. See [docs/deployment.md](docs/deployment.md).
- **`httpx` replaced by `httpx2`**, its maintained successor. `utils/http.py` and the Brazilian postcode lookup use the new module; the API surface we rely on is unchanged.
- **Uvicorn and Celery now log through structlog.** Both configure their own loggers at startup with `propagate: False`, and the project's `LOGGING` never named them, so their records bypassed the shared formatter and stayed plain text while everything else was JSON. Worker-process and request logs are now structured; the two lines uvicorn's master process emits before it imports the application remain plain, because no Django configuration exists yet at that point.
- **Breaking — Constance keys renamed.** `SEND_INVOICES_VIA_SANKHYA` → `SEND_INVOICES_VIA_ERP`, `SEND_MESSAGES_VIA_SLACK` → `SEND_MESSAGES_VIA_WEBHOOK`. Existing values are not migrated; re-set them after upgrading.
- All dependencies updated to their latest versions. Django is held below 6.1 until [django-celery-beat supports it](https://github.com/celery/django-celery-beat/issues/1079).
- **Breaking — migrations were regenerated from scratch.** The previous migration history is gone; this upgrade path assumes a fresh database.
- `PartnerCode` members are keyed by slug instead of by position in `PARTNER_CODE_CHOICES`, so reordering that tuple can no longer silently remap partner codes.
- Logging is environment-aware: coloured console output locally, single-line JSON elsewhere, with third-party records enriched consistently and noisy loggers quietened.
- `SubscriptionService.check_subscription_limits` accepts a user id as well as a `User`, matching how `activate_subscription` already called it.
- Admin accent colour changed to green.
- Project renamed throughout to Subscription Manager.

### Removed

- **Breaking — the `daileon`, `viu_mtn_ghana`, `viu_omantel` and `viu_safaricom` partners.** Their partner and subscription models, admin, services and codes are gone. Rows carrying those codes are no longer valid.
- Company-specific branding — hardcoded CORS origins, the company website link, vendor names in settings keys, and the brand colour palette.

### Fixed

- **The Docker image could not be built.** The dependency files were copied from the wrong directory; the image also referenced a non-existent user, pointed its entrypoint at the wrong path, and ran management commands from the wrong working directory.
- **The admin sidebar was broken.** A vendored copy of an old Unfold skeleton template shadowed the current one and loaded assets that no longer exist.
- **The Constance settings page returned a server error** because a custom widget template was unreachable by Django's form renderer.
- Postgres 18 failed to start due to its changed data directory convention, and the test suite exhausted the default lock limit.
- **Ages were computed a year low for part of every day.** `calculate_age` measured against the machine's local date while the project runs `USE_TZ = True` with `TIME_ZONE = "UTC"`, so in the hours where the two calendars disagree a profile read as a year younger — which also let it pass a character age range it should have failed. It now measures in the configured timezone.
- **The user-credential dataset on the user page raised an error when searched.** It reached through `phonenumbercredential__msisdn`, which is not the reverse accessor for the child model.
- `ty` was silently checking no files at all due to a path resolution bug in its configuration.
- Deprecated `typing` aliases and pre-PEP-695 generics.
- **`ruff` was pinned below 0.16.4 for the wrong reason.** The upgrade did not fail because of the
  package; an editor-spawned `ruff` language server holds `ruff.exe` open on Windows, which blocks
  the reinstall. The cap is lifted and `ruff` tracks latest again.

[1.0.0]: https://github.com/guimorone/subscription-manager/releases/tag/v1.0.0
