from typing import Any, cast

import pytest
from django.http import HttpRequest, QueryDict

from users.filters import EmailFilter
from users.models import User


@pytest.mark.django_db
def test_email_filter_with_value() -> None:
    User.objects.create_user(email="match@example.com", password="x")
    User.objects.create_user(email="other@example.com", password="x")
    request = HttpRequest()
    request.GET = cast(Any, QueryDict("email=match").copy())
    filter_instance = EmailFilter(request, request.GET, User, cast(Any, None))
    qs = User.objects.all()
    result = filter_instance.queryset(request, qs)
    assert result.count() == 1
    first = result.first()
    assert first is not None
    assert first.email == "match@example.com"


@pytest.mark.django_db
def test_email_filter_empty_value_returns_all() -> None:
    User.objects.create_user(email="a@example.com", password="x")
    request = HttpRequest()
    request.GET = cast(Any, QueryDict())
    filter_instance = EmailFilter(request, request.GET, User, cast(Any, None))
    qs = User.objects.all()
    result = filter_instance.queryset(request, qs)
    assert result.count() == qs.count()
