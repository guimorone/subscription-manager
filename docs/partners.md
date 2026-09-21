# Partners

A "partner" is a third-party billing or distribution integration — an app store, a payment gateway, a telco. Each one gets a `Partner` subclass holding its credentials and a matching `Subscription` subclass holding its subscription shape.

There is **no registry and no factory**. Extension is six hand-maintained lists plus `django-polymorphic` inheritance. Miss one and the partner silently half-exists.

## Current partners

`internal`, `apple_app_store`, `digible`, `google_play_store`, `minu`, `playhub`, `roku`, `samsung_galaxy_store`, `samsung_tv`, `stripe`, `vindi`, `vizio`, `wister`

## Adding a partner

### 1. Register the code

[app/utils/choices.py](../app/utils/choices.py) — add a `(slug, "Label")` pair to `PARTNER_CODE_CHOICES`.

This module must stay import-free of Django apps: `backend/settings.py` imports it directly, before the app registry is loaded.

### 2. Add the enum member

[app/partners/models/partner.py](../app/partners/models/partner.py):

```python
NEW_PARTNER = "new_partner", PARTNER_CODE_LABELS["new_partner"]
```

**Key off the slug, never the position.** This previously indexed `PARTNER_CODE_CHOICES[N]`, which meant deleting any entry silently rebound every later member to the wrong slug.

### 3. Create the package

`app/partners/<slug>/` mirroring an existing one — `partners/stripe/` is a good template:

```
models/config.py     <Name>Partner(Partner) with the credential fields
admin/config.py      @admin.register(...) + PartnerAdminMixin + BaseSmallVolumeChildPolymorphicAdmin
services/subscription_service.py   <Name>SubscriptionService(SubscriptionService[<Name>Subscription])
views/  datasets/  inlines/        empty packages unless needed
```

Credentials go in `EncryptedTextField` columns on the `Partner` subclass — never in settings or environment variables.

### 4. Wire the six lists

| File                                                                                | Add                                                                 |
| ----------------------------------------------------------------------------------- | ------------------------------------------------------------------- |
| [app/partners/models/\_\_init\_\_.py](../app/partners/models/__init__.py)           | import + `__all__` entry                                            |
| [app/partners/admin/\_\_init\_\_.py](../app/partners/admin/__init__.py)             | side-effect import (`# noqa: F401`) that triggers `@admin.register` |
| [app/partners/admin/partner.py](../app/partners/admin/partner.py)                   | import + `child_models` entry                                       |
| [app/subscriptions/models/\_\_init\_\_.py](../app/subscriptions/models/__init__.py) | import + `__all__` entry                                            |
| [app/partners/views/webhooks.py](../app/partners/views/webhooks.py)                 | the partner's webhook sub-router, if it delivers callbacks          |
| [app/subscriptions/views/purchases.py](../app/subscriptions/views/purchases.py)     | the partner's purchase sub-router, if it sells subscriptions        |

The last two are route aggregators. A partner missing from them has models and admin but no HTTP surface, which is easy to miss because nothing fails — the routes simply are not there. Inbound partner-driven routes live in a third aggregator, [app/partners/views/partners.py](../app/partners/views/partners.py), which only the five partners that call us appear in.

### 5. Add the Subscription side

[app/subscriptions/models/subscription.py](../app/subscriptions/models/subscription.py):

- a `<Name>Subscription(Subscription)` subclass with the partner's fields and an `sku` property
- an entry in `get_expected_partner_code()`'s map — **this is what enforces the pairing**

Then [app/subscriptions/admin/subscription.py](../app/subscriptions/admin/subscription.py): import, `child_models` entry, and an admin class.

### 6. Tests and migrations

Add a `partner_<slug>` fixture to [app/tests/conftest.py](../app/tests/conftest.py) and rows to the parametrized lists in `tests/partners/` and `tests/subscriptions/test_models.py`. Then:

```bash
make migrate
```

## Removing a partner

The same list in reverse, plus:

- delete `app/partners/<slug>/`
- remove the `PARTNER_CODE_CHOICES` entry and the `PartnerCode` member
- check [app/users/models/user_credential.py](../app/users/models/user_credential.py) — `PHONE_NUMBER_PARTNERS` drives `limit_choices_to` and changing it produces a migration. The carrier FK is **optional** (`null=True`, `on_delete=SET_NULL`), so removing a partner clears the carrier on its phone credentials rather than deleting them. `limit_choices_to` constrains only the admin form widget, never the database
- check `CONSTANCE_CONFIG` in `backend/settings.py` for defaults naming the slug
- grep the whole tree for the slug and the class-name prefix before declaring done

Removing a partner is a **breaking change** for stored data: existing rows with that `code` become invalid. Note it in [CHANGELOG.md](../CHANGELOG.md).

## Related

- [architecture.md](architecture.md#the-partner--subscription-pairing) — how the pairing is enforced
