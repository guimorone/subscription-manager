import json

import pytest
from django.http import HttpRequest
from django.utils import timezone

from backend.dashboard import TREND_DAYS, dashboard_callback
from partners.models import InternalPartner
from subscriptions.models import InternalSubscription, SubscriptionStatus
from users.models import User

pytestmark = pytest.mark.django_db


def test_counts_users_and_subscriptions(user: User, partner_internal: InternalPartner) -> None:
    InternalSubscription.objects.create(user=user, partner=partner_internal, status=SubscriptionStatus.ACTIVE)
    InternalSubscription.objects.create(user=user, partner=partner_internal, status=SubscriptionStatus.TRIALING)
    InternalSubscription.objects.create(user=user, partner=partner_internal, status=SubscriptionStatus.EXPIRED)

    context = dashboard_callback(HttpRequest(), {})

    assert context["users_total"] == User.objects.count()
    assert context["subscriptions_total"] == 3
    assert context["subscriptions_active"] == 2
    assert context["subscriptions_trialing"] == 1


def test_groups_by_partner_using_labels(user: User, partner_internal: InternalPartner) -> None:
    InternalSubscription.objects.create(user=user, partner=partner_internal, status=SubscriptionStatus.ACTIVE)

    rows = dashboard_callback(HttpRequest(), {})["subscriptions_by_partner"]

    assert rows == [{"label": "Internal", "total": 1}]


def test_status_breakdown_covers_every_status() -> None:
    rows = dashboard_callback(HttpRequest(), {})["subscriptions_by_status"]

    assert len(rows) == len(SubscriptionStatus.choices)
    assert all(row["total"] == 0 for row in rows)


def test_trend_chart_is_valid_chartjs_payload(user: User, partner_internal: InternalPartner) -> None:
    InternalSubscription.objects.create(user=user, partner=partner_internal, status=SubscriptionStatus.ACTIVE)

    chart = json.loads(dashboard_callback(HttpRequest(), {})["trend_chart"])

    assert len(chart["labels"]) == TREND_DAYS + 1
    assert len(chart["datasets"][0]["data"]) == TREND_DAYS + 1
    assert sum(chart["datasets"][0]["data"]) == 1


def test_trend_ignores_rows_older_than_the_window(user: User, partner_internal: InternalPartner) -> None:
    old = InternalSubscription.objects.create(user=user, partner=partner_internal, status=SubscriptionStatus.ACTIVE)
    InternalSubscription.objects.filter(pk=old.pk).update(created_at=timezone.now() - timezone.timedelta(days=90))

    context = dashboard_callback(HttpRequest(), {})

    assert context["subscriptions_total"] == 1
    assert context["subscriptions_new"] == 0
    assert sum(json.loads(context["trend_chart"])["datasets"][0]["data"]) == 0


def test_preserves_existing_context() -> None:
    context = dashboard_callback(HttpRequest(), {"title": "Site administration"})

    assert context["title"] == "Site administration"
