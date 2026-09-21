# API

`django-ninja` is mounted at `/api/v1/` ([app/api/config.py](../app/api/config.py)). Documentation
is at `/api/v1/docs`, open locally and staff-only everywhere else; the raw schema is at
`/api/v1/openapi.json`.

## The error envelope

Every non-2xx response has exactly one shape:

```json
{
  "error": {
    "code": "validation_error",
    "reason": null,
    "message": "Request validation failed",
    "issues": [{ "field": "body.email", "code": "value_error", "message": "not a valid email" }],
    "request_id": "0f3b8c1e-…-9a2d"
  }
}
```

- **`code` is the stable branch point.** One of `bad_request`, `unauthorized`, `forbidden`,
  `not_found`, `conflict`, `validation_error`, `rate_limited`, `internal_error`, `bad_gateway`.
- **`reason` narrows it** when useful — `invalid_credentials`, `token_expired`, `token_invalid`,
  `character_not_found`, `coupon_region_mismatch`, `already_subscribed`,
  `provider_not_implemented`, and so on. Also safe to branch on.
- **Never branch on `message`.** It is prose intended for developers and logs, and it will be
  localized. Anything a client must react to belongs in `code` or `reason`.
- **`issues` is empty unless `code` is `validation_error`.**
- **`request_id` always matches the `X-Request-Id` response header**, so a caller can quote one
  value in a bug report.

All of this is registered in [app/api/errors.py](../app/api/errors.py), and every 4xx leaves through
a single `respond()` helper so the shape and the log line can never drift apart.

An **unmatched URL never reaches ninja** — Django's resolver 404s first — so `backend/urls.py`
installs `handler404`/`handler500` that return the same envelope for anything under `/api/`.

### The one exception: digible

The five `/partners/digible/*` routes return the partner's own `{response, error, detail,
subscription_status}` envelope with HTTP 200 on **both** the success and failure paths, because that
is the contract the partner reads. They bypass the shared handler via a local `_envelope()` helper
that catches `APIException` and maps it into that shape.

Authentication is the single exception to the exception: a Basic auth failure never reaches the
route, so it returns the ordinary shared 401. That is why those operations declare `401` and nothing
else alongside their 200.

## Authentication

| Class               | Header                  | Used for                                                            |
| ------------------- | ----------------------- | ------------------------------------------------------------------- |
| `JWTAuth`           | `Authorization: Bearer` | customer endpoints                                                  |
| `PartnerAPIKeyAuth` | `x-api-key`             | partner and device endpoints, optionally narrowed to specific codes |
| `PartnerBasicAuth`  | `Authorization: Basic`  | the four partners issued a username and password                    |

### Only `Partner.api_key` is ever an inbound credential

This is the rule most likely to be broken by someone adding a partner.

- **`Partner.api_key` is inbound** — the key a partner presents to authenticate _to us_.
- **Every per-partner configuration field is outbound** — a credential _we_ present when calling
  _them_. `stripe.secret_key`, `minu.authorization_token`, `vizio.app_key_secret`,
  `vindi.api_token` and `RokuPartnerChannelApiKeys.api_key` are all outbound.

Authenticating a caller against an outbound credential would publish a server-side secret to every
device that holds it. `VindiPartner.api_token` is deliberately **not** called `api_key` for exactly
this reason: `api_key` is inherited from `Partner` and naming it that would invert the direction.

### A missing credential and a wrong one look identical

Every partner-credential failure returns the same 401 with the same body. Distinguishing them would
turn the endpoint into an oracle for which partners a deployment has configured. A test asserts the
two responses are byte-identical; keep it.

`constant_time_equal` encodes to UTF-8 before comparing, because `secrets.compare_digest` raises
`TypeError` on non-ASCII `str` and partner passwords are operator-entered.

## Encrypted fields cannot be queried

`utils.encryption.encrypt` is Fernet, which embeds a random IV. **The same plaintext encrypts to
different ciphertext every time**, so `filter(api_key=...)` on an `EncryptedTextField` matches
nothing, ever. This is not a hypothetical — it silently broke every partner-key endpoint until it
was caught.

Two consequences:

1. To look a value up, use `HashedEncryptedTextField`, which maintains a deterministic companion
   hash column. `Partner.api_key` does this, with `api_key_hash` for lookup and `api_key_suffix`
   for display.
2. **`HashedCharField` hashes on _query_ as well as on write.** Pass the **raw** value to the
   filter and let the field hash it — passing a pre-hashed value double-hashes and never matches.
   `Partner.by_api_key` and `UserIdentityDocument.does_identity_code_exist` both show the pattern.

A related trap: `HashedEncryptedTextField` assigns its two companion fields the **same**
`creation_counter`, which stops multi-table-inheritance children inheriting them — every subclass
then fails `validate_unique` with `FieldDoesNotExist`. Declare the companion columns explicitly on
the parent, as `Partner` does.

## Async rules

Services are async and use Django's async ORM. Three traps, all of which have bitten this codebase:

1. **Sync foreign-key traversal** raises `SynchronousOnlyOperation`. Pass `user_id` rather than
   `user`, or `select_related` the relation up front.
2. **A Constance read on a cold cache** performs a synchronous query and raises the same error. Use
   the async-safe twins `agenerate_access_token`, `agenerate_refresh_token` and `adecode_token` in
   [utils/auth.py](../app/utils/auth.py), and wrap any other Constance read in `sync_to_async`.
   Never bind a Constance value at module scope.
3. **`request.auth` is a live model instance** fetched inside an async auth class, so touching a
   relation on it in a view body is trap 1 again.

`Profile.clean()` is a related hazard: `BaseModel` has no `save()` override, so only
`BasePolymorphicModel` calls `full_clean()`. Services writing a `BaseModel` subclass must call
`full_clean()` themselves — `await sync_to_async(profile.full_clean)()`.

## Middleware ordering is load-bearing

`RequestIdMiddleware` and `ViewerCountryMiddleware` must sit **immediately after**
`django_structlog.middlewares.RequestMiddleware`. That middleware's `prepare()` binds `request_id`
and its `handle_response()` _clears_ the context variables, so ours has to run after the first and
before the second. Reimplementing the id would produce a different value from the one in the logs.

`utils/log.py` is registered **last** in `SHARED_PROCESSORS` so it sees the final event dictionary.
It masks credential-shaped keys, `Authorization` values and query-string parameters — the last one
matters because `django-structlog` logs `request.get_full_path()`.

## Headers

| Header             | Direction | Meaning                                                   |
| ------------------ | --------- | --------------------------------------------------------- |
| `X-Request-Id`     | both      | Correlation id, echoed on every response                  |
| `X-Viewer-Country` | in        | ISO 3166-1 alpha-2. Optional; the address is the fallback |
| `x-api-key`        | in        | Partner inbound credential                                |

### Resolving the viewer country

One priority order, used by every router **and** by the log binding:

1. the `X-Viewer-Country` header
2. the country `iptocc` derives from the request address

`resolve_viewer_country()` in [app/api/headers.py](../app/api/headers.py) is the only place this is
decided. When neither source yields a country the request fails with `missing_viewer_country`; a
**stored address is never consulted**.

Three distinctions worth keeping straight, all visible on `GET /utils/country`:

- `viewer_country` — what the client asserted, or null
- `ip_country` — the address guess, or null
- `country` — what the priority order picked

A **malformed** header (anything that is not two letters) is a 422 validation error rather than a
silent fall through to the address, because it is a client bug. An **empty** header counts as absent.

The address guess is a guess: a VPN or a carrier egress point will produce the wrong country. It
gates coupon regions only because the client's own assertion is trusted no more.

### `Annotated` header parameters have an argument order

ninja only recognises a `Param` as the **last** `Annotated` argument, so a validator must come
first: `Annotated[str | None, AfterValidator(...), Header(...)]`. With the two reversed the
parameter silently becomes a **query** parameter and the header is ignored — it fails as a missing
query value, not as an obviously wrong annotation.

Import `Header` from `ninja.params.functions`, not from `ninja`. The top-level name is a generic
alias under `TYPE_CHECKING` (for the `Header[Schema]` subscript form), so calling it fails type
checking even though it works at runtime. Same trap as `Query`.

## Throttling

`api/throttling.py` counts in Valkey with `cache.add` followed by `cache.incr`, which is a single
atomic `INCR`. It deliberately does **not** use ninja's `SimpleRateThrottle`, whose get/set cycle
races across uvicorn workers and lets the effective limit drift upward.

`NINJA_NUM_PROXIES` must match the real number of proxies in front of the application. It defaults
to `None`, which trusts `X-Forwarded-For` wholesale and makes both the throttle key and the logged
client IP spoofable. It is currently `1`.

The per-identity login lockout is **not** a throttle: a throttle runs before body parsing and cannot
see the submitted email. It is an explicit guard called inside the operation.

## Routers

A router lives in the Django app that owns its primary model, as a module in that app's `views/`
package. Groups with no owning app live in `app/api/routers/`.

| Prefix                | Auth               | Module                                                                              |
| --------------------- | ------------------ | ----------------------------------------------------------------------------------- |
| `/sessions`           | mixed              | [authentication/views/sessions.py](../app/authentication/views/sessions.py)         |
| `/user/profiles`      | bearer             | [profiles/views/profiles.py](../app/profiles/views/profiles.py)                     |
| `/user/subscriptions` | bearer             | [subscriptions/views/subscriptions.py](../app/subscriptions/views/subscriptions.py) |
| `/user`               | mixed              | [users/views/user.py](../app/users/views/user.py)                                   |
| `/subscriptions`      | bearer             | [subscriptions/views/purchases.py](../app/subscriptions/views/purchases.py)         |
| `/coupons`            | bearer             | [coupons/views/coupons.py](../app/coupons/views/coupons.py)                         |
| `/content`            | bearer             | [api/routers/content.py](../app/api/routers/content.py)                             |
| `/utils`              | none and api-key   | [api/routers/utils.py](../app/api/routers/utils.py)                                 |
| `/webhooks`           | signature, api-key | [partners/views/webhooks.py](../app/partners/views/webhooks.py)                     |
| `/partners`           | basic and api-key  | [partners/views/partners.py](../app/partners/views/partners.py)                     |

`/utils/config/roku/{channel_id}` is gated on the **partner-level** `RokuPartner.api_key`. A
per-channel key returns the same 401 as no key at all: those channel keys are outbound credentials
we send to the provider, so accepting one as proof of identity would publish a server-side secret to
every device holding it.

**Registration order matters.** Django resolves top-down, so `/user/profiles` and
`/user/credentials` are registered **before** `/user`; otherwise a future `/user/{id}` would shadow
them.

Since code comments are not used in this project, `Field(description=...)`, `summary=` and
`description=` on the route decorator are the **entire** published contract. Treat a missing
`description=` on a wire field as a review defect. Always set `operation_id` explicitly — ninja
derives it from the function name otherwise, so renaming a Python function silently renames the
generated client method.

Query parameters use the `Query[Schema]` subscript form rather than `Query(...)`, which keeps the
per-parameter descriptions in the published schema.

## Webhooks

Every inbound callback goes through `WebhookDelivery` in
[app/partners/webhooks.py](../app/partners/webhooks.py), an async context manager that records a
`WebhookEvent` on **both** the success and the failure path and logs every rejection.

It swallows its own failures. If recording the event fails the callback has still been processed, so
telemetry must never be the thing that turns a handled delivery into a 500.

**Signatures cover the literal request bytes.** Those operations therefore declare **no body
schema** and read `request.body` before anything parses it — a schema would re-serialise the payload
and the digest would no longer match. `parse_json()` runs only after the signature check.

| Partner              | Verification                                              |
| -------------------- | --------------------------------------------------------- |
| stripe               | HMAC-SHA256 over `<timestamp>.<body>`, `Stripe-Signature` |
| vizio                | HMAC-SHA256 over the body, keyed by `signing_key`         |
| samsung_tv           | HMAC-SHA256 over the body, keyed by `app_security_key`    |
| samsung_galaxy_store | no provider secret exists, so our inbound api key         |
| vindi                | the provider does not sign, so our inbound api key        |

A missing secret **rejects** rather than passes. Apple's JWS chain and Google's RTDN envelope are
outstanding — see [roadmap.md](roadmap.md).

## Purchase routes and the already-subscribed guard

`/subscriptions/<partner_code>/…` carries the purchase routes, one sub-router per selling partner,
aggregated in [app/subscriptions/views/purchases.py](../app/subscriptions/views/purchases.py).

Every purchase route calls `SubscriptionService.assert_not_subscribed(user)` **on the base service**.
This is deliberate and easy to get wrong: a partner subclass's manager sees only its own rows, so
calling the guard on `StripeSubscriptionService` would happily allow a second subscription bought
through a different partner. It is distinct from `check_subscription_limits`, which reads Constance
and is a no-op when the limit is unset.

## Provider clients are stubs

The six clients under `app/partners/<slug>/clients/` are **stubs**: real classes with fully typed
methods whose bodies raise `ProviderNotImplemented`, a 502 with reason `provider_not_implemented`.

The route surface around them is finished — path, auth, validation, guard and status codes are all
real and tested. Only the HTTP bodies are missing.

Each method **raises** rather than returning an empty result. A stub that returned something
plausible would let a purchase route report success while creating no subscription, which is the
worst available failure mode; a 502 lets a caller tell "not built yet" from "the provider refused".
Tests pin this, and filling a body in must not change the route, schema or status codes.

## Related

- [roadmap.md](roadmap.md) — what is still outstanding
- [configuration.md](configuration.md) — environment versus runtime settings
- [partners.md](partners.md) — adding or removing a partner
- [msisdn.md](msisdn.md) — how phone identifiers are stored and resolved
