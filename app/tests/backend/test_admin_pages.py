import re
from typing import Any

import pytest
from django.contrib.staticfiles import finders
from django.test import Client
from django.urls import reverse

from users.models import User

pytestmark = pytest.mark.django_db

ADMIN_VIEWS = [
    "admin:index",
    "admin:constance_config_changelist",
    "admin:partners_partner_changelist",
    "admin:subscriptions_subscription_changelist",
    "admin:users_user_changelist",
    "admin:coupons_couponcampaing_changelist",
    "admin:territories_region_changelist",
    "admin:authentication_jwtsession_changelist",
    "admin:users_usercredential_changelist",
    "admin:users_stripecustomerusercredential_changelist",
    "admin:users_partneruseridcredential_changelist",
    "admin:partners_webhookevent_changelist",
    "admin:partners_minutransaction_changelist",
]


@pytest.fixture(autouse=True)
def _unhashed_static(settings: Any) -> None:
    settings.STORAGES = {
        **settings.STORAGES,
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }


@pytest.fixture
def admin_client(db) -> Client:
    user = User.objects.create_superuser(username="dashboard-admin", email="admin@example.com", password="x")
    client = Client()
    client.force_login(user)

    return client


@pytest.mark.parametrize("view_name", ADMIN_VIEWS)
def test_admin_view_renders(admin_client: Client, view_name: str) -> None:
    response = admin_client.get(reverse(view_name))

    assert response.status_code == 200


def test_admin_index_static_assets_all_exist(admin_client: Client, settings: Any) -> None:
    html = admin_client.get(reverse("admin:index")).content.decode()
    urls = sorted(set(re.findall(r'(?:src|href)="(/static/[^"]+)"', html)))

    assert urls, "expected the admin index to reference static assets"

    missing = [url for url in urls if finders.find(url.removeprefix(settings.STATIC_URL)) is None]

    assert not missing, f"admin index references static files that do not exist: {missing}"


def test_admin_index_renders_dashboard(admin_client: Client) -> None:
    html = admin_client.get(reverse("admin:index")).content.decode()

    assert 'id="dashboard"' in html
    assert "Coupon Redemptions" in html
