# Roadmap

> [!IMPORTANT]
> **This file is temporary. Delete it once everything under "Not finished" is done.**
>
> It exists only to carry unfinished work across sessions. It is not part of the permanent
> documentation, and anything in it that turns out to be a durable rule belongs in
> [api.md](api.md), [partners.md](partners.md) or [CLAUDE.md](../CLAUDE.md) instead — not here.
>
> When the last item is closed: move the i18n notes into a real `docs/i18n.md` (they are durable
> findings, not pending work), drop this file, and remove its entries from `README.md` and
> `docs/architecture.md`.

What is finished, what is not, and enough detail that the unfinished parts can be picked up cold.

## Finished

| Area                         | State                                                                                                                                                       |
| ---------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| API foundation               | Mounted at `/api/v1/`, error envelope, auth classes, middleware, throttling, log redaction                                                                  |
| `/sessions`                  | Complete — login, social, three store logins, device-code bind + exchange, anonymous, refresh, logout                                                       |
| `/user`, `/user/credentials` | Complete — registration, read/update/close, password and email change, availability checks, password reset, phone registration, email-credential attachment |
| `/user/profiles`             | Complete — list, create, read, update, delete, character image                                                                                              |
| `/user/subscriptions`        | Complete — status, billing history, cancel                                                                                                                  |
| `/coupons`                   | Complete — lookup, check, redeem, redeem/stripe, redeem/minu, with the region gate shared by check and redeem                                               |
| `/content`, `/utils`         | Complete — character list, country echo, Roku channel config                                                                                                |
| `/webhooks`                  | stripe, vizio, samsung_tv, samsung_galaxy_store, vindi — recorded on both paths. Apple and Google outstanding, see below                                    |
| `/partners` inbound          | Complete — digible (5), playhub (3), wister (5), minu (2), vizio sign-challenge                                                                             |
| `/subscriptions` purchases   | **Surface** complete and tested — routes, auth, validation, already-subscribed guard. Provider bodies are stubs, see below                                  |
| Celery sweep                 | `expire_ended_subscriptions` skips dunning statuses and applies a 24h lag; a data migration seeds its schedule                                              |
| Container image and CI       | One image with four roles, published multi-arch on every push to `main`                                                                                     |
| Carrier partner optional     | Nullable FK, MSISDN normalization — see [msisdn.md](msisdn.md)                                                                                              |

## Not finished

### 1. The six provider client bodies

Each client exists at `app/partners/<slug>/clients/<slug>.py` as a class with fully typed methods
whose bodies raise `ProviderNotImplemented` — a 502 with reason `provider_not_implemented`. **The
surface is finished; only the outbound HTTP calls are missing.** Filling one in must not change the
route, schema or status codes; tests pin that contract.

The methods raise rather than returning an empty result on purpose. A stub returning something
plausible would let a purchase route report success while creating no subscription.

| Client                     | Methods to implement                                                                                                                      |
| -------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| `StripeClient`             | `create_setup_intent`, `confirm_setup_intent`, `create_customer`, `create_subscription`, `cancel_subscription`, `get_price`, `get_coupon` |
| `AppleAppStoreClient`      | `verify_transaction`, `get_subscription_statuses`, `get_transaction_history`                                                              |
| `GooglePlayStoreClient`    | `get_subscription_purchase`, `acknowledge_purchase`, `cancel_subscription`                                                                |
| `SamsungGalaxyStoreClient` | `verify_purchase`, `get_subscription`, `cancel_subscription`                                                                              |
| `RokuClient`               | `verify_transaction`, `cancel_subscription`                                                                                               |
| `VindiClient`              | `create_customer`, `create_subscription`, `cancel_subscription`                                                                           |

Each purchase route currently calls its client and then raises the same 502 itself, because mapping
a provider response onto `SubscriptionData`/`PeriodData` is part of the same work. Removing that
trailing raise is the last step of implementing a client, not the first.

Every credential each client needs is **already a field on its partner model**, admin-editable and
encrypted where sensitive:

| Partner                | Credentials already present                                                       |
| ---------------------- | --------------------------------------------------------------------------------- |
| `stripe`               | `secret_key`, `webhook_secret`                                                    |
| `apple_app_store`      | `private_key`, `issuer_id`, `key_id`, `bundle_id`, `web_bundle_id`                |
| `google_play_store`    | `credentials` (service-account JSON), `application_package_name`                  |
| `samsung_galaxy_store` | `api_base_url`, `service_account_id`, `public_key`, `private_key`, `package_name` |
| `roku`                 | per-channel `api_key` on `RokuPartnerChannelApiKeys`                              |
| `vindi`                | `api_base_url`, `api_token`                                                       |

Use `utils.http.make_request`, which already has tenacity retry with exponential backoff.

**The first run against sandbox credentials is the real test.** No call has ever reached a live
provider, so expect field-name and error-shape corrections. Each client is isolated in its own
partner package, so a correction touches one file.

`VindiPartner.api_token` is the **outbound** credential. `Partner.api_key` is **inbound** — the key
a partner presents to us. Never conflate them; see [api.md](api.md).

### 2. Apple and Google webhook verification

Deferred for missing inputs, not effort:

- **Apple App Store** notifications are a JWS whose `x5c` chain must be validated up to Apple's
  root CA. That requires shipping Apple's root certificates as static assets.
- **Google Play RTDN** arrives as a Pub/Sub envelope with the real payload base64-encoded inside,
  routed by `packageName`. Needs a captured envelope to verify the parser against.

The other webhooks are done, because their verification is HMAC or unsigned against secrets that
already exist on the partner models.

Two of the five that shipped are worth revisiting against the provider's own panel:
`samsung_galaxy_store` and `vindi` share no signing secret with us, so both are gated on our inbound
`Partner.api_key` instead. Confirm each provider can actually be configured to send that header; if
not, the fallback is HTTP Basic against a dedicated inbound credential, not an open endpoint.

### 3. Per-partner re-verification sweeps

One `re_verify_subscriptions` Celery task per partner that has an outbound client. Each lands with
its client, so it is nearly free once step 1 is done.

Give each **bounded concurrency** — the work is IO-bound and independent per subscription, but the
ceiling is the partner's rate limit, not ours. A sweep that trips one turns a slow job into a failed
one.

Follow `subscriptions/tasks.py::expire_ended_subscriptions`: `@shared_task(name=...)`, a sync body,
`.iterator()`, one structlog line per row plus a summary, returning a count.

### 4. Invoices

Billing history ships without an `invoice` key because no Invoice model exists. The intent is
pre-wired — Constance already carries `SEND_INVOICES_VIA_ERP` and
`SUBSCRIPTION_KINDS_TO_SEND_INVOICE` — but nothing consumes them.

### 5. Admin internationalization

Deliberately deferred. Every user-facing API string is already a named constant in
`utils/messages.py`, so wrapping them is a single-file change rather than a sweep.

Three facts, each verified rather than assumed, that will otherwise cost a day to rediscover:

- **Keep `LANGUAGE_CODE = "en-GB"`.** Switching to `"en"` silently flips every admin date from
  `d/m/Y` to `m/d/Y`, because `django/conf/locale/en_GB/formats.py` and `en/formats.py` differ.
- **Use `pt-br`, not `pt`.** Of the dependencies that ship catalogs, `django-countries`,
  `import_export`, `guardian` and `simple_history` ship **`pt_BR` only**. Choosing `pt` discards
  all four. `pt_BR` also picks up `pt` catalogs via gettext's `_expand_lang`, so it is a superset.
- **`django-unfold` ships no catalogs at all.** There is no `unfold/locale/` and zero `.mo` files.
  Around 50 of its own msgids (`Apply Filters`, `Clear all filters`, `All applications`, …) will
  render English under any other language, and `makemessages` cannot discover them because it does
  not scan site-packages. They must be hand-maintained in our own catalog and re-checked on every
  Unfold upgrade.

Also needed: `USE_I18N = True`, `LANGUAGES`, `LOCALE_PATHS`, `LocaleMiddleware` inserted **after**
`SessionMiddleware` and **before** `CommonMiddleware`, the `i18n` context processor, and an
`X-Language` header middleware that overrides `Accept-Language`. `UNFOLD` and `CONSTANCE_CONFIG` are
evaluated at import time, so they need `gettext_lazy`, never eager `gettext`. The ~60 f-string
`verbose_name`s (`f"{PartnerCode.X.label} Subscription"`) need `django.utils.text.format_lazy` with a
named placeholder — partner names are brand names and must **not** be translated, only the
surrounding noun.

`compilemessages` needs GNU gettext, which is not on a default Windows box and is not in the
runtime image.

### 6. Route shapes to confirm with the partners

The inbound `/partners` routes were built to match an existing integration's shape, but a few
details could not be confirmed from this side and will surface on the first real call:

- **playhub `user_id`** is read as **our** user id. If the partner sends its own identifier instead,
  switch the lookup to `PartnerUserIdCredential`, as wister already does.
- **digible `uid` and `price`** are accepted and validated but unused. `price` has nowhere to go
  until `SubscriptionPeriod.amount` is populated on these routes.
- **digible subscription lookup** matches on `phone_number__contains`, so an `EMAIL` credential type
  can be created but not then found. Give `DigibleSubscription` an explicit external-identifier
  column if email-identified subscriptions are real.
- **minu `product`** is matched against `MinuCouponCampaing.name`. Campaign names are operator-typed
  and not unique, so a dedicated product-code column would be sturdier.

## Known issues

- **Two uvicorn master-process log lines stay plain text** — see [image.md](image.md).
- **`latest` moves on every merge to `main`.** Pin the version or SHA tag for anything stable.

## Related

- [api.md](api.md) — the API contract and the rules that are easy to break
- [image.md](image.md) — running the published image
- [architecture.md](architecture.md) — what runs where
