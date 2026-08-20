# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Valkey service, used as the Django cache, the Constance backing store and the Celery broker/result backend.
- Celery wiring — app instance, worker and beat containers, `DatabaseScheduler` so schedules are managed in the admin, `django-structlog` Celery integration, and a Celery health check.
- `subscriptions.expire_ended_subscriptions` task, sweeping active subscriptions whose most recent period has ended.
- Email support — environment-driven SMTP settings, a console backend for local development, a `send_email` helper with HTML templates, a Celery task with broker-scheduled retry, and a mail health check.
- Admin dashboard on the index page: user and subscription counts, a 30-day new-subscription trend chart, and breakdowns by partner and status.
- JWT settings are now tunable in the admin, with a *Generate* button for the secret key and a constrained algorithm picker.
- `CORS_ALLOWED_ORIGINS` is editable in the admin and applies without a restart.
- Configurable log level via `LOGGING__LEVEL`.
- `CLAUDE.md` and a `docs/` folder covering architecture, partners, configuration, deployment and dependencies.
- Coverage configuration, and tests for the CORS origin list, admin mixins, model validation, mail, Celery tasks, the dashboard, and admin page rendering.

### Changed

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
- `ty` was silently checking no files at all due to a path resolution bug in its configuration.
- Deprecated `typing` aliases and pre-PEP-695 generics.

## [1.0.0]

### Added

- Initial release.

[Unreleased]: https://github.com/guimorone/subscription-manager/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/guimorone/subscription-manager/releases/tag/v1.0.0
