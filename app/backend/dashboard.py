import json
from datetime import timedelta
from typing import Any

from django.db.models import Count
from django.db.models.functions import TruncDate
from django.http import HttpRequest
from django.utils import timezone

from coupons.models import CouponRedemption
from partners.models import PartnerCode
from subscriptions.models import Subscription, SubscriptionStatus
from users.models import User

TREND_DAYS = 30


def _subscription_trend(since: timezone.datetime) -> dict[str, Any]:
    counts = dict(
        Subscription.objects.filter(created_at__gte=since)
        .annotate(day=TruncDate("created_at"))
        .values_list("day")
        .annotate(total=Count("id"))
    )
    start = since.date()
    days = [start + timedelta(days=offset) for offset in range(TREND_DAYS + 1)]

    return {
        "labels": [day.strftime("%d %b") for day in days],
        "data": [counts.get(day, 0) for day in days],
    }


def _subscriptions_by_partner() -> list[dict[str, Any]]:
    rows = Subscription.objects.values("partner__code").annotate(total=Count("id")).order_by("-total")
    labels = dict(PartnerCode.choices)

    return [{"label": labels.get(row["partner__code"], row["partner__code"]), "total": row["total"]} for row in rows]


def dashboard_callback(_request: HttpRequest, context: dict[str, Any]) -> dict[str, Any]:
    now = timezone.now()
    since = now - timedelta(days=TREND_DAYS)

    subscriptions = Subscription.objects.all()
    active_statuses = SubscriptionStatus.get_active_statuses()
    trend = _subscription_trend(since)

    context.update(
        {
            "users_total": User.objects.count(),
            "users_active": User.objects.filter(is_active=True).count(),
            "users_new": User.objects.filter(date_joined__gte=since).count(),
            "subscriptions_total": subscriptions.count(),
            "subscriptions_active": subscriptions.filter(status__in=active_statuses).count(),
            "subscriptions_trialing": subscriptions.filter(status=SubscriptionStatus.TRIALING).count(),
            "subscriptions_new": subscriptions.filter(created_at__gte=since).count(),
            "subscriptions_by_partner": _subscriptions_by_partner(),
            "subscriptions_by_status": [
                {"label": label, "total": subscriptions.filter(status=value).count()}
                for value, label in SubscriptionStatus.choices
            ],
            "coupon_redemptions_recent": CouponRedemption.objects.filter(redeemed_at__gte=since).count(),
            "trend_chart": json.dumps(
                {
                    "labels": trend["labels"],
                    "datasets": [
                        {
                            "data": trend["data"],
                            "borderColor": "#059669",
                            "backgroundColor": "rgba(5, 150, 105, 0.15)",
                            "fill": True,
                            "tension": 0.35,
                            "pointRadius": 0,
                            "borderWidth": 2,
                        }
                    ],
                }
            ),
            "trend_days": TREND_DAYS,
        }
    )

    return context
