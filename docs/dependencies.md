# Dependencies

## Upgrading

```bash
make upgrade-packages   # uv sync -U --all-packages, rewrites uv.lock
make lint               # ruff + ty + manage.py check
make test
```

Then **actually run the app** — `make docker-up` and click through `/admin/`. The Unfold incident below is the reason: it passed lint, types and 351 tests while the admin was broken.

## Pinned on purpose

**`django >= 6.0.2, <6.1`** — `django-celery-beat` 2.9.0 caps Django below 6.1 ([celery/django-celery-beat#1079](https://github.com/celery/django-celery-beat/issues/1079)). This is a hard metadata constraint in the package, so the resolver enforces it whether or not we declare it. Everything else is at latest. When that cap lifts, two things move together:

- remove the `# TODO` and the `<6.1` bound in [app/pyproject.toml](../app/pyproject.toml)
- migrate `EMAIL_*` settings to the `MAILERS` dict — Django 6.1 deprecates them, removal in 7.0

Django 6.1's other backwards-incompatible changes were audited against this codebase and none apply.

**`iptocc >= 3.3, < 4.0`** — the version tracks its bundled IP-to-country dataset, not its API, so the package republishes most days. A tight floor would churn `uv.lock` constantly; the range is deliberately wide with only the major capped.

## Not pinned, despite appearances

`ruff` was previously held at `>=0.16.3,<0.16.4` with a note that later versions "do not install cleanly on Windows". That was a misdiagnosis, and the cap is gone.

The failure is `uv sync` reporting `failed to remove file ...\.venv\Scripts\ruff.exe: Access is denied. (os error 5)`. It has nothing to do with the ruff version — an editor extension runs a `ruff` language server out of the project venv and holds the binary open. Killing the process does not help; the editor respawns it within a second.

Windows permits renaming a running executable even when it refuses to delete it, so the way through is:

```powershell
Rename-Item .\.venv\Scripts\ruff.exe ruff.exe.old -Force
uv sync
```

Delete the `.old` file on a later run, once the handle is released.

## Lint and type-check suppressions

### ruff

Migrations are excluded from linting. They are `makemigrations` output, so every schema change would otherwise reintroduce the same findings. Everything else is fixed rather than ignored — the RUF012 findings on Django admin classes are resolved with real `ClassVar` annotations across ~40 files.

### ty

`[tool.ty.rules]` suppresses exactly three rules:

```toml
invalid-attribute-override = "ignore"
invalid-method-override    = "ignore"
unresolved-attribute       = "ignore"
```

These are not reachable without a django-stubs mypy plugin, which `ty` does not have:

- `unresolved-attribute` — Django synthesizes `.id`, reverse `related_name` accessors and admin-mixin `self.model` at runtime
- `invalid-method-override` — MRO conflicts inside the unfold/polymorphic/import-export admin stack
- `invalid-attribute-override` — the `ClassVar` annotations ruff requires conflict with third-party base classes that declare the same attributes as instance variables

Everything else was fixed: 46 real diagnostics, including replacing `get_user_model()` variable annotations with the concrete `users.models.User`.

> `ty` silently checked **nothing** until `[tool.ty.src] include` was corrected — it resolved relative to `app/pyproject.toml`, so `include = ["app"]` looked for `app/app` and reported "All checks passed". If `ty check` ever prints _"No python files found"_, it is not passing, it is idle.

## Vendored template overrides — re-diff on every upgrade

The most expensive bug of the `django-unfold` 0.81 → 0.104.1 upgrade was not an API change. `app/templates/unfold/layouts/skeleton.html` was a **verbatim copy of Unfold 0.81's skeleton**, shadowing the one Unfold ships. After the upgrade it still loaded two assets that 0.104.1 no longer ships:

```
/static/unfold/css/simplebar/simplebar.css   404
/static/unfold/js/simplebar/simplebar.js     404
```

SimpleBar built the sidebar's scroll container, so the sidebar rendered in the DOM but never worked. Nothing caught it: the markup was present, so an HTML assertion would have passed; `ruff` and `ty` do not read templates; the test suite never requested an admin page.

Deleting the override fixed it — 23 minor versions of upstream changes had been frozen out.

**The rule: if you vendor a third-party template, diff it against the package's copy on every upgrade of that package, or delete it.** The override existed only to add a hardcoded colour block, which now lives in `UNFOLD["COLORS"]` where it belongs.

Two regression tests now guard this class of bug:

- `tests/backend/test_admin_pages.py` requests every major admin view and asserts 200
- the same module asserts every `/static/` URL the admin index references resolves through `staticfiles.finders`

## Adding a dependency

Add it to `[project].dependencies` in [app/pyproject.toml](../app/pyproject.toml), run `make sync`, and commit `uv.lock`. Dev-only tools go in `[dependency-groups].dev`.

`structlog` is a direct dependency despite arriving transitively via `django-structlog`, because `backend/settings.py` imports a lot of its API.

## Related

- [deployment.md](deployment.md)
- [configuration.md](configuration.md)
