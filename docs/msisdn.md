# MSISDN normalization

A phone number has more than one correct spelling, and this project stores exactly one.
[app/utils/msisdn.py](../app/utils/msisdn.py) is the **only** normalizer — the counterpart to the email handling in `utils/validators.py`.

It exists because a phone credential is a login identity. `PhoneNumberUserCredential.msisdn` carries a unique constraint, and a unique index is only enforceable once every row is written in one agreed form. Without that, the same subscriber reaches us as `549…` one day and `54…` the next, and we either fail to find their account or create a second one.

It also matters now that `carrier_partner` is optional. When a credential has no carrier attached there is nothing else to disambiguate a number by, so the number itself has to resolve on its own.

## The two functions

| Function                          | Used on         | Behaviour                                                                                                                         |
| --------------------------------- | --------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| `canonical_msisdn(value)`         | **write** paths | The single form to store. Reshapes a value whose country code a rule recognizes; otherwise reduces a phone-shaped value to digits |
| `msisdn_lookup_candidates(value)` | **read** paths  | Every spelling the row could be stored under, ordered by descending confidence                                                    |

`pick_by_candidate_order(rows, candidates)` completes the read: an `__in` query returns matches in no defined order, so the candidate order — not the database — decides which row wins. `mask_msisdn` is the logging redaction, keeping only the last four digits.

Candidate order:

```text
literal → +-stripped → digits → +digits → trunk-stripped → rule candidates…
```

The first four come first deliberately, so nothing that resolved before this module stops resolving.

## Where they are applied

- **Write:** `PhoneNumberUserCredential.clean()`. `BasePolymorphicModel.save()` already calls `full_clean()`, so one site covers both programmatic saves and admin form submissions.
- **Read:** `PhoneNumberUserCredential.find_by_msisdn()` / `afind_by_msisdn()`, and the admin's `PhoneNumberFilter`.

## The country registry

`COUNTRY_RULES` is a tuple of rule objects. Adding a country is a new object; no existing rule changes.

| Member                                  | Responsibility                                                                                                                                                                      |
| --------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `country_code`                          | Digit prefix; also the prefix emitted by `canonical` / `candidates`                                                                                                                 |
| `national_significant_number(national)` | Parse a country-local digit string down to the bare NSN. Returns `None` for "not mine", which makes the caller fall back to the raw value. Receives the trunk prefix still attached |
| `canonical(nsn)`                        | The one fully-qualified form to **write**                                                                                                                                           |
| `candidates(nsn)`                       | Every fully-qualified historical or legacy form to **probe**, most-canonical first                                                                                                  |

Selection is **longest-prefix-wins**, so it does not depend on registration order.

### Argentina

The only rule registered today. Argentine mobile numbers are legitimately written four ways, and all four are the same subscriber:

| Spelling         | What it is                                       |
| ---------------- | ------------------------------------------------ |
| `549XXXXXXXXXX`  | country code, mobile indicator `9`, 10-digit NSN |
| `54XXXXXXXXXX`   | no mobile indicator                              |
| `540XXXXXXXXXX`  | national trunk prefix retained                   |
| `54AA15XXXXXXXX` | legacy `15` carrier prefix after the area code   |

The rule strips the trunk prefix, then: 10 digits is the NSN as-is; 11 digits beginning `9` drops the `9`; 12 digits with `15` sitting after a 2-, 3- or 4-digit area code drops the `15`. `canonical` is `549<nsn>`; `candidates` is `[549<nsn>, 54<nsn>]`.

Country-agnostic, and therefore **outside** the rules: digit normalization, trunk-prefix stripping, opaque-identifier preservation, order-preserving de-duplication, and masking.

### Two invariants a new rule must hold

1. **Idempotency** — `canonical(canonical(x))` must equal `canonical(x)`. A canonical value has to re-parse through `national_significant_number` back to the same NSN, or every rewrite shifts the stored value again.
2. **Never claim a number by shape alone.** A rule fires only when the value carries its country code as a prefix, never because the digit count happens to fit. A bare national number carries nothing that identifies its country, so a shape-based guess with two countries registered could cross-link one country's caller onto another's account. `554198765432` is a Brazilian number that begins with `54`, and it is pinned in the tests for exactly this reason.

Opaque identifiers are the other half of that discipline. A value containing anything outside digits and phone punctuation is returned verbatim, and `msisdn_lookup_candidates` never derives a digits-only candidate from one — otherwise `token:123` would probe `123` and collide with a real number.

## Why the model adds the `+`, not the normalizer

`canonical_msisdn` returns bare digits, and `PhoneNumberUserCredential.clean()` prefixes `+`.

`msisdn` is a `PhoneNumberField(region=None)`, whose validator requires a parseable number — which, without a region, means E.164 with a leading `+`. If the normalizer returned `5491126624882` and that were assigned straight back to the field, the _next_ `full_clean()` would reject it.

Keeping the `+` out of the normalizer also keeps it framework-free and lets it stay total: it has to return something sensible for an opaque identifier, which is not a phone number at all.

For the same reason `msisdn_lookup_candidates` emits a `+`-prefixed twin immediately after each bare rule candidate. A row written through `bulk_create` or `queryset.update()` bypasses `full_clean()` and can legitimately hold either spelling.

## Adding a new country

1. Add a rule object next to `ArgentinaMsisdnRules` with its own scoped constants, and register it in `COUNTRY_RULES`.
2. Add its variants to [app/tests/utils/test_msisdn.py](../app/tests/utils/test_msisdn.py), and add the country's numbers to the pass-through table so no _other_ rule claims them.
3. Confirm idempotency for the new canonical form.
4. Nothing else — every call site already goes through the two functions above.

## Related

- [architecture.md](architecture.md) — where credentials sit in the model layout
- [partners.md](partners.md) — `PHONE_NUMBER_PARTNERS` and the optional carrier
