# Architecture

## Overview

A Django 6 backend that tracks subscriptions across many third-party billing partners. Everything lives under [app/](../app/); `backend/` is the Django project, `api/` and `utils/` are support packages that are deliberately **not** in `INSTALLED_APPS`.

```
HTTP ──▶ uvicorn ──▶ backend.asgi ──▶ Django ──▶ /admin/  (Unfold)
                                              ├─▶ /api/v1/ (django-ninja)
                                              └─▶ /health/ (django-health-check)

Celery beat ──▶ Valkey ──▶ Celery worker ──▶ tasks
Django      ──▶ Valkey (cache, Constance)
Django      ──▶ Postgres
```

## Apps

| App              | Purpose                                                                                                             |
| ---------------- | ------------------------------------------------------------------------------------------------------------------- |
| `partners`       | `Partner` polymorphic base + one subclass per integration, holding that partner's credentials                       |
| `subscriptions`  | `Subscription` polymorphic base + one subclass per partner, plus `SubscriptionPeriod`                               |
| `users`          | Custom `User`, addresses, agreements, identity documents, polymorphic credentials                                   |
| `profiles`       | `Profile`, `Character`, `ProfileLimit`                                                                              |
| `coupons`        | `CouponCampaing` (polymorphic), `CouponCode`, `CouponRedemption`                                                    |
| `territories`    | `Region` — country groupings                                                                                        |
| `authentication` | `JWTSession`, `DeviceCodeSession`                                                                                   |
| `tasks`          | No models of its own; registers `django_celery_beat` schedule models with `simple_history` and re-skins their admin |

## The Partner ⇄ Subscription pairing

Both `Partner` and `Subscription` are `django-polymorphic` hierarchies with one subclass per integration. They are matched **by naming convention**, enforced at save time rather than by a foreign-key constraint:

1. [`Subscription.get_expected_partner_code()`](../app/subscriptions/models/subscription.py) maps a subclass name to a `PartnerCode` — `"StripeSubscription"` → `PartnerCode.STRIPE`.
2. [`BasePolymorphicModel.validate_partner_code()`](../app/utils/models.py) runs on every `full_clean()`/`save()` and raises `ValidationError` if the attached partner's code doesn't match.
3. [`PartnerCodeFilterMixin`](../app/utils/admin.py) applies the same rule in the admin, scoping the partner dropdown so a Stripe subscription can only be attached to a Stripe partner.

This is the single guard keeping the two hierarchies aligned. It is covered by `tests/utils/test_models.py`.

Partner credentials live in **encrypted database columns** (`utils.fields.EncryptedTextField`, Fernet-backed), never in settings or environment variables.

## Admin

Layered, in this order: `django-unfold` (theme and widgets) → `django-import-export` → `django-guardian` (object permissions) → `django-simple-history` (audit) → `django-polymorphic` (parent/child admin). Shared base classes live in [app/utils/admin.py](../app/utils/admin.py); nearly every admin class inherits from one of them, which is what appends `created_at`/`updated_at` to list displays and readonly fields automatically.

Runtime settings are edited through `django-constance` at `/admin/constance/config/`.

## API

`django-ninja` is mounted at `/api/v1/` ([app/api/config.py](../app/api/config.py)). Docs are open locally and behind `staff_member_required` elsewhere. Routers are registered in [app/api/routers/](../app/api/routers/__init__.py); each lives in the app that owns its primary model, as a module in that app's `views/` package. Registration order matters — nested prefixes such as `/user/profiles` are mounted before `/user`.

Three groups are **aggregators** rather than single routers, each fanning out to one sub-router per partner: `/webhooks` (inbound callbacks), `/partners` (partner-driven routes) and `/subscriptions` (purchases). They are hand-maintained lists — see [partners.md](partners.md).

The contract, the credential rules and the async traps are in [api.md](api.md). Outstanding work is tracked in [roadmap.md](roadmap.md), which is temporary and should be deleted once it is empty.

Authentication is JWT ([app/api/security.py](../app/api/security.py) → [app/authentication/service.py](../app/authentication/service.py) → [app/utils/auth.py](../app/utils/auth.py)). `Partner.api_key` is the **inbound** partner credential, resolved through a deterministic hash column; every per-partner configuration field is **outbound**. See [api.md](api.md).

## Celery

[app/backend/celery.py](../app/backend/celery.py) defines the app; [app/backend/\_\_init\_\_.py](../app/backend/__init__.py) imports it so `@shared_task` binds correctly. Valkey is both broker and result backend, on a **different logical database** from the cache so queued tasks are never touched by cache eviction.

Task discovery runs twice: `autodiscover_tasks()` for `INSTALLED_APPS`, then `autodiscover_tasks(["utils"])` — `utils` is not a Django app, so it would otherwise be skipped.

The beat schedule lives in the database (`django_celery_beat`'s `DatabaseScheduler`) and is seeded by a data migration in the `tasks` app, so a fresh deployment sweeps without any operator setup. That also means **the sweeps start running on first deploy** — disable the `PeriodicTask` row in the admin if an idle install is wanted.

Current tasks:

- `subscriptions.expire_ended_subscriptions` — sweeps active subscriptions whose most recent period has ended
- `utils.send_email` — sends mail off the request path, with Celery-level retry

Schedules are managed in the admin via `django_celery_beat`'s `DatabaseScheduler`, so a new periodic task needs no deploy.

## Async

Services are largely `async` and use Django's async ORM. Two constraints follow:

- Sync foreign-key traversal (`subscription.user`) raises `SynchronousOnlyOperation` in async code — pass `user_id` instead, which is why `SubscriptionService.check_subscription_limits` accepts `User | int`.
- A Constance read on a cold cache does a synchronous query and raises the same error inside an async context.

## Related

- [api.md](api.md) — the API contract and the rules that are easy to break
- [roadmap.md](roadmap.md) — temporary: outstanding work
- [msisdn.md](msisdn.md) — how phone identifiers are stored and resolved
- [configuration.md](configuration.md) — the two config layers
- [partners.md](partners.md) — adding or removing a partner
- [deployment.md](deployment.md) — image, compose topology, releases
